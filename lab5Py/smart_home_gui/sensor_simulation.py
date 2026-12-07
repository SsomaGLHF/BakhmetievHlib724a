"""
Лабораторна робота 05 -- модуль бізнес-логіки (бекенд).
Класи середовища та сенсорів перенесено з lab_04_main.py (ЛР4, варіант 2),
включно з екологічним сенсором AirQualitySensor (CO2).
Зчитування config.ini прибрано: параметри передаються з графічного інтерфейсу.
"""

import csv
import math
import random
import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

# Директорія з результатами -- поруч із модулем, незалежно від робочої директорії
DATA_DIR = Path(__file__).resolve().parent / "sensor_data"


# Dataclasses -- спеціальні класи для організації даних

@dataclass
class SensorReading:
    """Типізована структура для зберігання показників сенсора."""
    timestamp: str
    temperature: float
    humidity: int
    pressure: int
    alert: bool = False
    # Концентрація CO2, ppm (None -- сенсор не вимірює CO2)
    co2: int | None = None


# Environment (Singleton pattern) -- клас, що описує навколишнє середовище

class Environment:
    """
    Клас середовища, реалізований за патерном Singleton.
    На відміну від ЛР4, при повторному створенні базові параметри
    оновлюються значеннями з GUI (сам екземпляр залишається єдиним).
    """
    _instance = None

    def __new__(cls, base_temp=20.0, base_hum=50, base_pres=101000):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, base_temp=20.0, base_hum=50, base_pres=101000):
        # Параметри оновлюються при кожному запуску генерації з GUI
        self.base_temp = float(base_temp)
        self.base_hum = int(base_hum)
        self.base_pres = int(base_pres)

        if not getattr(self, "_initialized", False):
            # Внутрішній стан (інерція) для плавного "дрейфу" показників
            self._t_drift = 0.0
            self._h_drift = 0.0
            self._p_drift = 0.0
            self._initialized = True

    def get_conditions(self, timestamp: datetime) -> tuple[float, int, int]:
        hour = timestamp.hour + timestamp.minute / 60

        # Інерційний шум (авторегресія AR(1))
        self._t_drift = 0.90 * self._t_drift + random.gauss(0, 0.4)
        self._h_drift = 0.85 * self._h_drift + random.gauss(0, 1.2)
        self._p_drift = 0.98 * self._p_drift + random.gauss(0, 5.0)
        self._p_drift = max(-1500, min(1500, self._p_drift))

        # Температура: асиметрична добова хвиля з піком о 15:00
        t_angle1 = 2 * math.pi * (hour - 15) / 24
        t_angle2 = 2 * math.pi * (hour - 15) / 12
        t_wave = 6.0 * (0.85 * math.cos(t_angle1) + 0.15 * math.cos(t_angle2))
        temp = self.base_temp + t_wave + self._t_drift

        # Вологість: пік під ранок (05:00)
        h_angle = 2 * math.pi * (hour - 5) / 24
        h_wave = 15.0 * math.cos(h_angle)
        hum = self.base_hum + h_wave + self._h_drift
        hum = max(0, min(100, hum))

        # Тиск: атмосферні припливи (2 піки на добу) + повільний дрейф
        p_angle = 2 * math.pi * hour / 12
        p_wave = 30 * math.cos(p_angle)
        pres = self.base_pres + p_wave + self._p_drift

        return round(temp, 1), int(hum), int(pres)


# Базовий клас опису сенсорів (Abstract Class)

class AbstractSensor(ABC):
    """Абстрактний базовий клас для всіх типів сенсорів."""

    def __init__(self, lat: float, lon: float, name: str | None = None,
                 env: Environment | None = None):
        self._id = secrets.token_hex(4)
        self._name = name or f"Sensor-{self._id}"
        self._lat = float(lat)
        self._lon = float(lon)
        self.env = env or Environment()

        self.output_dir = DATA_DIR
        self.output_dir.mkdir(exist_ok=True)
        self.csv_filepath = self.output_dir / f"sensor_{self._id}.csv"

        self._init_csv()

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def coordinates(self) -> tuple[float, float]:
        return self._lat, self._lon

    @abstractmethod
    def _init_csv(self):
        pass

    @abstractmethod
    def read(self, timestamp: datetime) -> SensorReading:
        pass

    @abstractmethod
    def save(self, reading: SensorReading):
        pass

    def __str__(self):
        return f"Сенсор '{self.name}' ({self._lat}, {self._lon})"

    def __repr__(self):
        return f"<{self.__class__.__name__} id={self.id} name={self.name}>"


class StandardClimateSensor(AbstractSensor):
    """Стандартний сенсор, що зберігає базові кліматичні показники."""

    def _init_csv(self):
        header = ["timestamp", "temperature", "humidity", "pressure"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        temp, hum, pres = self.env.get_conditions(timestamp)
        return SensorReading(
            timestamp=timestamp.isoformat(timespec="minutes"),
            temperature=temp,
            humidity=hum,
            pressure=pres
        )

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                reading.timestamp, reading.temperature,
                reading.humidity, reading.pressure
            ])


class SmartAlertSensor(StandardClimateSensor):
    """Розумний сенсор: фіксує тривогу, якщо температура > 26 або < 18 °C."""

    def _init_csv(self):
        header = ["timestamp", "temperature", "humidity", "pressure", "alert"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        reading = super().read(timestamp)
        if reading.temperature > 26.0 or reading.temperature < 18.0:
            reading.alert = True
        return reading

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                reading.timestamp, reading.temperature,
                reading.humidity, reading.pressure,
                "YES" if reading.alert else "NO"
            ])


class AirQualitySensor(StandardClimateSensor):
    """Екологічний сенсор (ЛР4, завдання B): додатково вимірює CO2, ppm."""

    CO2_MIN = 400
    CO2_MAX = 2000
    CO2_THRESHOLD = 1000

    def _init_csv(self):
        header = ["timestamp", "temperature", "humidity", "pressure", "co2"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        reading = super().read(timestamp)
        reading.co2 = random.randint(self.CO2_MIN, self.CO2_MAX)
        if reading.co2 > self.CO2_THRESHOLD:
            print(f"  [УВАГА] {reading.timestamp} | {self.name}: "
                  f"високий рівень CO2 = {reading.co2} ppm "
                  f"(> {self.CO2_THRESHOLD} ppm).")
        return reading

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                reading.timestamp, reading.temperature,
                reading.humidity, reading.pressure, reading.co2
            ])


# Фабрика сенсорів: тип з таблиці GUI -> клас
SENSOR_TYPES: dict[str, type[AbstractSensor]] = {
    "standard": StandardClimateSensor,
    "smart": SmartAlertSensor,
    "air_quality": AirQualitySensor,
}


def create_sensor(sensor_type: str, lat: float, lon: float, name: str,
                  env: Environment) -> AbstractSensor:
    """Створює сенсор потрібного класу за назвою типу."""
    sensor_cls = SENSOR_TYPES.get(sensor_type.strip().lower(), StandardClimateSensor)
    return sensor_cls(lat=lat, lon=lon, name=name, env=env)


def clear_sensor_data():
    """Видаляє CSV-файли попередньої симуляції."""
    if DATA_DIR.exists():
        for f in DATA_DIR.glob("sensor_*.csv"):
            f.unlink()


def simulate(sensors: list[AbstractSensor], start_dt: datetime, end_dt: datetime,
             step_minutes: int) -> int:
    """Імітує роботу сенсорів на проміжку часу. Повертає кількість кроків."""
    if step_minutes <= 0:
        raise ValueError("Крок моделювання має бути додатним")
    current = start_dt
    steps = 0
    while current <= end_dt:
        for s in sensors:
            # Поліморфізм: read()/save() залежать від конкретного класу сенсора
            s.save(s.read(current))
        current += timedelta(minutes=step_minutes)
        steps += 1
    return steps
