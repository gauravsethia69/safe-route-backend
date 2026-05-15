import math
import datetime


# ------------------------------
# DISTANCE FUNCTION
# ------------------------------
def haversine(lat1, lon1, lat2, lon2):
    R = 6371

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
 
CRIME_WEIGHTS = {
    "THEFT": 2.5,
    "GAMBLING": 1,
    "RASH DRIVING": 3.5,
    "ASSAULT": 6,
    "KIDNAPPING": 8,
    "MURDER": 10
}

# ------------------------------
# NIGHT FACTOR
# ------------------------------
def get_time_weight(time_str):
    try:
        hour = int(time_str.split(":")[0])

        if 22 <= hour or hour <= 5:
            return 1.8

        elif 19 <= hour < 22:
            return 1.3

        return 1.0

    except:
        return 1.0

# ------------------------------
# MAIN RISK ENGINE
# ------------------------------
def calculate_risk(lat, lon, incidents):

    nearby_incidents = []

    current_hour = datetime.datetime.now().hour

    is_night = (
        current_hour >= 21
        or current_hour <= 5
    )

    # -----------------------------------
    # FIND NEARBY INCIDENTS
    # -----------------------------------
    for incident in incidents:

        incident_lat = incident.get("latitude")
        incident_lon = incident.get("longitude")

        if incident_lat is None or incident_lon is None:
            continue

        distance = haversine(
            lat,
            lon,
            incident_lat,
            incident_lon
        )

        # MUCH smaller radius
        if distance > 0.6:
            continue

        nearby_incidents.append(
            (incident, distance)
        )

    # Safe area
    if len(nearby_incidents) == 0:
        return 5

    weighted_scores = []

    severe_count = 0

    # -----------------------------------
    # SCORE INCIDENTS
    # -----------------------------------
    for incident, distance in nearby_incidents:

        crime_type = incident.get(
            "type",
            "UNKNOWN"
        ).upper()

        base_weight = CRIME_WEIGHTS.get(
            crime_type,
            1
        )

        # VERY strong close weighting
        distance_factor = (
            1 - (distance / 0.6)
        )

        contribution = (
            base_weight
            * (1 + distance_factor)
        )

        weighted_scores.append(
            contribution
        )

        if crime_type in [
            "ASSAULT",
            "MURDER"
        ]:
            severe_count += 1

    # -----------------------------------
    # TRUE LOCAL AVERAGE
    # -----------------------------------
    average_risk = (
        sum(weighted_scores)
        / len(weighted_scores)
    )

    # -----------------------------------
    # BASE SCALE
    # -----------------------------------
    risk_score = average_risk * 7

    # -----------------------------------
    # LOCAL DENSITY BOOST
    # -----------------------------------
    density_bonus = min(
        len(nearby_incidents) * 0.8,
        18
    )

    risk_score += density_bonus

    # -----------------------------------
    # SEVERE CRIME BOOST
    # -----------------------------------
    risk_score += severe_count * 3

    # -----------------------------------
    # NIGHTTIME BOOST
    # -----------------------------------
    if is_night:
        risk_score *= 1.12

    # -----------------------------------
    # FINAL CLAMP
    # -----------------------------------
    return round(
        max(min(risk_score, 100), 1),
        2
    )
   
     

# ------------------------------
# RISK LEVELS
# ------------------------------
def get_risk_level(score):

    if score <= 20:
        return (
            "Safe 🟢",
            "Area is generally safe with low recent crime activity."
        )

    elif score <= 40:
        return (
            "Low Risk 🟡",
            "Some incidents reported nearby. Stay aware."
        )

    elif score <= 60:
        return (
            "Moderate 🟠",
            "Moderate crime activity detected nearby."
        )

    elif score <= 80:
        return (
            "High Risk 🔴",
            "Frequent or serious crimes reported nearby."
        )

    return (
        "Dangerous 🚨",
        "High danger zone. Avoid travelling alone."
    )