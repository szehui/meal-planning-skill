#!/usr/bin/env python3
"""Classify a 7-day Open-Meteo forecast into meal biases for weekly meal planning.

Usage:
  meal_weather.py                      # 7-day home forecast (Glen Allen, VA)
  meal_weather.py --days 5
  meal_weather.py --place "Denver, CO"
  meal_weather.py --json               # machine-readable output

Emits one line per day: date | high/low | condition | class | meal bias.
Classification thresholds and biases mirror references/weather-rules.md.
"""
import argparse
import json
import urllib.parse
import urllib.request
from datetime import datetime

HOME_LAT, HOME_LON = 37.66598, -77.50637
TZ = "America/New_York"

WMO = {
    0: "Clear", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog", 51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    56: "Freezing drizzle", 57: "Freezing drizzle", 61: "Slight rain", 63: "Moderate rain",
    65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain", 71: "Slight snow",
    73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains", 80: "Rain showers",
    81: "Rain showers", 82: "Violent showers", 85: "Snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm+hail", 99: "Thunderstorm+heavy hail",
}

BIAS = {
    "cold":  "soups, stews, roasts, braises, baked pasta",
    "cool":  "casseroles, sheet-pan, one-pot, warm bowls",
    "mild":  "stir-fry, tacos, pasta, grain bowls",
    "warm":  "grilled, light, quick-cook",
    "hot":   "no-cook, cold, minimal heat",
    "rainy": "comfort food, baked, slow-cook",
    "snowy": "heavy comfort, long-cook stews",
}


def f(c):
    return c * 9 / 5 + 32


def classify(high_f, precip_prob, code):
    """Return (class, bias). Rain/snow overrides temperature (weather-rules.md)."""
    is_snow = (71 <= code <= 77) or code in (85, 86) or code in (66, 67)
    # Wet sky = overcast, drizzle, rain, showers, or storm. A clear/sunny code with a
    # high precip probability is contradictory data and defers to temperature.
    is_wet = code == 3 or (51 <= code <= 67) or (80 <= code <= 82) or code >= 95
    is_rain = precip_prob >= 40 and is_wet and not is_snow
    if is_snow:
        cls = "snowy"
    elif is_rain:
        cls = "rainy"
    elif high_f < 50:
        cls = "cold"
    elif high_f < 65:
        cls = "cool"
    elif high_f < 80:
        cls = "mild"
    elif high_f <= 85:
        cls = "warm"
    else:
        cls = "hot"
    return cls, BIAS[cls]


def fetch(lat, lon, tz, days):
    url = (
        "https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        "&daily=temperature_2m_max,temperature_2m_min,weathercode,precipitation_probability_max"
        f"&timezone={urllib.parse.quote(tz)}&forecast_days={days}"
    )
    return json.loads(urllib.request.urlopen(url, timeout=20).read())


def geocode(place):
    url = ("https://geocoding-api.open-meteo.com/v1/search?name="
           + urllib.parse.quote(place) + "&count=1&language=en&format=json")
    r = (json.loads(urllib.request.urlopen(url, timeout=20).read()).get("results") or [])
    if not r:
        return None
    g = r[0]
    return g["latitude"], g["longitude"], g.get("timezone") or TZ, g.get("name")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--place")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.place:
        g = geocode(a.place)
        if not g:
            print(f"WEATHER unavailable: could not geocode '{a.place}'")
            return
        lat, lon, tz, _ = g
    else:
        lat = a.lat if a.lat is not None else HOME_LAT
        lon = a.lon if a.lon is not None else HOME_LON
        tz = TZ

    try:
        d = fetch(lat, lon, tz, a.days)
    except Exception as e:
        print(f"WEATHER unavailable: {e}")
        return

    daily = d["daily"]
    now = datetime.now().strftime("%Y-%m-%d")
    rows = []
    for i in range(min(a.days, len(daily["time"]))):
        date = daily["time"][i]
        hi = f(daily["temperature_2m_max"][i])
        lo = f(daily["temperature_2m_min"][i])
        code = daily["weathercode"][i]
        rain = daily["precipitation_probability_max"][i]
        cls, bias = classify(hi, rain, code)
        rows.append({
            "date": date, "today": date == now, "high_f": round(hi),
            "low_f": round(lo), "condition": WMO.get(code, "?"),
            "rain_pct": rain, "class": cls, "bias": bias,
        })

    if a.json:
        print(json.dumps(rows, indent=2))
        return

    for r in rows:
        tag = " (TODAY)" if r["today"] else ""
        print(f"{r['date']}{tag}: {r['high_f']}°F/{r['low_f']}°F, "
              f"{r['condition']} (rain {r['rain_pct']}%) -> {r['class']}: {r['bias']}")


if __name__ == "__main__":
    main()
