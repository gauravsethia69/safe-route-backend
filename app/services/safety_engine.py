import math
import datetime


def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km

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


# Light weights so one reported incident does not heavily spike risk
CRIME_WEIGHTS = {
    "THEFT": 2,
    "GAMBLING": 1,
    "RASH DRIVING": 2,
    "ACCIDENT": 2,
    "ASSAULT": 4,
    "KIDNAPPING": 5,
    "MURDER": 7,
}


def get_time_weight(time_str):
    try:
        hour = int(str(time_str).split(":")[0])

        if hour >= 22 or hour <= 5:
            return 1.05

        if 19 <= hour < 22:
            return 1.03

        return 1.0

    except Exception:
        return 1.0


def get_distance_factor(distance_km, radius_km=1.5):
    """
    Nearby incidents affect risk more than far incidents.
    Minimum factor is kept low so far incidents have very small effect.
    """
    if distance_km <= 0:
        return 1.0

    factor = 1 - (distance_km / radius_km)

    return max(0.08, min(factor, 1.0))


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

        distance = haversine(lat, lon, incident_lat, incident_lon)

        if distance > radius_km:
            continue

        nearby_count += 1

        crime_type = str(incident.get("type", "UNKNOWN")).upper()

        base_weight = CRIME_WEIGHTS.get(crime_type, 1)

        distance_factor = get_distance_factor(distance, radius_km)

        time_factor = get_time_weight(incident.get("time", "12:00"))

        contribution = base_weight * distance_factor * time_factor

        raw_score += contribution

        if crime_type in ["ASSAULT", "KIDNAPPING", "MURDER"]:
            severe_count += 1

    # Base risk when no nearby incidents exist
    if nearby_count == 0:
        return 12

    # Very smooth scaling to avoid sudden risk jumps
    risk_score = math.sqrt(raw_score) * 5

    # Small density bonus
    density_bonus = min(nearby_count * 0.5, 6)
    risk_score += density_bonus

    # Small serious-crime bonus
    severe_bonus = min(severe_count * 1.5, 5)
    risk_score += severe_bonus

    # Mild night increase only
    if is_night:
        risk_score *= 1.03

    # Keep score realistic
    risk_score = max(1, min(risk_score, 100))

    return round(risk_score, 2)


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
            "Several or serious incidents are nearby. Prefer a safer route if possible.",
        )