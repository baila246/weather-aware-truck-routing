
from datetime import timedelta

from .weather_service import (
    fetch_weather_forecast,
    get_weather_at_time,
)
from .risk_engine import calculate_weather_risk


def analyze_checkpoint_weather(
    checkpoints,
    load_weight,
    departure_datetime,
):
    """
    Fetch weather for each checkpoint.

    Calculate:
    1. Weather and risk at the estimated checkpoint arrival time.
    2. Hourly weather and risk for the next 48 hours.
    """

    analyzed_checkpoints = []

    for checkpoint in checkpoints:
        latitude = checkpoint["latitude"]
        longitude = checkpoint["longitude"]
        arrival_time = checkpoint["arrival_time"]

        # Fetch forecast for this checkpoint
        forecast = fetch_weather_forecast(latitude, longitude)

        # Weather at the estimated checkpoint arrival time
        weather = get_weather_at_time(forecast, arrival_time)

        # Risk at the estimated checkpoint arrival time
        risk = calculate_weather_risk(
            wind_mph=weather["wind_mph"],
            rain_in_hr=weather["rain_in_hr"],
            snow_in_hr=weather["snow_in_hr"],
            load_weight=load_weight,
        )

        # Build the 0–48 hour forecast for the heatmap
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

        analyzed_checkpoint = {
            **checkpoint,
            "weather": weather,
            "risk": risk,
            "hourly_forecast": hourly_forecast,
        }

        analyzed_checkpoints.append(analyzed_checkpoint)

    return analyzed_checkpoints
