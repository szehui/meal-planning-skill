#!/usr/bin/env python3
"""Tests for meal_weather.classify — weather->meal classification rules."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from meal_weather import classify, BIAS


def test_cold():
    cls, bias = classify(45, 0, 0)
    assert cls == "cold"
    assert bias == BIAS["cold"]


def test_cool():
    assert classify(55, 5, 1)[0] == "cool"


def test_mild():
    assert classify(72, 10, 2)[0] == "mild"


def test_warm():
    assert classify(83, 0, 0)[0] == "warm"


def test_hot():
    assert classify(88, 0, 0)[0] == "hot"


def test_rainy_overrides_warm_temperature():
    # 75F but 70% rain -> rainy, not mild
    assert classify(75, 70, 61)[0] == "rainy"


def test_snow_overrides_temperature():
    # 52F high but snowing -> snowy
    assert classify(52, 74, 73)[0] == "snowy"


def test_freezing_rain_is_snowy():
    assert classify(52, 74, 66)[0] == "snowy"


def test_rain_requires_precip_and_weather_code():
    # Clear code 0 with high precip reported is contradictory -> defer to temperature
    assert classify(72, 50, 0)[0] == "mild"


def test_rain_needs_wet_sky_code():
    # Overcast (code 3) + high precip -> rainy; overcast + low precip -> temperature
    assert classify(72, 70, 3)[0] == "rainy"
    assert classify(72, 10, 3)[0] == "mild"


def test_boundaries():
    assert classify(49.9, 0, 0)[0] == "cold"
    assert classify(50, 0, 0)[0] == "cool"
    assert classify(80, 0, 0)[0] == "warm"
    assert classify(86, 0, 0)[0] == "hot"


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL {name}: {e}")
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
