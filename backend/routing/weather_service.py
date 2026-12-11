
import requests
import time
from datetime import datetime, timezone
from threading import Lock


WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

# Cache successful forecasts for 15 minutes.
CACHE_TTL_SECONDS = 15 * 60
MAX_CACHE_SIZE = 256

_weather_cache = {}
_cache_lock = Lock()


def fetch_weather_forecast(latitude, longitude):
    """
    Fetch hourly weather forecasts.

    Reuse cached forecasts for 15 minutes.
    Retry temporary API failures automatically.
    """

    cache_key = (
        round(float(latitude), 4),
        round(float(longitude), 4),
    )

    # Check cache first.
    with _cache_lock:
        cached = _weather_cache.get(cache_key)

        if cached:
            forecast, cached_at = cached

            if time.monotonic() - cached_at < CACHE_TTL_SECONDS:
                return forecast

            del _weather_cache[cache_key]

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": [
            "wind_speed_10m",
            "rain",
            "snowfall",
        ],
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "UTC",
        "forecast_days": 7,
    }

    retry_delays = [1, 2, 4]
    last_error = None

    for attempt in range(len(retry_delays) + 1):
        try:
            response = requests.get(
                WEATHER_API_URL,
                params=params,
                timeout=20,
            )

            response.raise_for_status()
            forecast = response.json()

            # Cache only successful responses.
            with _cache_lock:
                if len(_weather_cache) >= MAX_CACHE_SIZE:
                    oldest_key = min(
                        _weather_cache,
                        key=lambda key: _weather_cache[key][1],
                    )
                    del _weather_cache[oldest_key]

                _weather_cache[cache_key] = (
                    forecast,
                    time.monotonic(),
                )

            return forecast

        except requests.RequestException as error:
            last_error = error

            status_code = (
                error.response.status_code
                if error.response is not None
                else None
            )

            retryable = (
                status_code is None
                or status_code in (429, 500, 502, 503, 504)
            )

            if not retryable or attempt == len(retry_delays):
                break

            time.sleep(retry_delays[attempt])

    raise RuntimeError(
        f"Weather API request failed after retries: {last_error}"
    ) from last_error


def get_weather_at_time(forecast, arrival_time):
    """
    Find the closest hourly forecast to the
    truck's estimated checkpoint arrival time.
    """

    if isinstance(arrival_time, str):
        arrival_time = datetime.fromisoformat(
            arrival_time.replace("Z", "+00:00")
        )

    if arrival_time.tzinfo is None:
        raise ValueError(
            "arrival_time must include a timezone."
        )

    arrival_time = arrival_time.astimezone(timezone.utc)

    hourly = forecast.get("hourly", {})
    times = hourly.get("time", [])

    if not times:
        raise ValueError("No hourly forecast available.")

    forecast_times = [
        datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).replace(tzinfo=timezone.utc)
        for value in times
    ]

    if (
        arrival_time < forecast_times[0]
        or arrival_time > forecast_times[-1]
    ):
        raise ValueError(
            f"Requested time {arrival_time.isoformat()} is outside "
            f"the available forecast range "
            f"({forecast_times[0].isoformat()} to "
            f"{forecast_times[-1].isoformat()})."
        )

    closest_index = min(
        range(len(forecast_times)),
        key=lambda i: abs(forecast_times[i] - arrival_time)
    )

    def get_value(field):
        values = hourly.get(field, [])

        if closest_index >= len(values):
            return None

        return values[closest_index]

    snowfall_cm = get_value("snowfall")

    return {
        "forecast_time": forecast_times[closest_index].isoformat(),
        "wind_mph": get_value("wind_speed_10m"),
        "rain_in_hr": get_value("rain"),
        "snow_in_hr": (
            snowfall_cm / 2.54
            if snowfall_cm is not None
            else None
        ),
    }