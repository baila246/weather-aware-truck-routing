
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from routing.route_service import (
    geocode_location,
    get_route_alternatives,
)

try:
    origin = geocode_location("Denver, Colorado, USA")
    destination = geocode_location("Colorado Springs, Colorado, USA")

    print("\nLocations found successfully!")

    routes = get_route_alternatives(origin, destination)

    print(f"\nRoutes generated: {len(routes)}")

    for route in routes:
        print(f"\nRoute {route['route_id']}")
        print(f"Distance: {route['distance_miles']} miles")
        print(f"Duration: {route['duration_hours']} hours")
        print(f"Coordinates: {len(route['geometry'])} points")

except Exception as error:
    print("\nRoute test failed:")
    print(error)

