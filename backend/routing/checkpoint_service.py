
from datetime import timedelta
from math import radians, sin, cos, sqrt, atan2


EARTH_RADIUS_MILES = 3958.8



def calculate_distance_miles(point_a, point_b):
    """
    Calculate distance between two coordinates using Haversine.
    Coordinates are in [longitude, latitude] format.
    """

    lon1, lat1 = point_a
    lon2, lat2 = point_b

    lat1 = radians(lat1)
    lat2 = radians(lat2)

    delta_lat = lat2 - lat1
    delta_lon = radians(lon2 - lon1)

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return EARTH_RADIUS_MILES * c



def generate_checkpoints(route, interval_miles=25):
    """
    Generate checkpoints along a route at regular distance intervals.

    route must contain:
        geometry: [[longitude, latitude], ...]
        distance_miles: total route distance

    The returned checkpoints include cumulative route distance.
    """

    if interval_miles not in (10, 25, 50):
        raise ValueError("Interval must be 10, 25, or 50 miles.")

    coordinates = route.get("geometry", [])

    if len(coordinates) < 2:
        raise ValueError("Route must contain at least two coordinates.")

    checkpoints = []
    cumulative_distance = 0.0
    next_checkpoint = interval_miles

    for index in range(1, len(coordinates)):
        previous_point = coordinates[index - 1]
        current_point = coordinates[index]

        segment_distance = calculate_distance_miles(
            previous_point,
            current_point,
        )

        if segment_distance <= 0:
            continue

        segment_start_distance = cumulative_distance
        segment_end_distance = cumulative_distance + segment_distance

        while next_checkpoint <= segment_end_distance:
            fraction = (
                next_checkpoint - segment_start_distance
            ) / segment_distance

            longitude = (
                previous_point[0]
                + fraction * (current_point[0] - previous_point[0])
            )

            latitude = (
                previous_point[1]
                + fraction * (current_point[1] - previous_point[1])
            )

            checkpoints.append({
                "checkpoint_number": len(checkpoints) + 1,
                "distance_from_start_miles": round(next_checkpoint, 2),
                "latitude": latitude,
                "longitude": longitude,
            })

            next_checkpoint += interval_miles

        cumulative_distance = segment_end_distance

    # Always include the destination as the final checkpoint.
    destination = coordinates[-1]

    if (
        not checkpoints
        or checkpoints[-1]["distance_from_start_miles"]
        < cumulative_distance
    ):
        checkpoints.append({
            "checkpoint_number": len(checkpoints) + 1,
            "distance_from_start_miles": round(cumulative_distance, 2),
            "latitude": destination[1],
            "longitude": destination[0],
        })

    return checkpoints


def add_checkpoint_arrival_times(
    checkpoints,
    departure_time,
    average_speed_mph,
):
    """
    Estimate each checkpoint's arrival time.

    departure_time must be a timezone-aware datetime.
    """

    if average_speed_mph <= 0:
        raise ValueError("Average speed must be greater than zero.")

    if departure_time.tzinfo is None:
        raise ValueError("Departure time must include a timezone.")

    timed_checkpoints = []

    for checkpoint in checkpoints:
        distance = checkpoint["distance_from_start_miles"]

        travel_hours = distance / average_speed_mph

        arrival_time = departure_time + timedelta(
            hours=travel_hours
        )

        timed_checkpoints.append({
            **checkpoint,
            "arrival_time": arrival_time.isoformat(),
        })

    return timed_checkpoints
