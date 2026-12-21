"""
Лабораторна робота 06, варіант 2 -- центральний вузол (UDP-сервер, порт 9002).

  * приймає JSON-дейтаграми від сенсорів (один пакет = одна дейтаграма);
  * обробляє пакети в пулі робочих потоків (threading.Thread + queue.Queue);
  * валідує показники через WeatherReading.is_valid() (lux, battery і т.д.);
  * зберігає коректні записи у telemetry_log.json (TelemetryStorage + Lock);
  * відповідає сенсору коротким JSON-статусом (stored / rejected / error);
  * рахує втрачені дейтаграми за номерами пакетів seq;
  * у фоновому потоці отримує час сходу/заходу сонця з REST API Open-Meteo
    і виводить статус «День/Ніч» та зіставлення з освітленістю сенсорів.

Запуск: python central_hub.py   (Ctrl+C -- зупинка)
"""

import argparse
import json
import queue
import socket
import threading
import time
from datetime import datetime

import requests

from daylight import DaylightInfo, fetch_open_meteo, local_daylight, parse_open_meteo
from models import TelemetryStorage, WeatherReading

# Параметри мережі (варіант 2)
HOST = "0.0.0.0"
PORT = 9002
BUFFER_SIZE = 4096          # максимальний розмір однієї дейтаграми, що читаємо
WORKERS = 4                 # кількість потоків-обробників

# Координати для запиту до Open-Meteo (м. Харків)
CITY_NAME = "Харків"
CITY_LAT = 50.00
CITY_LON = 36.23

DAY_LUX_THRESHOLD = 100.0   # лк: вище -- сенсор «бачить» день (сутінки ~10-400 лк)
LOW_BATTERY = 20.0          # %: попередження про низький заряд
SENSOR_TIMEOUT = 30.0       # с: сенсор вважається неактивним без пакетів
API_REFRESH = 600.0         # с: як часто оновлювати дані з API (схід/захід змінюються повільно)

print_lock = threading.Lock()


def log(message: str) -> None:
    """Потокобезпечний вивід (рядки різних потоків не перемішуються)."""
    with print_lock:
        print(message, flush=True)


class HubStats:
    """Лічильники роботи сервера та облік втрат UDP-пакетів за seq."""

    def __init__(self):
        self.lock = threading.Lock()
        self.received = self.stored = self.rejected = self.broken = 0
        self.last_seq: dict[str, int] = {}
        self.lost: dict[str, int] = {}
        self.last_seen: dict[str, float] = {}

    def add(self, field: str) -> None:
        with self.lock:
            setattr(self, field, getattr(self, field) + 1)

    def track_seq(self, sensor_id: str, seq) -> None:
        """Пропуск у нумерації seq означає загублені дейтаграми."""
        with self.lock:
            self.last_seen[sensor_id] = time.time()
            if not isinstance(seq, int):
                return
            prev = self.last_seq.get(sensor_id)
            if prev is not None and seq > prev + 1:
                self.lost[sensor_id] = self.lost.get(sensor_id, 0) + (seq - prev - 1)
            if prev is None or seq > prev or seq == 1:   # seq == 1 -- сенсор перезапущено
                self.last_seq[sensor_id] = seq


class CentralHub:
    def __init__(self, port: int, storage_file: str, report_interval: float):
        self.port = port
        self.report_interval = report_interval
        self.storage = TelemetryStorage(storage_file)
        self.stats = HubStats()
        self.packets: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self.sock: socket.socket | None = None
        self.send_lock = threading.Lock()
        self._daylight: DaylightInfo | None = None
        self._daylight_time = 0.0

    # -------------------------------------------------------------- обробка пакетів

    def reply(self, address: tuple, status: str, reason: str = "") -> None:
        """Відповідь сенсору (UDP: адресу беремо з recvfrom)."""
        body = json.dumps({"status": status, "reason": reason}, ensure_ascii=False)
        with self.send_lock:
            try:
                self.sock.sendto(body.encode("utf-8"), address)
            except OSError:
                pass   # сенсор міг уже завершитися -- це не помилка сервера

    def handle_packet(self, data: bytes, address: tuple) -> None:
        """Розбір, валідація та збереження однієї дейтаграми."""
        self.stats.add("received")
        try:
            raw = json.loads(data.decode("utf-8"))
            reading = WeatherReading.from_dict(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as err:
            self.stats.add("broken")
            log(f"[WARN] Пошкоджений пакет від {address}: {type(err).__name__}: {err}")
            self.reply(address, "error", "пошкоджений JSON")
            return
        except (KeyError, ValueError, TypeError) as err:
            self.stats.add("broken")
            log(f"[WARN] Неповний пакет від {address}: відсутні/нечислові поля ({err})")
            self.reply(address, "error", f"некоректні поля: {err}")
            return

        self.stats.track_seq(reading.sensor_id, raw.get("seq"))
        errors = reading.validation_errors()
        if errors or not self.storage.save_reading(reading):
            self.stats.add("rejected")
            log(f"[REJECTED] {reading.sensor_id}: {'; '.join(errors)}")
            self.reply(address, "rejected", "; ".join(errors))
            return

        self.stats.add("stored")
        flag = " [НИЗЬКИЙ ЗАРЯД]" if reading.battery < LOW_BATTERY else ""
        log(f"[STORED] {reading.sensor_id:<10} lux={reading.lux:>8.1f}  "
            f"battery={reading.battery:5.1f}%  T={reading.temperature:5.1f}°C{flag}")
        self.reply(address, "stored")

    def worker(self) -> None:
        """Потік-обробник: бере дейтаграми з черги, поки сервер працює."""
        while True:
            item = self.packets.get()
            if item is None:          # сигнал завершення
                break
            try:
                self.handle_packet(*item)
            except Exception as err:  # потік не повинен «падати» через один пакет
                log(f"[ERROR] Необроблена помилка пакета: {err!r}")

    # -------------------------------------------------------------- REST API

    def get_daylight(self) -> DaylightInfo:
        """Дані про світловий день з кешем; при збої API -- локальний розрахунок."""
        if self._daylight and time.time() - self._daylight_time < API_REFRESH \
                and self._daylight.source == "Open-Meteo API":
            return self._daylight
        try:
            info = parse_open_meteo(fetch_open_meteo(CITY_LAT, CITY_LON))
            log(f"[API] Open-Meteo: схід {info.sunrise:%H:%M}, захід {info.sunset:%H:%M} "
                f"({info.timezone_name}), is_day={int(bool(info.is_day_api))}")
        except requests.HTTPError as err:
            log(f"[API ERROR] Open-Meteo відповів кодом {err.response.status_code} "
                f"{err.response.reason}")
            info = local_daylight(CITY_LAT, CITY_LON)
            log("[API] Використано резервний астрономічний розрахунок сходу/заходу.")
        except (requests.RequestException, KeyError, ValueError, IndexError) as err:
            log(f"[API ERROR] Не вдалося отримати дані Open-Meteo: {type(err).__name__}")
            info = local_daylight(CITY_LAT, CITY_LON)
            log("[API] Використано резервний астрономічний розрахунок сходу/заходу.")
        self._daylight, self._daylight_time = info, time.time()
        return info

    def print_report(self) -> None:
        info = self.get_daylight()
        now = datetime.now(info.sunrise.tzinfo) if info.sunrise else datetime.now().astimezone()
        api_day = info.is_day(now)
        latest = self.storage.latest_by_sensor()

        lines = ["", "=" * 66,
                 f"  ЗВЕДЕНИЙ ЗВІТ  {now:%Y-%m-%d %H:%M:%S}   ({CITY_NAME}, {info.source})",
                 "=" * 66]
        if info.sunrise and info.sunset:
            lines.append(f"  Схід сонця: {info.sunrise:%H:%M}   Захід сонця: {info.sunset:%H:%M}")
        lines.append(f"  Стан «День/Ніч»: {info.status(now)}")
        if info.temperature is not None:
            lines.append(f"  Погода API:  T={info.temperature} °C, "
                         f"вологість {info.humidity} %, тиск {info.pressure_mm} мм рт. ст.")
        lines.append("-" * 66)
        lines.append(f"  {'Сенсор':<11}{'lux':>9}{'Батарея':>9}  {'Сенсор бачить':<14}Збіг з еталоном")

        temps = []
        with self.stats.lock:
            seen = dict(self.stats.last_seen)
            lost = dict(self.stats.lost)
        for sid, r in sorted(latest.items()):
            if time.time() - seen.get(sid, 0) > SENSOR_TIMEOUT:
                continue                     # неактивні сенсори не беремо до звіту
            temps.append(r.temperature)
            sensor_day = r.lux >= DAY_LUX_THRESHOLD
            match = "так" if sensor_day == api_day else "НІ (перевірте сенсор)"
            battery = f"{r.battery:5.1f}%" + ("!" if r.battery < LOW_BATTERY else " ")
            lines.append(f"  {sid:<11}{r.lux:>9.1f}{battery:>9}  "
                         f"{'день' if sensor_day else 'ніч':<14}{match}")
        if not temps:
            lines.append("  (немає активних сенсорів)")
        elif info.temperature is not None:
            avg = sum(temps) / len(temps)
            lines.append(f"  Середня T сенсорів: {avg:.2f} °C, відхилення від API: "
                         f"{avg - info.temperature:+.2f} °C")
        lines.append("-" * 66)
        with self.stats.lock:
            s = self.stats
            lines.append(f"  Пакетів: отримано {s.received}, збережено {s.stored}, "
                         f"відхилено {s.rejected}, пошкоджено {s.broken}, "
                         f"втрачено (за seq) {sum(lost.values())}")
        lines.append(f"  Записів у {self.storage.path.name}: {len(self.storage)}")
        lines.append("=" * 66 + "\n")
        log("\n".join(lines))

    def report_loop(self) -> None:
        """Фоновий потік: періодичний звіт та звернення до REST API."""
        while not self.stop_event.wait(self.report_interval):
            try:
                self.print_report()
            except Exception as err:
                log(f"[ERROR] Помилка формування звіту: {err!r}")

    # -------------------------------------------------------------- запуск

    def serve(self) -> None:
        workers = [threading.Thread(target=self.worker, name=f"worker-{i}", daemon=True)
                   for i in range(WORKERS)]
        for t in workers:
            t.start()
        threading.Thread(target=self.report_loop, name="reporter", daemon=True).start()

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            self.sock = sock
            sock.bind((HOST, self.port))
            # Тайм-аут, щоб Ctrl+C спрацьовував і на Windows (recvfrom блокуючий)
            sock.settimeout(1.0)
            log(f"[*] UDP-сервер слухає {HOST}:{self.port}; потоків-обробників: {WORKERS}")
            log(f"[*] Телеметрія зберігається у {self.storage.path.name} "
                f"(вже є записів: {len(self.storage)})")
            try:
                while True:
                    try:
                        data, address = sock.recvfrom(BUFFER_SIZE)
                    except socket.timeout:
                        continue
                    except ConnectionResetError:
                        # Windows: ICMP-відповідь на нашу відповідь вимкненому сенсору
                        continue
                    self.packets.put((data, address))
            except KeyboardInterrupt:
                log("\n[!] Зупинка сервера...")
            finally:
                self.stop_event.set()
                for _ in workers:
                    self.packets.put(None)
                for t in workers:
                    t.join(timeout=2)
                s = self.stats
                log(f"[*] Підсумок: отримано {s.received}, збережено {s.stored}, "
                    f"відхилено {s.rejected}, пошкоджено {s.broken}, "
                    f"втрачено {sum(s.lost.values())}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Центральний UDP-вузол (ЛР6, варіант 2)")
    parser.add_argument("--port", type=int, default=PORT, help="UDP-порт")
    parser.add_argument("--storage", default="telemetry_log.json", help="JSON-файл телеметрії")
    parser.add_argument("--report-interval", type=float, default=15.0,
                        help="період зведеного звіту, с")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    CentralHub(args.port, args.storage, args.report_interval).serve()
