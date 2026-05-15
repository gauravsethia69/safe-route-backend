import math
import datetime


# ------------------------------
# DISTANCE FUNCTION
# ------------------------------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # km

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


# ------------------------------
# MODERATE CRIME WEIGHTS
# ------------------------------
# Keep these controlled so one user report does not spike risk too much.
CRIME_WEIGHTS = {
    "THEFT": 8,
    "GAMBLING": 5,
    "RASH DRIVING": 7,
    "ACCIDENT": 6,
    "ASSAULT": 15,
    "KIDNAPPING": 18,
    "MURDER": 25,
}


# ------------------------------
# TIME FACTOR
# ------------------------------
def get_time_weight(time_str):
    try:
        hour = int(time_str.split(":")[0])

        if hour >= 22 or hour <= 5:
            return 1.15

        if 19 <= hour < 22:
            return 1.08

        return 1.0

    except Exception:
        return 1.0


# ------------------------------
# DISTANCE DECAY
# ------------------------------
def get_distance_factor(distance_km, radius_km=1.5):
    """
    Nearby crimes affect risk more.
    Far crimes affect risk less.
    """
    if distance_km <= 0:
        return 1.0

    factor = 1 - (distance_km / radius_km)

    # minimum contribution is 20%, maximum is 100%
    return max(0.2, min(factor, 1.0))


# ------------------------------
# MAIN RISK ENGINE
# ------------------------------
def calculate_risk(lat, lon, incidents):
    radius_km = 1.5
    raw_score = 0
    nearby_count = 0
    severe_count = 0

    current_hour = datetime.datetime.now().hour
    is_night = current_hour >= 21 or current_hour <= 5

    for incident in incidents:
        incident_lat = incident.get("latitude")
        incident_lon = incident.get("longitude")

        if incident_lat is None or incident_lon is None:
            continue

        distance = haversine(
            lat,
            lon,
            incident_lat,
            incident_lon,
        )

        if distance > radius_km:
            continue

        nearby_count += 1

        crime_type = incident.get("type", "UNKNOWN").upper()

        base_weight = CRIME_WEIGHTS.get(crime_type, 5)

        distance_factor = get_distance_factor(distance, radius_km)

        time_factor = get_time_weight(incident.get("time", "12:00"))

        contribution = base_weight * distance_factor * time_factor

        raw_score += contribution

        if crime_type in ["ASSAULT", "KIDNAPPING", "MURDER"]:
            severe_count += 1

    if nearby_count == 0:
        return 15

    # Smooth scaling prevents sudden spikes
    risk_score = math.sqrt(raw_score) * 10

    # Small density bonus, capped
    density_bonus = min(nearby_count * 1.2, 15)
    risk_score += density_bonus

    # Severe crimes affect risk, but not explosively
    severe_bonus = min(severe_count * 4, 16)
    risk_score += severe_bonus

    # Night factor should be mild
    if is_night:
        risk_score *= 1.08

    # Final clamp
    risk_score = max(1, min(risk_score, 100))

    return round(risk_score, 2)


# ------------------------------
# RISK LEVELS
# ------------------------------
def get_risk_level(score):
    if score <= 30:
        return (
            "Safe 🟢",
            "Area looks generally safe based on nearby incident data.",
        )

    elif score <= 60:
        return (
            "Moderate 🟡",
            "Some incidents are present nearby. Stay alert and avoid isolated areas.",
        )

    else:
        return (
            "High Risk 🔴",
            "Multiple or serious incidents are nearby. Prefer a safer route if possible.",
        )