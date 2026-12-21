"""
Лабораторна робота 06, варіант 2 -- клієнтський вузол-сенсор (UDP).

Сенсор генерує показники (температура, вологість, тиск, освітленість lux,
заряд батареї battery), серіалізує їх у JSON і надсилає дейтаграмою на
центральний вузол. UDP не встановлює з'єднання, тому сенсор після кожної
відправки коротко чекає відповідь-підтвердження від сервера: якщо її немає,
він повідомляє про недоступність сервера і продовжує роботу (без падіння).

Запуск (кілька екземплярів у різних терміналах):
    python sensor_node.py --id North-01 --interval 2.0
    python sensor_node.py --id South-02 --interval 3.5 --max-lux 8000
"""

import argparse
import json
import math
import random
import socket
import time
from datetime import datetime

BUFFER_SIZE = 1024


class LightSensorModel:
    """Модель показників сенсора з освітленістю та батареєю."""

    def __init__(self, sensor_id: str, max_lux: float, base_temp: float,
                 battery: float, sunrise_h: float, sunset_h: float,
                 fault_rate: float):
        self.sensor_id = sensor_id
        self.max_lux = max_lux
        self.base_temp = base_temp
        self.battery = battery
        self.sunrise_h = sunrise_h
        self.sunset_h = sunset_h
        self.fault_rate = fault_rate
        self.seq = 0   # порядковий номер пакета -- сервер за ним рахує втрати UDP

    def _lux(self, now: datetime) -> float:
        """Освітленість: синусоїда між сходом і заходом × хмарність; вночі ~0-5 лк."""
        hour = now.hour + now.minute / 60 + now.second / 3600
        if self.sunrise_h <= hour <= self.sunset_h:
            phase = (hour - self.sunrise_h) / (self.sunset_h - self.sunrise_h)
            clouds = random.uniform(0.35, 1.0)
            return round(max(self.max_lux * math.sin(math.pi * phase) * clouds, 0.5), 1)
        return round(random.uniform(0.0, 5.0), 1)   # ліхтарі, місяць

    def _update_battery(self, lux: float) -> None:
        """Батарея розряджається з кожною передачею і підзаряджається від світла."""
        self.battery -= random.uniform(0.05, 0.3)
        if lux > 1000:
            self.battery += 0.25 * min(lux / self.max_lux, 1.0)
        self.battery = min(max(self.battery, 0.0), 100.0)

    def next_reading(self) -> dict:
        now = datetime.now()
        self.seq += 1
        lux = self._lux(now)
        self._update_battery(lux)
        reading = {
            "sensor_id": self.sensor_id,
            "seq": self.seq,
            "timestamp": now.isoformat(timespec="seconds"),
            "temperature": round(self.base_temp + random.gauss(0, 0.8), 2),
            "humidity": round(random.uniform(75.0, 98.0), 1),
            "pressure": round(random.uniform(748.0, 758.0), 1),
            "lux": lux,
            "battery": round(self.battery, 1),
        }
        # Імітація несправного датчика (для перевірки валідації на сервері)
        if random.random() < self.fault_rate:
            reading[random.choice(["lux", "battery"])] = -round(random.uniform(1, 50), 1)
        return reading


def run_sensor(args: argparse.Namespace) -> None:
    model = LightSensorModel(args.id, args.max_lux, args.base_temp, args.battery,
                             args.sunrise, args.sunset, args.fault_rate)
    server = (args.host, args.port)
    print(f"[*] Сенсор {args.id} запущено. UDP -> {args.host}:{args.port}, "
          f"інтервал {args.interval} с")

    # SOCK_DGRAM -- UDP-сокет; connect() не потрібен, адреса вказується в sendto()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(args.ack_timeout)
        server_online = None
        try:
            while True:
                reading = model.next_reading()
                payload = json.dumps(reading, ensure_ascii=False).encode("utf-8")
                try:
                    sock.sendto(payload, server)
                    reply_raw, _ = sock.recvfrom(BUFFER_SIZE)
                    reply = json.loads(reply_raw.decode("utf-8"))
                    if server_online is False:
                        print("[+] Зв'язок із центральним вузлом відновлено.")
                    server_online = True
                    mark = "OK " if reply.get("status") == "stored" else "ERR"
                    note = f" ({reply['reason']})" if reply.get("reason") else ""
                    print(f"[{args.id}] #{reading['seq']:<4} {mark} "
                          f"lux={reading['lux']:>8} battery={reading['battery']:>5}% "
                          f"-> {reply.get('status')}{note}")
                except (socket.timeout, ConnectionResetError, ConnectionRefusedError):
                    # timeout -- сервер мовчить; ConnectionResetError -- на Windows
                    # приходить ICMP «port unreachable», якщо сервер вимкнено
                    if server_online is not False:
                        print(f"[-] Центральний вузол не відповідає. Сенсор продовжує "
                              f"надсилати дані (пакет #{reading['seq']} міг загубитися)...")
                    server_online = False
                except (OSError, json.JSONDecodeError) as err:
                    print(f"[WARN] Помилка мережі: {err}")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print(f"\n[!] Зупинка сенсора {args.id}. Надіслано пакетів: {model.seq}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="UDP-сенсор освітленості (ЛР6, варіант 2)")
    parser.add_argument("--id", default="Sensor-Alfa", help="унікальний ID сенсора")
    parser.add_argument("--host", default="127.0.0.1", help="адреса центрального вузла")
    parser.add_argument("--port", type=int, default=9002, help="UDP-порт вузла")
    parser.add_argument("--interval", type=float, default=2.5, help="період відправки, с")
    parser.add_argument("--max-lux", type=float, default=20000.0,
                        help="макс. освітленість опівдні, лк (зима ~20 000)")
    parser.add_argument("--base-temp", type=float, default=3.0, help="базова температура, °C")
    parser.add_argument("--battery", type=float, default=100.0, help="початковий заряд, %%")
    parser.add_argument("--sunrise", type=float, default=7.5, help="схід сонця (год) для моделі")
    parser.add_argument("--sunset", type=float, default=15.6, help="захід сонця (год) для моделі")
    parser.add_argument("--fault-rate", type=float, default=0.0,
                        help="імовірність хибного (від'ємного) показника, 0..1")
    parser.add_argument("--ack-timeout", type=float, default=1.0,
                        help="скільки чекати відповідь сервера, с")
    return parser.parse_args()


if __name__ == "__main__":
    run_sensor(parse_args())
