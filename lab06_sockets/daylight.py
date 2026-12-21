"""
Лабораторна робота 06, варіант 2 -- робота з REST API Open-Meteo.

Отримання часу сходу/заходу сонця для заданих координат і визначення
стану «День/Ніч». Якщо вебсервіс недоступний (немає мережі, ліміт запитів,
помилка 4xx/5xx), час сходу/заходу обчислюється локально за астрономічною
формулою NOAA, тож центральний вузол продовжує працювати.
"""

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

import requests

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


@dataclass
class DaylightInfo:
    """Еталонні дані про світловий день (з API або з локального розрахунку)."""
    sunrise: datetime | None          # aware-datetime (з часовим поясом)
    sunset: datetime | None
    source: str                       # "Open-Meteo API" або "локальний розрахунок"
    is_day_api: bool | None = None    # поле current.is_day з API
    temperature: float | None = None  # поточна погода з API (для порівняння)
    humidity: float | None = None
    pressure_mm: float | None = None
    timezone_name: str = ""

    def is_day(self, now: datetime) -> bool:
        """День, якщо зараз між сходом і заходом сонця."""
        if self.sunrise is None or self.sunset is None:
            # Полярний день/ніч: орієнтуємось на прапорець API (або вважаємо ніч)
            return bool(self.is_day_api)
        return self.sunrise <= now < self.sunset

    def status(self, now: datetime) -> str:
        """Рядок на кшталт 'День (до заходу сонця 0 год 43 хв)'."""
        if self.is_day(now):
            left = self.sunset - now if self.sunset else None
            tail = f"до заходу сонця {_fmt_delta(left)}" if left else "полярний день"
            return f"День ({tail})"
        if self.sunrise and now < self.sunrise:
            return f"Ніч (до сходу сонця {_fmt_delta(self.sunrise - now)})"
        return "Ніч (сонце вже зайшло)"


def _fmt_delta(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    return f"{minutes // 60} год {minutes % 60:02d} хв"


# ------------------------------------------------------------------ REST API

def fetch_open_meteo(lat: float, lon: float, timeout: float = 5.0) -> dict:
    """
    GET-запит до Open-Meteo. Повертає розібраний JSON.
    Кидає requests.RequestException при мережевій помилці або коді 4xx/5xx.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,surface_pressure,is_day",
        "daily": "sunrise,sunset,daylight_duration",
        "timezone": "auto",
        "forecast_days": 1,
    }
    response = requests.get(OPEN_METEO_URL, params=params, timeout=timeout)
    response.raise_for_status()          # 400/404/429/500 -> HTTPError
    data = response.json()
    if data.get("error"):                # сервіс може повернути {"error": true, "reason": ...}
        raise requests.RequestException(data.get("reason", "помилка API"))
    return data


def parse_open_meteo(data: dict) -> DaylightInfo:
    """Перетворює JSON-відповідь Open-Meteo на DaylightInfo."""
    # Час у відповіді -- локальний час міста без зсуву; додаємо зсув з utc_offset_seconds
    tz = timezone(timedelta(seconds=int(data.get("utc_offset_seconds", 0))))
    daily = data["daily"]
    sunrise = datetime.fromisoformat(daily["sunrise"][0]).replace(tzinfo=tz)
    sunset = datetime.fromisoformat(daily["sunset"][0]).replace(tzinfo=tz)

    current = data.get("current", {})
    pressure_hpa = current.get("surface_pressure")
    return DaylightInfo(
        sunrise=sunrise,
        sunset=sunset,
        source="Open-Meteo API",
        is_day_api=bool(current["is_day"]) if "is_day" in current else None,
        temperature=current.get("temperature_2m"),
        humidity=current.get("relative_humidity_2m"),
        # 1 гПа ≈ 0.750062 мм рт. ст.
        pressure_mm=round(pressure_hpa * 0.750062, 1) if pressure_hpa else None,
        timezone_name=data.get("timezone", ""),
    )


# ------------------------------------------------------------------ резервний розрахунок

def calc_sun_times(lat: float, lon: float, day: date,
                   tz: timezone) -> tuple[datetime | None, datetime | None]:
    """
    Наближений час сходу/заходу сонця (алгоритм NOAA, точність ~1-2 хв).
    Повертає (None, None) для полярного дня/ночі.
    """
    n = day.timetuple().tm_yday
    gamma = 2 * math.pi / 365 * (n - 1)
    # Рівняння часу (хв) та схилення Сонця (рад)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                       - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    lat_r = math.radians(lat)
    # 90.833° -- зенітна відстань з урахуванням рефракції та радіуса диска
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(lat_r) * math.cos(decl))
              - math.tan(lat_r) * math.tan(decl))
    if not -1.0 <= cos_ha <= 1.0:
        return None, None
    ha = math.degrees(math.acos(cos_ha))

    midnight_utc = datetime.combine(day, time(0), tzinfo=timezone.utc)
    sunrise = midnight_utc + timedelta(minutes=720 - 4 * (lon + ha) - eqtime)
    sunset = midnight_utc + timedelta(minutes=720 - 4 * (lon - ha) - eqtime)
    return sunrise.astimezone(tz), sunset.astimezone(tz)


def local_daylight(lat: float, lon: float, now: datetime | None = None) -> DaylightInfo:
    """Резервний варіант без мережі: розрахунок для поточної дати і поясу ПК."""
    now = now or datetime.now().astimezone()
    sunrise, sunset = calc_sun_times(lat, lon, now.date(), now.tzinfo)
    return DaylightInfo(sunrise=sunrise, sunset=sunset, source="локальний розрахунок")
