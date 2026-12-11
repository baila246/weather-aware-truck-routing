
from .route_scoring import score_route, rank_routes


def create_test_checkpoints(risk_levels):
    """Create sample checkpoints for testing."""

    checkpoints = []

    for index, risk in enumerate(risk_levels, start=1):
        checkpoints.append({
            "checkpoint_number": index,
            "distance_from_start_miles": index * 25,
            "risk": {
                "overall_risk": risk
            }
        })

    return checkpoints


def test_route_scoring():
    route_a = {
        "route_id": "route_1",
        "distance_miles": 100,
        "duration_hours": 2.0,
    }

    route_b = {
        "route_id": "route_2",
        "distance_miles": 100,
        "duration_hours": 2.5,
    }

    # Route A has high and severe risk.
    checkpoints_a = create_test_checkpoints([
        "low",
        "high",
        "severe",
        "low",
    ])

    # Route B has only low and moderate risk.
    checkpoints_b = create_test_checkpoints([
        "low",
        "moderate",
        "low",
        "moderate",
    ])

    score_a = score_route(route_a, checkpoints_a)
    score_b = score_route(route_b, checkpoints_b)

    print("Route A score:", score_a)
    print("Route B score:", score_b)

    results = rank_routes([
        {
            "route": route_a,
            "checkpoints": checkpoints_a,
        },
        {
            "route": route_b,
            "checkpoints": checkpoints_b,
        },
    ])

    recommended = results["recommended_route"]

    print("\nRecommended route:", recommended["route"]["route_id"])

    assert recommended["route"]["route_id"] == "route_2"

    print("\nAll route scoring tests passed!")


if __name__ == "__main__":
    test_route_scoring()
