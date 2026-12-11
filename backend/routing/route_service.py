
import requests
from math import radians, sin, cos, asin, sqrt
from django.conf import settings


GEOCODE_URL = "https://api.heigit.org/pelias/v1"
ROUTING_URL = "https://api.heigit.org/openrouteservice/v2"

MAX_ROUTES = 3
ALTERNATIVE_DISTANCE_LIMIT_METERS = 95000
WAYPOINT_OFFSET_METERS = 20000
MAX_DETOUR_FACTOR = 1.5


def _get_headers():
    """Return authorization headers for OpenRouteService."""

    api_key = settings.OPENROUTESERVICE_API_KEY

    if not api_key:
        raise RuntimeError("OpenRouteService API key is missing.")

    return {
        "Authorization": api_key,
        "Content-Type": "application/json",
    }


def _get_state_abbreviation(location):
    """Extract a US state abbreviation from a location string."""

    states = {
        "alabama": "AL",
        "alaska": "AK",
        "arizona": "AZ",
        "arkansas": "AR",
        "california": "CA",
        "colorado": "CO",
        "connecticut": "CT",
        "delaware": "DE",
        "florida": "FL",
        "georgia": "GA",
        "hawaii": "HI",
        "idaho": "ID",
        "illinois": "IL",
        "indiana": "IN",
        "iowa": "IA",
        "kansas": "KS",
        "kentucky": "KY",
        "louisiana": "LA",
        "maine": "ME",
        "maryland": "MD",
        "massachusetts": "MA",
        "michigan": "MI",
        "minnesota": "MN",
        "mississippi": "MS",
        "missouri": "MO",
        "montana": "MT",
        "nebraska": "NE",
        "nevada": "NV",
        "new hampshire": "NH",
        "new jersey": "NJ",
        "new mexico": "NM",
        "new york": "NY",
        "north carolina": "NC",
        "north dakota": "ND",
        "ohio": "OH",
        "oklahoma": "OK",
        "oregon": "OR",
        "pennsylvania": "PA",
        "rhode island": "RI",
        "south carolina": "SC",
        "south dakota": "SD",
        "tennessee": "TN",
        "texas": "TX",
        "utah": "UT",
        "vermont": "VT",
        "virginia": "VA",
        "washington": "WA",
        "west virginia": "WV",
        "wisconsin": "WI",
        "wyoming": "WY",
        "district of columbia": "DC",
    }

    parts = [
        part.strip().lower()
        for part in location.split(",")
    ]

    for part in parts[1:]:
        if part in states:
            return states[part]

        if part.upper() in states.values():
            return part.upper()

    return None


def geocode_location(location):
    """Convert a US city or address into a truck-road coordinate."""

    if not isinstance(location, str) or not location.strip():
        raise ValueError("Location must be a non-empty string.")

    query = location.strip()

    if (
        "USA" not in query.upper()
        and "UNITED STATES" not in query.upper()
    ):
        query = f"{query}, USA"

    parts = [
        part.strip()
        for part in location.split(",")
    ]

    city = parts[0].lower()
    state_abbreviation = _get_state_abbreviation(location)

    # Search for possible US locations.
    try:
        response = requests.get(
            f"{GEOCODE_URL}/search",
            headers=_get_headers(),
            params={
                "text": query,
                "boundary.country": "US",
                "layers": "locality,localadmin,street,address,venue",
                "size": 10,
            },
            timeout=20,
        )

        if not response.ok:
            raise RuntimeError(
                f"Geocoding API error ({response.status_code}): "
                f"{response.text}"
            )

        features = response.json().get("features", [])

        for feature in features:
            properties = feature.get("properties", {})

            print(
                "GEOCODE CANDIDATE:",
                properties.get("label"),
                "| Layer:", properties.get("layer"),
                "| Locality:", properties.get("locality"),
                "| Localadmin:", properties.get("localadmin"),
                "| Region:", properties.get("region"),
            )

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Geocoding request failed: {exc}"
        ) from exc

    if not features:
        raise ValueError(
            f"Could not find a US location for: {query}"
        )

    # Keep candidates belonging to the requested city and state.
    candidates = []

    for feature in features:
        properties = feature.get("properties", {})
        label = properties.get("label", "")

        coordinates = (
            feature.get("geometry", {}).get("coordinates", [])
        )

        if not label or len(coordinates) != 2:
            continue

        label_parts = [
            part.strip()
            for part in label.split(",")
        ]

        label_city = label_parts[0].lower()

        locality = (
            properties.get("locality") or ""
        ).strip().lower()

        localadmin = (
            properties.get("localadmin") or ""
        ).strip().lower()

        city_matches = any(
            value == city or value.startswith(city + " ")
            for value in (locality, localadmin, label_city)
            if value
        )

        if not city_matches:
            continue

        if state_abbreviation:
            label_tokens = [
                part.strip().upper()
                for part in label_parts
            ]

            region = (
                properties.get("region") or ""
            ).strip().lower()

            region_abbreviation = (
                _get_state_abbreviation(f"City, {region}")
                if region
                else None
            )

            if (
                state_abbreviation not in label_tokens
                and state_abbreviation != region_abbreviation
            ):
                continue

        candidates.append({
            "name": label,
            "coordinates": coordinates,
            "city_match": (
                label_city == city
                or label_city.startswith(city + " ")
            ),
            "layer": properties.get("layer", ""),
        })

    if not candidates:
        raise ValueError(
            f"No matching city/state candidates found for: {query}"
        )

    # Prefer city-level results over nearby venues or addresses.
    layer_priority = {
        "locality": 0,
        "localadmin": 1,
        "address": 2,
        "street": 3,
        "venue": 4,
    }

    candidates.sort(
        key=lambda item: (
            not item["city_match"],
            layer_priority.get(item["layer"], 5),
        )
    )

    # Snap candidate coordinates to truck-accessible roads.
    try:
        snap_response = requests.post(
            f"{ROUTING_URL}/snap/driving-hgv/json",
            headers=_get_headers(),
            json={
                "locations": [
                    candidate["coordinates"]
                    for candidate in candidates
                ],
                "radius": 350,
            },
            timeout=30,
        )

        if not snap_response.ok:
            raise RuntimeError(
                f"Road snapping API error "
                f"({snap_response.status_code}): "
                f"{snap_response.text}"
            )

        snapped_locations = (
            snap_response.json().get("locations", [])
        )

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Road snapping request failed: {exc}"
        ) from exc

    # Select the first valid snapped location.
    for candidate, snapped in zip(candidates, snapped_locations):

        if not snapped or not snapped.get("location"):
            continue

        longitude, latitude = snapped["location"]

        print(
            "SELECTED ROUTABLE LOCATION:",
            {
                "city": query,
                "result": candidate["name"],
                "road": snapped.get("name"),
                "snapped_distance": snapped.get("snapped_distance"),
                "coordinates": [longitude, latitude],
            },
        )

        return {
            "name": candidate["name"],
            "longitude": longitude,
            "latitude": latitude,
        }

    raise ValueError(
        f"Could not find a truck-accessible road near: {query}. "
        "Please check the city and state."
    )


def _calculate_straight_line_distance(start, end):
    """Calculate straight-line distance between two coordinates."""

    lon1, lat1 = start
    lon2, lat2 = end

    phi1 = radians(lat1)
    phi2 = radians(lat2)

    dlat = phi2 - phi1
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(phi1) * cos(phi2) * sin(dlon / 2) ** 2
    )

    return 6371000 * 2 * asin(sqrt(a))


def _create_route_signature(coordinates):
    """Create a normalized geometry signature for duplicate detection."""

    if not coordinates:
        return None

    sample_count = min(20, len(coordinates))

    if sample_count == 1:
        indexes = [0]
    else:
        indexes = [
            round(
                index * (len(coordinates) - 1)
                / (sample_count - 1)
            )
            for index in range(sample_count)
        ]

    return tuple(
        (
            round(coordinates[index][0], 3),
            round(coordinates[index][1], 3),
        )
        for index in indexes
    )


def _generate_waypoint_candidates(start, end):
    """Generate candidate coordinates on both sides of a route corridor."""

    lon1, lat1 = start
    lon2, lat2 = end

    midpoint_lat = (lat1 + lat2) / 2

    longitude_scale = max(
        0.2,
        cos(radians(midpoint_lat)),
    )

    dx = (lon2 - lon1) * 111320 * longitude_scale
    dy = (lat2 - lat1) * 111320

    length = sqrt(dx ** 2 + dy ** 2)

    if length == 0:
        return []

    perpendicular_x = -dy / length
    perpendicular_y = dx / length

    candidates = []

    for fraction in (0.35, 0.65):

        base_lon = lon1 + (lon2 - lon1) * fraction
        base_lat = lat1 + (lat2 - lat1) * fraction

        for direction in (-1, 1):

            offset = WAYPOINT_OFFSET_METERS * direction

            candidate_lon = (
                base_lon
                + perpendicular_x * offset
                / (111320 * longitude_scale)
            )

            candidate_lat = (
                base_lat
                + perpendicular_y * offset / 111320
            )

            candidates.append([
                candidate_lon,
                candidate_lat,
            ])

    return candidates


def _snap_waypoint_candidates(candidates):
    """Snap candidate waypoints to truck-accessible roads."""

    if not candidates:
        return []

    try:
        response = requests.post(
            f"{ROUTING_URL}/snap/driving-hgv/json",
            headers=_get_headers(),
            json={
                "locations": candidates,
                "radius": 5000,
            },
            timeout=30,
        )

        if not response.ok:
            raise RuntimeError(
                f"Waypoint snapping failed "
                f"({response.status_code}): "
                f"{response.text}"
            )

        return response.json().get("locations", [])

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Waypoint snapping request failed: {exc}"
        ) from exc


def _request_route(coordinates):
    """Request a real truck-driving route from OpenRouteService."""

    url = f"{ROUTING_URL}/directions/driving-hgv/geojson"

    try:
        response = requests.post(
            url,
            headers=_get_headers(),
            json={
                "coordinates": coordinates,
                "instructions": False,
            },
            timeout=60,
        )

        if not response.ok:
            print(
                "ROUTE REQUEST FAILED:",
                response.status_code,
                response.text,
            )
            return []

        return response.json().get("features", [])

    except requests.RequestException as exc:
        print("ROUTE REQUEST ERROR:", exc)
        return []


def get_route_alternatives(origin, destination):
    """Generate up to three distinct truck routes."""

    start = [
        origin["longitude"],
        origin["latitude"],
    ]

    end = [
        destination["longitude"],
        destination["latitude"],
    ]

    url = f"{ROUTING_URL}/directions/driving-hgv/geojson"

    straight_line_meters = (
        _calculate_straight_line_distance(start, end)
    )

    # Request the direct route.
    payload = {
        "coordinates": [start, end],
        "instructions": False,
    }

    # Native alternatives are requested only for shorter journeys.
    if straight_line_meters <= ALTERNATIVE_DISTANCE_LIMIT_METERS:
        payload["alternative_routes"] = {
            "target_count": MAX_ROUTES,
            "weight_factor": 2.0,
            "share_factor": 0.8,
        }

    try:
        response = requests.post(
            url,
            headers=_get_headers(),
            json=payload,
            timeout=60,
        )

        if not response.ok:
            raise RuntimeError(
                f"Routing API error ({response.status_code}): "
                f"{response.text}"
            )

        data = response.json()

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Routing request failed: {exc}"
        ) from exc

    features = data.get("features", [])

    print(
        "ROUTING RESPONSE FEATURE COUNT:",
        len(features),
    )

    if not features:
        raise RuntimeError(
            "No routes were returned by the routing API."
        )

    routes = []
    seen_routes = set()

    def add_route(feature):
        """Validate and add a route if it is not a duplicate."""

        properties = feature.get("properties", {})
        summary = properties.get("summary", {})
        geometry = feature.get("geometry", {})

        route_coordinates = geometry.get("coordinates", [])

        distance = summary.get("distance")
        duration = summary.get("duration")

        if (
            distance is None
            or duration is None
            or not route_coordinates
        ):
            return

        signature = _create_route_signature(
            route_coordinates
        )

        if signature is None or signature in seen_routes:
            return

        seen_routes.add(signature)

        routes.append({
            "route_id": len(routes) + 1,
            "distance_miles": round(
                distance / 1609.344,
                2,
            ),
            "duration_hours": round(
                duration / 3600,
                2,
            ),
            "geometry": route_coordinates,
        })

    # Add the direct route and any native alternatives.
    for feature in features:
        add_route(feature)

    # For longer journeys, generate additional routes using
    # real truck-accessible waypoints.
    if (
        straight_line_meters > ALTERNATIVE_DISTANCE_LIMIT_METERS
        and len(routes) < MAX_ROUTES
    ):

        waypoint_candidates = _generate_waypoint_candidates(
            start,
            end,
        )

        snapped_locations = _snap_waypoint_candidates(
            waypoint_candidates
        )

        direct_distance = routes[0]["distance_miles"]

        for snapped in snapped_locations:

            if len(routes) >= MAX_ROUTES:
                break

            if not snapped or not snapped.get("location"):
                continue

            waypoint = snapped["location"]

            alternative_features = _request_route([
                start,
                waypoint,
                end,
            ])

            for feature in alternative_features:

                if len(routes) >= MAX_ROUTES:
                    break

                summary = (
                    feature.get("properties", {})
                    .get("summary", {})
                )

                distance = summary.get("distance")

                if distance is None:
                    continue

                distance_miles = distance / 1609.344

                # Reject excessively long detours.
                if (
                    distance_miles
                    > direct_distance * MAX_DETOUR_FACTOR
                ):
                    continue

                add_route(feature)

    if not routes:
        raise RuntimeError(
            "No valid routes were generated."
        )

    print("FINAL ROUTE COUNT:", len(routes))

    for route in routes:
        print(
            "ROUTE:",
            route["route_id"],
            "| Distance:", route["distance_miles"],
            "| Duration:", route["duration_hours"],
        )

    return routes


def generate_routes(origin_text, destination_text):
    """Geocode both locations and generate route alternatives."""

    origin = geocode_location(origin_text)
    destination = geocode_location(destination_text)

    routes = get_route_alternatives(
        origin,
        destination,
    )

    return {
        "origin": origin,
        "destination": destination,
        "routes": routes,
        "route_count": len(routes),
    }
