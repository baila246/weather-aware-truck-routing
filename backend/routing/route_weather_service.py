from datetime import timedelta

from .weather_service import (
    fetch_weather_forecasts,
    get_weather_at_time,
)
from .risk_engine import calculate_weather_risk


def analyze_checkpoint_weather(
    checkpoints,
    load_weight,
    departure_datetime,
):
    """
    Analyze checkpoint weather using batch API requests.

    Fetches weather forecasts in batches, then calculates:
    1. Weather and risk at each checkpoint's arrival time.
    2. Hourly weather and risk for the next 48 hours.
    """

    locations = [
        (checkpoint["latitude"], checkpoint["longitude"])
        for checkpoint in checkpoints
    ]

    # Fetch all checkpoint forecasts in batches.
    forecasts = fetch_weather_forecasts(locations)

    analyzed_checkpoints = []

    for checkpoint in checkpoints:
        latitude = checkpoint["latitude"]
        longitude = checkpoint["longitude"]
        arrival_time = checkpoint["arrival_time"]

        cache_key = (
            round(float(latitude), 4),
            round(float(longitude), 4),
        )

        forecast = forecasts[cache_key]

        # Weather at estimated checkpoint arrival time.
        weather = get_weather_at_time(
            forecast,
            arrival_time,
        )

        # Risk at estimated checkpoint arrival time.
        risk = calculate_weather_risk(
            wind_mph=weather["wind_mph"],
            rain_in_hr=weather["rain_in_hr"],
            snow_in_hr=weather["snow_in_hr"],
            load_weight=load_weight,
        )

        # Preserve the existing 0–48 hour forecast.
        hourly_forecast = []

        for hour in range(49):
            forecast_time = departure_datetime + timedelta(hours=hour)

            hourly_weather = get_weather_at_time(
                forecast,
                forecast_time,
            )

            hourly_risk = calculate_weather_risk(
                wind_mph=hourly_weather["wind_mph"],
                rain_in_hr=hourly_weather["rain_in_hr"],
                snow_in_hr=hourly_weather["snow_in_hr"],
                load_weight=load_weight,
            )

            hourly_forecast.append({
                "offset_hours": hour,
                "forecast_time": hourly_weather["forecast_time"],
                "wind_mph": hourly_weather["wind_mph"],
                "rain_in_hr": hourly_weather["rain_in_hr"],
                "snow_in_hr": hourly_weather["snow_in_hr"],
                "risk": hourly_risk,
            })

        analyzed_checkpoints.append({
            **checkpoint,
            "weather": weather,
            "risk": risk,
            "hourly_forecast": hourly_forecast,
        })

        return analyzed_checkpoints