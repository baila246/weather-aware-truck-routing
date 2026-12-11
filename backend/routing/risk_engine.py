
def calculate_wind_risk(wind_mph, load_weight):
    """Calculate wind risk using Spotter's exact load rules."""

    if wind_mph >= 55:
        return "no_travel"

    if 45 <= wind_mph < 55:
        if load_weight > 30000:
            return "no_travel"
        return "severe"

    if 35 <= wind_mph < 45:
        if load_weight > 40000:
            return "severe"
        return "high"

    if 25 <= wind_mph < 35:
        return "moderate"

    return "low"


def calculate_intensity_risk(value, thresholds):
    """Classify rain or snow intensity."""

    if value < thresholds[0]:
        return "low"
    elif value < thresholds[1]:
        return "moderate"
    elif value < thresholds[2]:
        return "high"
    elif value <= thresholds[3]:
        return "severe"
    else:
        return "no_travel"


def calculate_weather_risk(
    wind_mph,
    rain_in_hr,
    snow_in_hr,
    load_weight
):
    wind_risk = calculate_wind_risk(
        wind_mph, load_weight
    )

    rain_risk = calculate_intensity_risk(
        rain_in_hr,
        [0.10, 0.25, 0.50, 1.00]
    )

    snow_risk = calculate_intensity_risk(
        snow_in_hr,
        [0.5, 1.0, 2.0, 3.0]
    )

    risk_order = {
        "low": 0,
        "moderate": 1,
        "high": 2,
        "severe": 3,
        "no_travel": 4
    }

    overall_risk = max(
        [wind_risk, rain_risk, snow_risk],
        key=lambda risk: risk_order[risk]
    )

    return {
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "overall_risk": overall_risk
    }
