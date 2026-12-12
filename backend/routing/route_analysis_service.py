from datetime import datetime

from .route_service import generate_routes
from .checkpoint_service import (
    generate_checkpoints,
    add_checkpoint_arrival_times,
)
from .route_weather_service import analyze_checkpoint_weather
from .weather_service import fetch_weather_forecasts
from .route_scoring import rank_routes


def analyze_routes(
    origin,
    destination,
    departure_time,
    load_weight,
    interval_miles=25,
):
    """
    Generate alternative routes, batch-fetch checkpoint weather,
    score each route, and return the recommended route.
    """

    # Validate departure time.
    try:
        departure_datetime = datetime.fromisoformat(
            departure_time.replace("Z", "+00:00")
        )
    except (ValueError, AttributeError):
        raise ValueError(
            "Invalid departure_time. Use an ISO 8601 datetime."
        )

    if departure_datetime.tzinfo is None:
        raise ValueError(
            "departure_time must include a timezone."
        )

    # Validate load weight.
    try:
        load_weight = float(load_weight)
    except (ValueError, TypeError):
        raise ValueError("load_weight must be a number.")

    if load_weight < 0:
        raise ValueError("load_weight cannot be negative.")

    if interval_miles not in (10, 25, 50):
        raise ValueError(
            "interval_miles must be 10, 25, or 50."
        )

    # Generate alternative routes.
    route_result = generate_routes(origin, destination)
    routes = route_result["routes"]

    if not routes:
        raise RuntimeError("No routes were returned.")

    # First generate checkpoints for every route.
    prepared_routes = []
    all_locations = []

    for route in routes:
        checkpoints = generate_checkpoints(
            route,
            interval_miles=interval_miles,
        )

        if route["duration_hours"] <= 0:
            raise RuntimeError(
                "Route duration must be greater than zero."
            )

        average_speed = (
            route["distance_miles"] / route["duration_hours"]
        )

        timed_checkpoints = add_checkpoint_arrival_times(
            checkpoints,
            departure_datetime,
            average_speed,
        )

        prepared_routes.append({
            "route": route,
            "checkpoints": timed_checkpoints,
        })

        all_locations.extend([
            (checkpoint["latitude"], checkpoint["longitude"])
            for checkpoint in timed_checkpoints
        ])

    # Fetch weather for all route checkpoints in batches.
    # Subsequent route-level calls reuse the cached forecasts.
    fetch_weather_forecasts(all_locations)

    analyzed_routes = []

    # Analyze each route using the already-cached forecasts.
    for item in prepared_routes:
        weather_checkpoints = analyze_checkpoint_weather(
            item["checkpoints"],
            load_weight,
            departure_datetime,
        )

        analyzed_routes.append({
            "route": item["route"],
            "checkpoints": weather_checkpoints,
        })

    # Rank routes and select the best option.
    ranking = rank_routes(analyzed_routes)

    ranked_routes = []

    for item in ranking["ranked_routes"]:
        ranked_routes.append({
            "rank": item["rank"],
            "route": item["route"],
            "score": {
                key: value
                for key, value in item["score"].items()
                if key != "sort_key"
            },
            "checkpoints": item["checkpoints"],
        })

    return {
        "status": "success",
        "origin": route_result["origin"],
        "destination": route_result["destination"],
        "departure_time": departure_datetime.isoformat(),
        "load_weight_lb": load_weight,
        "checkpoint_interval_miles": interval_miles,
        "recommended_route": ranked_routes[0],
        "routes": ranked_routes,
    }