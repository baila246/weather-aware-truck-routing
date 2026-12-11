
import os
import django
import requests

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from routing.route_service import (
    geocode_location,
    _get_headers,
    ROUTING_URL,
)

origin = geocode_location("Dallas, TX")
destination = geocode_location("Houston, TX")

waypoints = [
    geocode_location("Tyler, TX"),
    geocode_location("Waco, TX"),
    geocode_location("College Station, TX"),
]

routes_to_test = [
    ("Via Tyler", waypoints[0]),
    ("Via Waco", waypoints[1]),
    ("Via College Station", waypoints[2]),
]

for name, waypoint in routes_to_test:
    coordinates = [
        [origin["longitude"], origin["latitude"]],
        [waypoint["longitude"], waypoint["latitude"]],
        [destination["longitude"], destination["latitude"]],
    ]

    response = requests.post(
        f"{ROUTING_URL}/directions/driving-hgv/geojson",
        headers=_get_headers(),
        json={
            "coordinates": coordinates,
            "instructions": False,
        },
        timeout=60,
    )

    print("\n", name)
    print("HTTP STATUS:", response.status_code)

    if response.ok:
        features = response.json().get("features", [])

        for feature in features:
            summary = feature["properties"]["summary"]
            print(
                "Distance (miles):",
                round(summary["distance"] / 1609.344, 2),
            )
            print(
                "Duration (hours):",
                round(summary["duration"] / 3600, 2),
            )
            print(
                "Geometry points:",
                len(feature["geometry"]["coordinates"]),
            )
    else:
        print("API ERROR:", response.text)
