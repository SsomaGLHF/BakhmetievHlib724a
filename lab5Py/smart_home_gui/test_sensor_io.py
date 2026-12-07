"""
Модульні тести для експорту/імпорту парку сенсорів (варіант 2).
Запуск: python -m unittest test_sensor_io -v
"""

import tempfile
import unittest
from pathlib import Path

from sensor_io import (SensorRecord, SensorFileError, make_record,
                       export_sensors, import_sensors)

RECORDS = [
    SensorRecord("LivingRoom", 50.4501, 30.5234, "standard"),
    SensorRecord("Кухня", 50.4490, 30.5240, "smart"),
    SensorRecord("Office", 50.4520, 30.5265, "air_quality"),
]


class SensorIOTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_csv_round_trip(self):
        path = self.dir / "sensors.csv"
        self.assertEqual(export_sensors(path, RECORDS), 3)
        records, errors = import_sensors(path)
        self.assertEqual(records, RECORDS)
        self.assertEqual(errors, [])

    def test_ini_round_trip(self):
        path = self.dir / "sensors.ini"
        export_sensors(path, RECORDS)
        records, errors = import_sensors(path)
        self.assertEqual(records, RECORDS)
        self.assertEqual(errors, [])

    def test_csv_invalid_rows_are_skipped(self):
        path = self.dir / "bad.csv"
        path.write_text(
            "name,lat,lon,type\n"
            "Good,50.1,30.2,smart\n"
            ",50.1,30.2,smart\n"
            "BadLat,abc,30.2,standard\n"
            "BadType,50.1,30.2,laser\n"
            "OutOfRange,95,30.2,standard\n"
            "NoType,\"50,3\",30.4,\n",
            encoding="utf-8")
        records, errors = import_sensors(path)
        self.assertEqual([r.name for r in records], ["Good", "NoType"])
        self.assertEqual(records[1].lat, 50.3)      # кома як десятковий роздільник
        self.assertEqual(records[1].type, "standard")  # тип за замовчуванням
        self.assertEqual(len(errors), 4)
        self.assertTrue(errors[0].startswith("рядок 3"))

    def test_csv_without_required_columns(self):
        path = self.dir / "wrong.csv"
        path.write_text("a,b,c\n1,2,3\n", encoding="utf-8")
        with self.assertRaises(SensorFileError):
            import_sensors(path)

    def test_lab4_config_ini_is_importable(self):
        """Секції сенсорів з config.ini ЛР4 імпортуються, інші секції ігноруються."""
        path = self.dir / "config.ini"
        path.write_text(
            "[environment]\nbase_temperature = 22.5\n\n"
            "[sensor1]\nname = LivingRoom\nlat = 50.4501\nlon = 30.5234\ntype = standard\n\n"
            "[sensor2]\nname = Bedroom\nlat = 50.4512\nlon = 30.5201\ntype = air_quality\n",
            encoding="utf-8")
        records, errors = import_sensors(path)
        self.assertEqual([r.type for r in records], ["standard", "air_quality"])
        self.assertEqual(errors, [])

    def test_ini_without_sensor_sections(self):
        path = self.dir / "empty.ini"
        path.write_text("[environment]\nx = 1\n", encoding="utf-8")
        with self.assertRaises(SensorFileError):
            import_sensors(path)

    def test_missing_file(self):
        with self.assertRaises(SensorFileError):
            import_sensors(self.dir / "nope.csv")

    def test_make_record_validation(self):
        self.assertEqual(make_record(" A ", "1", "2", "SMART"),
                         SensorRecord("A", 1.0, 2.0, "smart"))
        with self.assertRaises(ValueError):
            make_record("A", "1", "200", "smart")


if __name__ == "__main__":
    unittest.main()
