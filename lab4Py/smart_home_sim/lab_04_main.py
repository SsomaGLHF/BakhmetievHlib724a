"""
Лабораторна робота 04 -- Симулятор системи "Розумний будинок" (ООП)
Варіант 2: 8 сенсорів, 22.5 °C / 45 % / 101200 Па, 12 годин, 2 записи/год.
Архітектурне завдання B: розширення ієрархії -- екологічний сенсор
AirQualitySensor (успадковує StandardClimateSensor), показник CO2.
"""

import csv
import math
import random
import secrets
import configparser
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


# Dataclasses -- спеціальні класи для організації даних

@dataclass
class SensorReading:
    """Типізована структура для зберігання показників сенсора."""
    timestamp: str
    temperature: float
    humidity: int
    pressure: int
    alert: bool = False
    # [Завдання B] Концентрація CO2, ppm (None -- сенсор не вимірює CO2)
    co2: int | None = None


# Environment (Singleton pattern) -- клас, що описує навколишнє середовище

class Environment:
    """
    Клас середовища, реалізований за патерном Singleton
    з більш реалістичною моделлю опису навколишнього середовища.
    (v.2)
    """
    _instance = None

    def __new__(cls, base_temp=20.0, base_hum=50, base_pres=101000):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, base_temp=20.0, base_hum=50, base_pres=101000):
        if getattr(self, "_initialized", False):
            return

        self.base_temp = float(base_temp)
        self.base_hum = int(base_hum)
        self.base_pres = int(base_pres)

        # Внутрішній стан (інерція) для плавного "дрейфу" показників
        self._t_drift = 0.0
        self._h_drift = 0.0
        self._p_drift = 0.0

        self._initialized = True

    # генератор параметрів навколишнього середовища, більш реалістична модель
    def get_conditions(self, timestamp: datetime) -> tuple[float, int, int]:
        # Час у годинах від 0 до 24
        hour = timestamp.hour + timestamp.minute / 60

        # --- 1. Оновлення інерційного шуму (Авторегресія AR(1)) ---
        # Формула: нове_значення = старе_значення * коеф_згасання + випадковий_імпульс
        # Це створює ефект "блукання", коли параметри плавно відхиляються від норми
        self._t_drift = 0.90 * self._t_drift + random.gauss(0, 0.4)
        self._h_drift = 0.85 * self._h_drift + random.gauss(0, 1.2)

        # Тиск дрейфує дуже повільно, імітуючи зміну погодних фронтів (циклони/антициклони)
        self._p_drift = 0.98 * self._p_drift + random.gauss(0, 5.0)

        # Обмежуємо глобальний дрейф тиску, щоб він не вийшов за межі реальності
        self._p_drift = max(-1500, min(1500, self._p_drift))

        # --- 2. Розрахунок Температури (Асиметрична хвиля) ---
        # Основна хвиля (пік о 15:00) + друга гармоніка для більш швидкого нагріву
        # і повільного охолодження
        t_angle1 = 2 * math.pi * (hour - 15) / 24
        t_angle2 = 2 * math.pi * (hour - 15) / 12

        # Амплітуда 6 градусів
        t_wave = 6.0 * (0.85 * math.cos(t_angle1) + 0.15 * math.cos(t_angle2))
        temp = self.base_temp + t_wave + self._t_drift

        # --- 3. Розрахунок Вологості (Фазовий зсув) ---
        # Найбільша вологість під ранок (пік о 05:00).
        h_angle = 2 * math.pi * (hour - 5) / 24
        h_wave = 15.0 * math.cos(h_angle)
        hum = self.base_hum + h_wave + self._h_drift

        # Вологість не може бути менше 0% або більше 100%
        hum = max(0, min(100, hum))

        # --- 4. Розрахунок Тиску (Макротренди) ---
        # Добові коливання тиску (атмосферні припливи) дуже незначні (2 піки на добу)
        p_angle = 2 * math.pi * hour / 12
        p_wave = 30 * math.cos(p_angle)
        pres = self.base_pres + p_wave + self._p_drift

        return round(temp, 1), int(hum), int(pres)


# Базовий клас опису сенсорів (Abstract Class) -- загальний шаблон

class AbstractSensor(ABC):
    """Абстрактний базовий клас для всіх типів сенсорів."""

    def __init__(self, lat: float, lon: float, name: str | None = None,
                 env: Environment | None = None):
        self._id = secrets.token_hex(4)
        self._name = name or f"Sensor-{self._id}"
        self._lat = float(lat)
        self._lon = float(lon)
        self.env = env or Environment()

        # Використання pathlib для створення директорії з результатами
        self.output_dir = Path("sensor_data")
        self.output_dir.mkdir(exist_ok=True)
        self.csv_filepath = self.output_dir / f"sensor_{self._id}.csv"

        self._init_csv()

    @property
    def id(self) -> str:
        """Інкапсуляція ідентифікатора (тільки для читання)."""
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def coordinates(self) -> tuple[float, float]:
        """Інкапсуляція координат у вигляді кортежу."""
        return self._lat, self._lon

    @abstractmethod
    def _init_csv(self):
        """Абстрактний метод ініціалізації файлу."""
        pass

    @abstractmethod
    def read(self, timestamp: datetime) -> SensorReading:
        """Абстрактний метод зчитування даних."""
        pass

    @abstractmethod
    def save(self, reading: SensorReading):
        """Абстрактний метод збереження даних."""
        pass

    def __str__(self):
        """Магічний метод для зручного виведення (User-friendly)."""
        return f"Сенсор '{self.name}' ({self._lat}, {self._lon})"

    def __repr__(self):
        """Магічний метод для технічного виведення (Developer-friendly)."""
        return f"<{self.__class__.__name__} id={self.id} name={self.name}>"


# Конкретні різновиди сенсорів -- класи StandardClimateSensor, SmartAlertSensor
# та AirQualitySensor

class StandardClimateSensor(AbstractSensor):
    """Стандартний сенсор, що зберігає базові кліматичні показники."""

    def _init_csv(self):
        header = ["timestamp", "temperature", "humidity", "pressure"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)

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
            writer = csv.writer(f)
            writer.writerow([
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure
            ])


class SmartAlertSensor(StandardClimateSensor):
    """Розумний сенсор, що успадковує стандартний, але додає логіку тривог (Alerts)."""

    def _init_csv(self):
        # Перевизначення для додавання колонки alert
        header = ["timestamp", "temperature", "humidity", "pressure", "alert"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        # Виклик батьківського методу (повторне використання коду)
        reading = super().read(timestamp)

        # Додавання специфічної логіки: тривога, якщо температура > 26 або < 18
        if reading.temperature > 26.0 or reading.temperature < 18.0:
            reading.alert = True

        return reading

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure,
                "YES" if reading.alert else "NO"
            ])


# [Завдання B] Розширення ієрархії -- екологічний сенсор якості повітря

class AirQualitySensor(StandardClimateSensor):
    """
    Екологічний сенсор: успадковує стандартний кліматичний сенсор
    та додатково вимірює концентрацію CO2 (ppm).
    """

    CO2_MIN = 400          # нижня межа генерації, ppm
    CO2_MAX = 2000         # верхня межа генерації, ppm
    CO2_THRESHOLD = 1000   # поріг, вище якого виводиться попередження, ppm

    def _init_csv(self):
        # Перевизначення для додавання колонки co2
        header = ["timestamp", "temperature", "humidity", "pressure", "co2"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        # Базові кліматичні показники -- з батьківського класу
        reading = super().read(timestamp)

        # Додатковий показник: CO2, випадково від 400 до 2000 ppm
        reading.co2 = random.randint(self.CO2_MIN, self.CO2_MAX)

        if reading.co2 > self.CO2_THRESHOLD:
            print(f"  [УВАГА] {reading.timestamp} | {self.name}: "
                  f"високий рівень CO2 = {reading.co2} ppm "
                  f"(> {self.CO2_THRESHOLD} ppm). Рекомендовано провітрити приміщення!")

        return reading

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure,
                reading.co2
            ])


# Опис процедури моделювання (Simulation) -- імітація роботи сенсорів на заданому діапазоні часу

def simulate(sensors: list[AbstractSensor], start_dt: datetime, end_dt: datetime,
             step_minutes: int):
    print("\nЗапуск симуляції...")
    current = start_dt
    steps = 0

    while current <= end_dt:
        for s in sensors:
            # Демонстрація поліморфізму: викликаються різні методи read() та save()
            # залежно від конкретного класу сенсора
            # (StandardClimateSensor, SmartAlertSensor чи AirQualitySensor)
            data = s.read(current)
            s.save(data)
        current += timedelta(minutes=step_minutes)
        steps += 1

    print(f"Симуляція завершена. Виконано {steps} кроків.")


# Фабрика сенсорів: тип з конфігурації -> клас
SENSOR_TYPES: dict[str, type[AbstractSensor]] = {
    "standard": StandardClimateSensor,
    "smart": SmartAlertSensor,
    "air_quality": AirQualitySensor,
}


# Головна програма - створює оточення та сенсори за конфігурацією, проводить моделювання

def main():
    print("=== Об'єктно-орієнтований симулятор сенсорів ===")

    config = configparser.ConfigParser()
    config.read("config.ini", encoding="utf-8")  # Використовуємо файл конфігурації з умови

    env = Environment(
        base_temp=config.getfloat("environment", "base_temperature", fallback=22.5),
        base_hum=config.getint("environment", "base_humidity", fallback=45),
        base_pres=config.getint("environment", "base_pressure", fallback=101200)
    )

    start_dt = datetime.fromisoformat(config.get("simulation", "start"))
    end_dt = datetime.fromisoformat(config.get("simulation", "end"))
    freq = config.getint("simulation", "frequency", fallback=2)
    step_minutes = int(60 / freq)

    sensors = []

    print("\nІніціалізація сенсорів:")
    for section in config.sections():
        if section.startswith("sensor"):
            name = config.get(section, "name", fallback=None)
            lat = config.getfloat(section, "lat")
            lon = config.getfloat(section, "lon")

            # Зчитуємо тип сенсора (за замовчуванням 'standard')
            sensor_type = config.get(section, "type", fallback="standard").lower().strip()

            # Фабрична логіка вибору класу
            sensor_cls = SENSOR_TYPES.get(sensor_type, StandardClimateSensor)
            sensor = sensor_cls(lat=lat, lon=lon, name=name, env=env)

            sensors.append(sensor)
            # Демонстрація роботи магічних методів __str__ та __repr__
            print(f"Створено: {repr(sensor)} -> {sensor}")

    print(f"\nУсього сенсорів у пулі: {len(sensors)}")

    simulate(sensors, start_dt, end_dt, step_minutes)

    print("\nГотово. Дані згруповані у директорії 'sensor_data/'.")


if __name__ == "__main__":
    main()
