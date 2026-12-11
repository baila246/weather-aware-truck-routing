
import os
import django
from datetime import datetime, timezone

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from routing.route_service import (
    geocode_location,
    get_route_alternatives,
)

from routing.checkpoint_service import (
    generate_checkpoints,
    add_checkpoint_arrival_times,
)

try:
    print("Generating test route...")

    origin = geocode_location("Denver, Colorado, USA")
    destination = geocode_location("Colorado Springs, Colorado, USA")

    routes = get_route_alternatives(origin, destination)

    route = routes[0]

    print(f"\nSelected route: {route['distance_miles']} miles")
    from routing.checkpoint_service import calculate_distance_miles

    geometry_distance = sum(
    calculate_distance_miles(
        route["geometry"][i - 1],
        route["geometry"][i],
    )
    for i in range(1, len(route["geometry"]))
    )

    print(f"Geometry distance: {geometry_distance:.2f} miles")

    checkpoints = generate_checkpoints(
        route,
        interval_miles=25,
    )

    average_speed = (
        route["distance_miles"] / route["duration_hours"]
    )

    departure_time = datetime(
        2026, 12, 9, 12, 0,
        tzinfo=timezone.utc,
    )

    timed_checkpoints = add_checkpoint_arrival_times(
        checkpoints,
        departure_time,
        average_speed,
    )

    print(f"\nTotal checkpoints: {len(timed_checkpoints)}")
    print("\nCheckpoint details:")

    for checkpoint in timed_checkpoints:
        print(checkpoint)

    print("\nCheckpoint test passed!")

except Exception as error:
    print("\nCheckpoint test failed:")
    print(error)
