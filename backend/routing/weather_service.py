import requests
import time
from datetime import datetime, timezone
from threading import Lock


WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"

CACHE_TTL_SECONDS = 15 * 60
MAX_CACHE_SIZE = 256

# Smaller batches reduce request load.
BATCH_SIZE = 10

# Minimum interval between outgoing requests.
REQUEST_INTERVAL_SECONDS = 2

_weather_cache = {}
_cache_lock = Lock()
_request_lock = Lock()
_last_request_time = 0


def _make_cache_key(latitude, longitude):
    return (
        round(float(latitude), 4),
        round(float(longitude), 4),
    )

def _make_weather_request(params):
    """
    Send weather requests with a short, bounded retry policy.
    Prevent long waits from exceeding the Gunicorn worker timeout.
    """

    global _last_request_time

    max_attempts = 2
    request_timeout = (5, 15)

    for attempt in range(max_attempts):

        try:
            with _request_lock:

                elapsed = time.monotonic() - _last_request_time

                if elapsed < REQUEST_INTERVAL_SECONDS:
                    time.sleep(
                        REQUEST_INTERVAL_SECONDS - elapsed
                    )

                response = requests.get(
                    WEATHER_API_URL,
                    params=params,
                    timeout=request_timeout,
                )

                _last_request_time = time.monotonic()

            if response.status_code == 429:

                if attempt == max_attempts - 1:
                    raise RuntimeError(
                        "Open-Meteo rate limit exceeded. "
                        "Please try again shortly."
                    )

                retry_after = response.headers.get("Retry-After")

                try:
                    delay = min(float(retry_after), 3) if retry_after else 2
                except (ValueError, TypeError):
                    delay = 2

                time.sleep(delay)
                continue

            response.raise_for_status()
            return response.json()

        except requests.RequestException as error:

            if attempt == max_attempts - 1:
                raise RuntimeError(
                    f"Weather API request failed: {error}"
                ) from error

            time.sleep(2)

    raise RuntimeError("Weather API request failed after retries.")


def fetch_weather_forecasts(locations):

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

        params = {
            "latitude": ",".join(str(key[0]) for key in batch),
            "longitude": ",".join(str(key[1]) for key in batch),
            "hourly": "wind_speed_10m,rain,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "forecast_days": 7,
        }

        try:

            data = _make_weather_request(params)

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

        except requests.RequestException as error:

            raise RuntimeError(
                f"Weather API request failed: {error}"
            ) from error

    return forecasts


def fetch_weather_forecast(latitude, longitude):

    key = _make_cache_key(latitude, longitude)

    forecasts = fetch_weather_forecasts([
        (latitude, longitude)
    ])

    return forecasts[key]


def get_weather_at_time(forecast, arrival_time):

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