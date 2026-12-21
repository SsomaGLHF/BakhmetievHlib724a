"""
Лабораторна робота 06, варіант 2 -- перевірка граничних станів сервера.

Надсилає на центральний вузол навмисно некоректні дейтаграми й показує
відповідь сервера на кожну. Сервер має відповісти error/rejected і
продовжити роботу (жоден потік не повинен аварійно завершитися).

Запуск (при працюючому central_hub.py): python send_test_packets.py
"""

import argparse
import json
import socket
from datetime import datetime

GOOD = {
    "sensor_id": "Tester-99", "seq": 1,
    "timestamp": datetime.now().isoformat(timespec="seconds"),
    "temperature": 3.0, "humidity": 90.0, "pressure": 752.0,
    "lux": 1500.0, "battery": 80.0,
}


def variant(**changes) -> bytes:
    data = dict(GOOD, **changes)
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


CASES = [
    ("Коректний пакет (контроль)", variant()),
    ("Обірваний JSON без дужки", b'{"sensor_id": "Tester-99", "lux": 120'),
    ("Не JSON (сміттєві байти)", b"\xff\xfe\x00garbage"),
    ("Немає поля battery", json.dumps({k: v for k, v in GOOD.items()
                                        if k != "battery"}).encode()),
    ("lux не число", variant(lux="багато")),
    ("Від'ємна освітленість", variant(seq=2, lux=-15.0)),
    ("Освітленість > 120000 лк", variant(seq=3, lux=150000.0)),
    ("Від'ємний заряд батареї", variant(seq=4, battery=-3.0)),
    ("Заряд батареї 150 %", variant(seq=5, battery=150.0)),
    ("Температура +120 °C", variant(seq=6, temperature=120.0)),
    ("Коректний пакет після помилок", variant(seq=7)),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Тест некоректних пакетів")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9002)
    args = parser.parse_args()

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(2.0)
        for title, payload in CASES:
            sock.sendto(payload, (args.host, args.port))
            try:
                reply = json.loads(sock.recvfrom(1024)[0].decode("utf-8"))
                answer = reply["status"] + (f" -- {reply['reason']}" if reply["reason"] else "")
            except (socket.timeout, ConnectionResetError):
                answer = "немає відповіді (сервер недоступний)"
            print(f"{title:<32} -> {answer}")


if __name__ == "__main__":
    main()
