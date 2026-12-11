
"""
Fuel stop optimization using simulated fuel stations.

IMPORTANT:
All station locations and prices generated here are DEMO DATA.
They are not real fuel stations or live fuel prices.
"""

from math import radians, sin, cos, sqrt, atan2


MAX_RANGE_MILES = 500
FUEL_ECONOMY_MPG = 6

# Clearly labelled sample fuel prices in USD per gallon.
SAMPLE_FUEL_PRICES = [3.05, 3.15, 3.25, 3.35, 3.45]


def calculate_distance_miles(point1, point2):
    """Calculate distance between two [longitude, latitude] points."""

    lon1, lat1 = point1
    lon2, lat2 = point2

    earth_radius_miles = 3958.8

    lat1 = radians(lat1)
    lat2 = radians(lat2)

    dlat = lat2 - lat1
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    return earth_radius_miles * 2 * atan2(
        sqrt(a),
        sqrt(1 - a)
    )


def generate_sample_fuel_stations(route, spacing_miles=100):
    """
    Generate simulated stations along a route.

    Prices and locations are for demonstration only.
    """

    coordinates = route.get("geometry", [])

    if len(coordinates) < 2:
        raise ValueError("Route geometry is missing or invalid.")

    stations = []
    accumulated_distance = 0
    next_station_distance = spacing_miles

    for index in range(1, len(coordinates)):
        segment_distance = calculate_distance_miles(
            coordinates[index - 1],
            coordinates[index]
        )

        accumulated_distance += segment_distance

        if accumulated_distance >= next_station_distance:
            coordinate = coordinates[index]

            station_number = len(stations)

            stations.append({
                "station_id": f"DEMO-{station_number + 1}",
                "name": f"Demo Fuel Station {station_number + 1}",
                "longitude": coordinate[0],
                "latitude": coordinate[1],
                "distance_from_origin_miles": round(
                    accumulated_distance, 2
                ),
                "price_per_gallon_usd": SAMPLE_FUEL_PRICES[
                    station_number % len(SAMPLE_FUEL_PRICES)
                ],
                "data_type": "SIMULATED_DEMO_DATA",
            })

            next_station_distance += spacing_miles

    return stations



def optimize_fuel_stops(route):
    """
    Find the lowest-cost sequence of simulated fuel stops.

    Assumptions:
    - Vehicle starts with a full tank.
    - Maximum range is 500 miles.
    - Fuel economy is 6 MPG.
    - All fuel prices are simulated demo prices.
    """

    total_distance = float(route["distance_miles"])

    if total_distance <= 0:
        raise ValueError("Route distance must be positive.")

    stations = generate_sample_fuel_stations(route)

    # No refuelling is necessary for routes within the initial range.
    if total_distance <= MAX_RANGE_MILES:
        return {
            "maximum_vehicle_range_miles": MAX_RANGE_MILES,
            "assumed_fuel_economy_mpg": FUEL_ECONOMY_MPG,
            "fuel_data_source": "SIMULATED_DEMO_DATA",
            "total_route_distance_miles": total_distance,
            "fuel_stops_required": 0,
            "estimated_refueling_cost_usd": 0,
            "fuel_stops": [],
        }

    stations.sort(
        key=lambda station: station["distance_from_origin_miles"]
    )

    # Build route nodes: origin, fuel stations, and destination.
    nodes = [None] + stations + [None]
    positions = [0.0] + [
        station["distance_from_origin_miles"]
        for station in stations
    ] + [total_distance]

    destination_index = len(nodes) - 1

    # Dynamic programming: minimum fuel cost to reach each node.
    best_cost = [float("inf")] * len(nodes)
    previous_node = [None] * len(nodes)

    best_cost[0] = 0.0

    for current in range(len(nodes)):
        if best_cost[current] == float("inf"):
            continue

        for next_node in range(current + 1, len(nodes)):
            distance = positions[next_node] - positions[current]

            if distance <= 0:
                continue

            if distance > MAX_RANGE_MILES:
                break

            # Fuel purchased at the next station replaces
            # Fuel for the next leg is purchased at the current station.
            additional_cost = 0.0

            if current != 0:
                price = nodes[current]["price_per_gallon_usd"]
                gallons = distance / FUEL_ECONOMY_MPG
                additional_cost = gallons * price

            proposed_cost = best_cost[current] + additional_cost

            if proposed_cost < best_cost[next_node]:
                best_cost[next_node] = proposed_cost
                previous_node[next_node] = current

    if best_cost[destination_index] == float("inf"):
        raise ValueError(
            "No feasible fuel-stop plan can reach the destination "
            "within the 500-mile vehicle range."
        )

    # Reconstruct the selected fuel-stop sequence.
    selected_stops = []
    current = destination_index

    while current != 0:
        current = previous_node[current]

        if current is None:
            raise RuntimeError("Could not reconstruct fuel-stop plan.")

        if current != 0:
            selected_stops.append(nodes[current])

    selected_stops.reverse()

    return {
        "maximum_vehicle_range_miles": MAX_RANGE_MILES,
        "assumed_fuel_economy_mpg": FUEL_ECONOMY_MPG,
        "fuel_data_source": "SIMULATED_DEMO_DATA",
        "total_route_distance_miles": total_distance,
        "fuel_stops_required": len(selected_stops),
        "estimated_refueling_cost_usd": round(
            best_cost[destination_index], 2
        ),
        "fuel_stops": selected_stops,
    }
