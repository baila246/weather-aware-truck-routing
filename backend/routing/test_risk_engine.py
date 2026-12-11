
from .risk_engine import calculate_weather_risk


def test_wind_rules():
    cases = [
        (20, 25000, "low"),
        (25, 25000, "moderate"),
        (35, 25000, "high"),
        (45, 25000, "severe"),
        (45, 30001, "no_travel"),
        (55, 10000, "no_travel"),
        (40, 40000, "high"),
        (40, 40001, "severe"),
    ]

    for wind, load, expected in cases:
        result = calculate_weather_risk(
            wind_mph=wind,
            rain_in_hr=0,
            snow_in_hr=0,
            load_weight=load
        )

        assert result["wind_risk"] == expected, (
            f"Wind {wind}, load {load}: "
            f"expected {expected}, "
            f"got {result['wind_risk']}"
        )


def test_rain_rules():
    cases = [
        (0.05, "low"),
        (0.10, "moderate"),
        (0.25, "high"),
        (0.50, "severe"),
        (1.00, "severe"),
        (1.01, "no_travel"),
    ]

    for rain, expected in cases:
        result = calculate_weather_risk(
            wind_mph=10,
            rain_in_hr=rain,
            snow_in_hr=0,
            load_weight=20000
        )

        assert result["rain_risk"] == expected


def test_snow_rules():
    cases = [
        (0.2, "low"),
        (0.5, "moderate"),
        (1.0, "high"),
        (2.0, "severe"),
        (3.0, "severe"),
        (3.1, "no_travel"),
    ]

    for snow, expected in cases:
        result = calculate_weather_risk(
            wind_mph=10,
            rain_in_hr=0,
            snow_in_hr=snow,
            load_weight=20000
        )

        assert result["snow_risk"] == expected


def run_tests():
    test_wind_rules()
    test_rain_rules()
    test_snow_rules()

    print("All weather risk boundary tests passed!")
    print("Wind rules: PASS")
    print("Rain rules: PASS")
    print("Snow rules: PASS")


if __name__ == "__main__":
    run_tests()
