
import os
import django
from datetime import datetime, timezone

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from .route_service import generate_routes
from .checkpoint_service import (
    generate_checkpoints,
    add_checkpoint_arrival_times,
)
from .route_weather_service import analyze_checkpoint_weather


def test_route_weather_service():
    print("Generating route...")

    result = generate_routes(
        "Denver, Colorado",
        "Colorado Springs, Colorado",
    )

    route = result["routes"][0]

    print("Route generated:", route["distance_miles"], "miles")

    checkpoints = generate_checkpoints(
        route,
        interval_miles=25,
    )

    average_speed = (
        route["distance_miles"] / route["duration_hours"]
    )

    departure_time = datetime.now(timezone.utc)

    checkpoints = add_checkpoint_arrival_times(
        checkpoints,
        departure_time,
        average_speed,
    )

    print("Analyzing checkpoint weather...")

    analyzed = analyze_checkpoint_weather(
        checkpoints,
        load_weight=25000,
        departure_datetime=departure_time,
     )
    for checkpoint in analyzed:
        print("\nCheckpoint:", checkpoint["checkpoint_number"])
        print("Distance:", checkpoint["distance_from_start_miles"])
        print("Weather:", checkpoint["weather"])
        print("Risk:", checkpoint["risk"])

    print("\nRoute weather test passed!")


if __name__ == "__main__":
    test_route_weather_service()
