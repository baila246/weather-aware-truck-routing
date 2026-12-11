
from datetime import datetime, timezone

from .weather_service import get_weather_at_time


def run_tests():

    mock_forecast = {
        "hourly": {
            "time": [
                "2026-12-08T14:00",
                "2026-12-08T15:00",
                "2026-12-08T16:00"
            ],
            "wind_speed_10m": [20, 35, 50],
            "rain": [0.05, 0.20, 0.60],
            "snowfall": [0.0, 2.54, 5.08]
        }
    }

    arrival = datetime(
        2026, 12, 8, 15, 20,
        tzinfo=timezone.utc
    )

    result = get_weather_at_time(
        mock_forecast,
        arrival
    )

    assert result["wind_mph"] == 35
    assert result["rain_in_hr"] == 0.20
    assert result["snow_in_hr"] == 1.0

    print("Weather service tests passed!")
    print(result)


if __name__ == "__main__":
    run_tests()
