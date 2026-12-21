"""
Лабораторна робота 06 -- Мережева взаємодія (сокети) та REST API.
Варіант 2: UDP, порт 9002, освітленість (lux) і заряд батареї (battery).

Модуль об'єктної моделі та сховища даних:
  * WeatherReading   -- один пакет телеметрії сенсора + правила валідації;
  * TelemetryStorage -- потокобезпечне сховище у JSON-файлі.
"""

import json
import os
import threading
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

# Фізичні межі показників (правила валідації варіанта 2)
TEMP_RANGE = (-60.0, 60.0)        # °C
HUMIDITY_RANGE = (0.0, 100.0)     # %
PRESSURE_RANGE = (600.0, 850.0)   # мм рт. ст.
LUX_RANGE = (0.0, 120000.0)       # люкс (пряме сонце ~ 100 000 лк)
BATTERY_RANGE = (0.0, 100.0)      # %

REQUIRED_FIELDS = ("sensor_id", "timestamp", "temperature", "humidity",
                   "pressure", "lux", "battery")


@dataclass
class WeatherReading:
    """Пакет телеметрії від сенсора (варіант 2: + lux, battery)."""
    sensor_id: str
    timestamp: str
    temperature: float
    humidity: float
    pressure: float
    lux: float
    battery: float

    @classmethod
    def from_dict(cls, raw: dict) -> "WeatherReading":
        """
        Створює об'єкт зі словника, отриманого з JSON.
        Кидає KeyError (немає поля) або ValueError/TypeError (не число).
        """
        if not isinstance(raw, dict):
            raise ValueError("пакет має бути JSON-об'єктом")
        missing = [f for f in REQUIRED_FIELDS if f not in raw]
        if missing:
            raise KeyError(", ".join(missing))
        return cls(
            sensor_id=str(raw["sensor_id"]).strip(),
            timestamp=str(raw["timestamp"]),
            temperature=float(raw["temperature"]),
            humidity=float(raw["humidity"]),
            pressure=float(raw["pressure"]),
            lux=float(raw["lux"]),
            battery=float(raw["battery"]),
        )

    def validation_errors(self) -> list[str]:
        """Повертає список порушень (порожній список -- запис коректний)."""
        errors = []
        if not self.sensor_id:
            errors.append("порожній sensor_id")
        try:
            datetime.fromisoformat(self.timestamp)
        except ValueError:
            errors.append(f"некоректна мітка часу '{self.timestamp}'")

        checks = (
            ("temperature", self.temperature, TEMP_RANGE),
            ("humidity", self.humidity, HUMIDITY_RANGE),
            ("pressure", self.pressure, PRESSURE_RANGE),
            ("lux", self.lux, LUX_RANGE),
            ("battery", self.battery, BATTERY_RANGE),
        )
        for name, value, (low, high) in checks:
            # value != value -- перевірка на NaN
            if value != value or not low <= value <= high:
                errors.append(f"{name}={value} поза межами [{low:g}..{high:g}]")

        # Окремо підкреслюємо вимогу варіанта: від'ємні lux/battery відсікаються
        if self.lux < 0 or self.battery < 0:
            errors.append("від'ємне значення освітленості або заряду")
        return errors

    def is_valid(self) -> bool:
        """Перевірка фізичної коректності отриманих значень."""
        return not self.validation_errors()


class TelemetryStorage:
    """
    Сховище телеметрії у JSON-файлі (масив об'єктів).
    Усі операції з файлом захищені threading.Lock, тому кілька потоків-
    обробників можуть зберігати пакети одночасно без стану гонитви.
    """

    def __init__(self, filename: str | Path = "telemetry_log.json"):
        self.path = Path(filename)
        self.lock = threading.Lock()
        self._records: list[dict] = self._load()

    def _load(self) -> list[dict]:
        """Зчитує накопичені записи (якщо файл уже існує)."""
        if not self.path.exists():
            return []
        try:
            with self.path.open(encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            # Пошкоджений файл не зупиняє сервер: зберігаємо копію і починаємо з нуля
            self.path.replace(self.path.with_suffix(".broken.json"))
            return []

    def _flush(self) -> None:
        """
        Атомарний запис: спочатку у тимчасовий файл, потім os.replace.
        Якщо програму перервати під час запису, старий файл не пошкодиться.
        Викликається лише всередині with self.lock.
        """
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(self._records, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    def save_reading(self, reading: WeatherReading) -> bool:
        """Потокобезпечне збереження показника. False -- запис не валідний."""
        if not reading.is_valid():
            return False
        with self.lock:
            self._records.append(asdict(reading))
            self._flush()
        return True

    def get_latest_readings(self, limit: int | None = None) -> list[WeatherReading]:
        """Повертає копію останніх записів (усіх, якщо limit=None)."""
        with self.lock:
            rows = self._records[-limit:] if limit else list(self._records)
        return [WeatherReading(**row) for row in rows]

    def latest_by_sensor(self) -> dict[str, WeatherReading]:
        """Останній запис кожного сенсора."""
        result = {}
        for r in self.get_latest_readings():
            result[r.sensor_id] = r
        return result

    def __len__(self) -> int:
        with self.lock:
            return len(self._records)
