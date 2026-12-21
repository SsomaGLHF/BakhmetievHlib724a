"""
Модульні тести ЛР6 (варіант 2).
Запуск: python -m unittest test_lab06 -v
"""

import json
import socket
import tempfile
import threading
import time
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from central_hub import CentralHub
from daylight import calc_sun_times, parse_open_meteo
from models import TelemetryStorage, WeatherReading

GOOD = dict(sensor_id="S1", timestamp="2026-12-21T14:00:00", temperature=3.0,
            humidity=90.0, pressure=752.0, lux=1500.0, battery=80.0)

# Справжня відповідь Open-Meteo для Харкова (21.12.2026), скорочена
API_SAMPLE = {
    "latitude": 49.990532, "longitude": 36.21038, "utc_offset_seconds": 7200,
    "timezone": "Europe/Kyiv",
    "current": {"time": "2026-12-21T14:45", "temperature_2m": 2.8,
                "relative_humidity_2m": 100, "surface_pressure": 1004.9, "is_day": 1},
    "daily": {"time": ["2026-12-21"], "sunrise": ["2026-12-21T07:30"],
              "sunset": ["2026-12-21T15:35"], "daylight_duration": [29068.18]},
}


class ValidationTests(unittest.TestCase):
    def test_good_reading(self):
        self.assertTrue(WeatherReading(**GOOD).is_valid())

    def test_bounds(self):
        for field, value in [("lux", -0.1), ("lux", 120000.1), ("battery", -1),
                             ("battery", 100.5), ("temperature", 120),
                             ("humidity", 101), ("pressure", 500)]:
            with self.subTest(field=field, value=value):
                self.assertFalse(WeatherReading(**dict(GOOD, **{field: value})).is_valid())

    def test_boundaries_inclusive(self):
        self.assertTrue(WeatherReading(**dict(GOOD, lux=0, battery=0)).is_valid())
        self.assertTrue(WeatherReading(**dict(GOOD, lux=120000, battery=100)).is_valid())

    def test_nan_and_bad_timestamp(self):
        self.assertFalse(WeatherReading(**dict(GOOD, lux=float("nan"))).is_valid())
        self.assertFalse(WeatherReading(**dict(GOOD, timestamp="вчора")).is_valid())

    def test_from_dict_errors(self):
        with self.assertRaises(KeyError):
            WeatherReading.from_dict({"sensor_id": "S1"})
        with self.assertRaises(ValueError):
            WeatherReading.from_dict(dict(GOOD, lux="abc"))


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "log.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_invalid_not_saved(self):
        st = TelemetryStorage(self.path)
        self.assertFalse(st.save_reading(WeatherReading(**dict(GOOD, lux=-5))))
        self.assertEqual(len(st), 0)

    def test_concurrent_writes(self):
        """10 потоків × 30 записів: жоден запис не губиться, файл -- валідний JSON."""
        st = TelemetryStorage(self.path)

        def writer(n):
            for i in range(30):
                st.save_reading(WeatherReading(**dict(GOOD, sensor_id=f"S{n}", lux=i)))

        threads = [threading.Thread(target=writer, args=(n,)) for n in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(st), 300)
        self.assertEqual(len(json.loads(self.path.read_text(encoding="utf-8"))), 300)
        # повторне відкриття сховища підхоплює записи з файлу
        self.assertEqual(len(TelemetryStorage(self.path).get_latest_readings()), 300)


class DaylightTests(unittest.TestCase):
    def test_parse_api(self):
        info = parse_open_meteo(API_SAMPLE)
        self.assertEqual(info.sunrise.strftime("%H:%M"), "07:30")
        self.assertEqual(info.pressure_mm, 753.7)
        tz = info.sunrise.tzinfo
        self.assertTrue(info.is_day(datetime(2026, 12, 21, 14, 45, tzinfo=tz)))
        self.assertFalse(info.is_day(datetime(2026, 12, 21, 16, 0, tzinfo=tz)))
        self.assertTrue(info.status(datetime(2026, 12, 21, 6, 0, tzinfo=tz)).startswith("Ніч"))

    def test_local_calculation_close_to_api(self):
        """Резервний розрахунок відрізняється від API не більше ніж на 3 хв."""
        tz = timezone(timedelta(hours=2))
        sunrise, sunset = calc_sun_times(50.00, 36.23, date(2026, 12, 21), tz)
        api = parse_open_meteo(API_SAMPLE)
        self.assertLess(abs((sunrise - api.sunrise).total_seconds()), 180)
        self.assertLess(abs((sunset - api.sunset).total_seconds()), 180)

    def test_polar_night(self):
        self.assertEqual(calc_sun_times(80.0, 20.0, date(2026, 12, 21), timezone.utc),
                         (None, None))


class HubIntegrationTest(unittest.TestCase):
    """Справжній UDP-обмін: сервер у потоці, клієнт надсилає дейтаграми."""

    def test_udp_round_trip(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        hub = CentralHub(0, str(Path(tmp.name) / "t.json"), report_interval=3600)
        hub.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(hub.sock.close)
        hub.sock.bind(("127.0.0.1", 0))
        addr = hub.sock.getsockname()

        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(client.close)
        client.settimeout(2)

        def serve_one():
            data, address = hub.sock.recvfrom(4096)
            hub.handle_packet(data, address)

        answers = []
        for payload in (json.dumps(dict(GOOD, seq=1)).encode(), b"{broken",
                        json.dumps(dict(GOOD, seq=5, lux=-1)).encode()):
            t = threading.Thread(target=serve_one)
            t.start()
            client.sendto(payload, addr)
            answers.append(json.loads(client.recvfrom(1024)[0])["status"])
            t.join()
        self.assertEqual(answers, ["stored", "error", "rejected"])
        self.assertEqual(len(hub.storage), 1)
        self.assertEqual(hub.stats.lost.get("S1"), 3)   # seq 1 -> 5: втрачено 2,3,4


if __name__ == "__main__":
    unittest.main()
