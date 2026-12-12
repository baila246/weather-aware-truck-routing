import requests
import time
from datetime import datetime, timezone
from threading import Lock


WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

CACHE_TTL_SECONDS = 15 * 60
MAX_CACHE_SIZE = 256
BATCH_SIZE = 50

_weather_cache = {}
_cache_lock = Lock()


def _make_cache_key(latitude, longitude):
    return (
        round(float(latitude), 4),
        round(float(longitude), 4),
    )


def fetch_weather_forecasts(locations):
    """
    Fetch forecasts for multiple locations using batch requests.

    locations: list of (latitude, longitude) tuples.

    Returns:
        Dictionary mapping coordinate cache keys to forecasts.
    """

    forecasts = {}
    locations_to_fetch = {}

    # Check cache and remove duplicate coordinates.
    with _cache_lock:
        for latitude, longitude in locations:
            key = _make_cache_key(latitude, longitude)

            cached = _weather_cache.get(key)

            if cached:
                forecast, cached_at = cached

                if time.monotonic() - cached_at < CACHE_TTL_SECONDS:
                    forecasts[key] = forecast
                    continue

                del _weather_cache[key]

            locations_to_fetch[key] = key

    pending_locations = list(locations_to_fetch.values())

    # Fetch uncached locations in batches.
    for start in range(0, len(pending_locations), BATCH_SIZE):
        batch = pending_locations[start:start + BATCH_SIZE]

        latitudes = [str(key[0]) for key in batch]
        longitudes = [str(key[1]) for key in batch]

        params = {
            "latitude": ",".join(latitudes),
            "longitude": ",".join(longitudes),
            "hourly": "wind_speed_10m,rain,snowfall",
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
                    timeout=60,
                )

                response.raise_for_status()
                data = response.json()

                # Open-Meteo returns a list for multiple locations.
                if isinstance(data, dict):
                    batch_forecasts = [data]
                else:
                    batch_forecasts = data

                if len(batch_forecasts) != len(batch):
                    raise RuntimeError(
                        "Weather API returned an unexpected "
                        "number of location forecasts."
                    )

                with _cache_lock:
                    for key, forecast in zip(batch, batch_forecasts):
                        forecasts[key] = forecast

                        if len(_weather_cache) >= MAX_CACHE_SIZE:
                            oldest_key = min(
                                _weather_cache,
                                key=lambda item: _weather_cache[item][1],
                            )
                            del _weather_cache[oldest_key]

                        _weather_cache[key] = (
                            forecast,
                            time.monotonic(),
                        )

                break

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

        else:
            last_error = RuntimeError("Weather request failed.")

        if last_error is not None:
            raise RuntimeError(
                f"Weather API batch request failed: {last_error}"
            ) from last_error

    return forecasts


def fetch_weather_forecast(latitude, longitude):
    """
    Fetch one forecast using the batch function.
    Maintains compatibility with existing code.
    """

    key = _make_cache_key(latitude, longitude)

    forecasts = fetch_weather_forecasts([
        (latitude, longitude)
    ])

    return forecasts[key]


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