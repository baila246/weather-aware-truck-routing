
"""
Route scoring utilities for the Spotter weather-aware routing assessment.

Routes are ranked using:
1. Fewest no-travel miles
2. Fewest severe-risk miles
3. Fewest high-risk miles
4. Lowest average risk
5. Shortest travel time
"""

RISK_POINTS = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "severe": 4,
    "no_travel": 5,
}


def score_route(route, analyzed_checkpoints):
    """
    Calculate risk-mile totals and a ranking key for one route.

    Each checkpoint's risk is assigned to the road segment
    between the previous checkpoint and the current checkpoint.
    """

    if not analyzed_checkpoints:
        raise ValueError(
            "A route must have analyzed checkpoints before scoring."
        )

    previous_distance = 0.0
    no_travel_miles = 0.0
    severe_miles = 0.0
    high_miles = 0.0
    weighted_risk_total = 0.0
    total_miles = 0.0

    for checkpoint in analyzed_checkpoints:
        current_distance = float(
            checkpoint["distance_from_start_miles"]
        )

        segment_miles = current_distance - previous_distance

        if segment_miles < 0:
            raise ValueError(
                "Checkpoint distances must be in increasing order."
            )

        risk = checkpoint["risk"]["overall_risk"].lower()

        if risk not in RISK_POINTS:
            raise ValueError(f"Unknown risk level: {risk}")

        if risk == "no_travel":
            no_travel_miles += segment_miles

        elif risk == "severe":
            severe_miles += segment_miles

        elif risk == "high":
            high_miles += segment_miles

        weighted_risk_total += (
            RISK_POINTS[risk] * segment_miles
        )

        total_miles += segment_miles
        previous_distance = current_distance

    average_risk = (
        weighted_risk_total / total_miles
        if total_miles > 0
        else 0.0
    )

    duration_hours = float(route["duration_hours"])

    # Lower values mean a better route.
    sort_key = (
        no_travel_miles,
        severe_miles,
        high_miles,
        average_risk,
        duration_hours,
    )

    return {
        "route_id": route.get("route_id"),
        "distance_miles": float(route["distance_miles"]),
        "duration_hours": duration_hours,
        "no_travel_miles": round(no_travel_miles, 2),
        "severe_miles": round(severe_miles, 2),
        "high_miles": round(high_miles, 2),
        "average_risk_score": round(average_risk, 2),
        "sort_key": sort_key,
    }


def rank_routes(route_results):
    """
    Rank multiple routes from best to worst.

    Expected input:
    [
        {
            "route": route_dictionary,
            "checkpoints": analyzed_checkpoint_list
        }
    ]
    """

    if not route_results:
        raise ValueError("At least one route result is required.")

    scored_routes = []

    for result in route_results:
        score = score_route(
            result["route"],
            result["checkpoints"],
        )

        scored_routes.append({
            "route": result["route"],
            "checkpoints": result["checkpoints"],
            "score": score,
        })

    # Sort from safest to least safe, then by travel time.
    scored_routes.sort(
        key=lambda item: item["score"]["sort_key"]
    )

    for rank, item in enumerate(scored_routes, start=1):
        item["rank"] = rank

    return {
        "recommended_route": scored_routes[0],
        "ranked_routes": scored_routes,
    }
