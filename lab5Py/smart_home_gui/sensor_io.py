"""
Лабораторна робота 05 -- Варіант 2: експорт та імпорт парку сенсорів.

Підтримувані формати:
  * .csv -- заголовок name,lat,lon,type; один рядок = один сенсор;
  * .ini -- секції [sensor1], [sensor2], ... з ключами name, lat, lon, type
            (той самий формат, що й секції сенсорів у config.ini з ЛР4).

Модуль не залежить від tkinter, тому його можна тестувати окремо від GUI.
"""

import configparser
import csv
from dataclasses import dataclass
from pathlib import Path

VALID_TYPES = ("standard", "smart", "air_quality")
CSV_HEADER = ["name", "lat", "lon", "type"]


@dataclass
class SensorRecord:
    """Налаштування одного сенсора (рядок таблиці Treeview)."""
    name: str
    lat: float
    lon: float
    type: str = "standard"


class SensorFileError(Exception):
    """Файл неможливо прочитати як перелік сенсорів."""


def make_record(name, lat, lon, s_type) -> SensorRecord:
    """Перевіряє значення та створює SensorRecord. Кидає ValueError при помилці."""
    name = (name or "").strip()
    if not name:
        raise ValueError("порожня назва сенсора")

    try:
        lat_f = float(str(lat).strip().replace(",", "."))
        lon_f = float(str(lon).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"координати мають бути числами ('{lat}', '{lon}')") from None
    if not -90 <= lat_f <= 90:
        raise ValueError(f"широта {lat_f} поза межами [-90; 90]")
    if not -180 <= lon_f <= 180:
        raise ValueError(f"довгота {lon_f} поза межами [-180; 180]")

    s_type = (s_type or "standard").strip().lower()
    if s_type not in VALID_TYPES:
        raise ValueError(f"невідомий тип сенсора '{s_type}'")

    return SensorRecord(name=name, lat=lat_f, lon=lon_f, type=s_type)


# ---------------------------------------------------------------- Експорт

def export_sensors(path: str | Path, records: list[SensorRecord]) -> int:
    """Зберігає перелік сенсорів у .csv або .ini. Повертає кількість записів."""
    path = Path(path)
    if path.suffix.lower() == ".ini":
        _export_ini(path, records)
    else:
        _export_csv(path, records)
    return len(records)


def _export_csv(path: Path, records: list[SensorRecord]):
    # utf-8-sig -- щоб Excel коректно показував кирилицю
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADER)
        for r in records:
            writer.writerow([r.name, f"{r.lat:.4f}", f"{r.lon:.4f}", r.type])


def _export_ini(path: Path, records: list[SensorRecord]):
    config = configparser.ConfigParser()
    for i, r in enumerate(records, start=1):
        config[f"sensor{i}"] = {
            "name": r.name,
            "lat": f"{r.lat:.4f}",
            "lon": f"{r.lon:.4f}",
            "type": r.type,
        }
    with path.open("w", encoding="utf-8") as f:
        f.write("# Перелік сенсорів системи 'Розумний будинок' (ЛР5, варіант 2)\n")
        config.write(f)


# ---------------------------------------------------------------- Імпорт

def import_sensors(path: str | Path) -> tuple[list[SensorRecord], list[str]]:
    """
    Зчитує перелік сенсорів з .csv або .ini.
    Повертає (коректні записи, список повідомлень про пропущені рядки).
    """
    path = Path(path)
    if not path.is_file():
        raise SensorFileError(f"Файл не знайдено: {path}")
    if path.suffix.lower() == ".ini":
        return _import_ini(path)
    return _import_csv(path)


def _import_csv(path: Path) -> tuple[list[SensorRecord], list[str]]:
    records, errors = [], []
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = [h.strip().lower() for h in (reader.fieldnames or [])]
        missing = {"name", "lat", "lon"} - set(fields)
        if missing:
            raise SensorFileError(
                "У CSV-файлі немає обов'язкових колонок: " + ", ".join(sorted(missing)))
        reader.fieldnames = fields

        # start=2: рядок 1 -- заголовок
        for line_no, row in enumerate(reader, start=2):
            try:
                records.append(make_record(row.get("name"), row.get("lat"),
                                           row.get("lon"), row.get("type")))
            except ValueError as e:
                errors.append(f"рядок {line_no}: {e}")
    return records, errors


def _import_ini(path: Path) -> tuple[list[SensorRecord], list[str]]:
    config = configparser.ConfigParser()
    try:
        config.read(path, encoding="utf-8")
    except configparser.Error as e:
        raise SensorFileError(f"Помилка формату INI: {e}") from None

    sections = [s for s in config.sections() if s.lower().startswith("sensor")]
    if not sections:
        raise SensorFileError("У INI-файлі немає секцій [sensorN].")

    records, errors = [], []
    for section in sections:
        sec = config[section]
        try:
            records.append(make_record(sec.get("name"), sec.get("lat", ""),
                                       sec.get("lon", ""), sec.get("type")))
        except ValueError as e:
            errors.append(f"[{section}]: {e}")
    return records, errors
