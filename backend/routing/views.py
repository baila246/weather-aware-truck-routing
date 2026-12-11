
from datetime import datetime

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .weather_service import (
    fetch_weather_forecast,
    get_weather_at_time,
)

from .risk_engine import calculate_weather_risk
from .route_analysis_service import analyze_routes

@api_view(["GET"])
def health_check(request):
    return Response({
        "status": "success",
        "message": "Spotter Truck Routing API is running!",
        "project": "Weather-Aware Truck Routing",
        "version": "1.0.0"
    })


@api_view(["POST"])
def checkpoint_weather(request):

    try:
        latitude = float(request.data["latitude"])
        longitude = float(request.data["longitude"])
        load_weight = float(request.data["load_weight"])

        arrival_time = request.data["arrival_time"]

        if not -90 <= latitude <= 90:
            raise ValueError("Invalid latitude.")

        if not -180 <= longitude <= 180:
            raise ValueError("Invalid longitude.")

        if load_weight < 0:
            raise ValueError("Load weight cannot be negative.")

        arrival_datetime = datetime.fromisoformat(
            arrival_time.replace("Z", "+00:00")
        )

        if arrival_datetime.tzinfo is None:
            raise ValueError(
                "Arrival time must include a timezone."
            )

        forecast = fetch_weather_forecast(
            latitude,
            longitude
        )

        weather = get_weather_at_time(
            forecast,
            arrival_datetime
        )

        if any(
            weather[field] is None
            for field in ["wind_mph", "rain_in_hr", "snow_in_hr"]
        ):
            return Response(
                {"error": "Incomplete weather forecast."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        risk = calculate_weather_risk(
            wind_mph=weather["wind_mph"],
            rain_in_hr=weather["rain_in_hr"],
            snow_in_hr=weather["snow_in_hr"],
            load_weight=load_weight
        )

        return Response({
            "status": "success",
            "checkpoint": {
                "latitude": latitude,
                "longitude": longitude,
                "load_weight_lb": load_weight,
            },
            "weather": weather,
            "risk": risk,
        })

    except KeyError as error:
        return Response(
            {"error": f"Missing field: {error.args[0]}"},
            status=status.HTTP_400_BAD_REQUEST
        )

    except (ValueError, TypeError) as error:
        return Response(
            {"error": str(error)},
            status=status.HTTP_400_BAD_REQUEST
        )

    except RuntimeError as error:
        return Response(
            {"error": str(error)},
            status=status.HTTP_502_BAD_GATEWAY
        )


@api_view(["POST"])
def analyze_routes_view(request):

    required_fields = [
        "origin",
        "destination",
        "departure_time",
        "load_weight"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in request.data
    ]

    if missing_fields:
        return Response(
            {
                "status": "error",
                "message": f"Missing required fields: {', '.join(missing_fields)}"
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        result = analyze_routes(
            origin=request.data["origin"],
            destination=request.data["destination"],
            departure_time=request.data["departure_time"],
            load_weight=request.data["load_weight"],
            interval_miles=request.data.get("interval_miles", 25)
        )

        return Response(result, status=status.HTTP_200_OK)

    except (ValueError, TypeError, KeyError) as error:
        return Response(
            {"status": "error", "message": str(error)},
            status=status.HTTP_400_BAD_REQUEST
        )

    except RuntimeError as error:
        return Response(
            {"status": "error", "message": str(error)},
            status=status.HTTP_502_BAD_GATEWAY
        )
