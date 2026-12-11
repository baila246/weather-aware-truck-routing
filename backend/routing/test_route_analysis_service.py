import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from .route_analysis_service import analyze_routes


def test_route_analysis_service():
    print("Starting complete route analysis test...")

    result = analyze_routes(
        origin="Denver, Colorado",
        destination="Colorado Springs, Colorado",
        departure_time="2026-12-10T12:00:00+00:00",
        load_weight=25000,
        interval_miles=25,
    )

    print("\nAnalysis status:", result["status"])
    print("Origin:", result["origin"])
    print("Destination:", result["destination"])

    print("\nRoutes generated:", len(result["routes"]))

    for route in result["routes"]:
        print("\nRoute rank:", route["rank"])
        print("Route ID:", route["route"]["route_id"])
        print("Distance:", route["score"]["distance_miles"])
        print("Duration:", route["score"]["duration_hours"])
        print("Severe miles:", route["score"]["severe_miles"])
        print("High miles:", route["score"]["high_miles"])
        print("Average risk:", route["score"]["average_risk_score"])
        print("Checkpoints:", len(route["checkpoints"]))

    recommended = result["recommended_route"]

    print("\nRecommended route:")
    print("Route ID:", recommended["route"]["route_id"])
    print("Rank:", recommended["rank"])

    assert result["status"] == "success"
    assert len(result["routes"]) >= 1
    assert recommended["rank"] == 1

    print("\nComplete route analysis test passed!")


if __name__ == "__main__":
    test_route_analysis_service()
