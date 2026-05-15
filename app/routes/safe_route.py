import os
import math
import requests

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.incident import Incident

router = APIRouter()


class SafeRouteRequest(BaseModel):
    pickup_lat: float
    pickup_lng: float
    drop_lat: float
    drop_lng: float


def distance_km(lat1, lng1, lat2, lng2):
    r = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlng / 2) ** 2
    )

    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def calculate_route_risk(route_coords, incidents):
    crime_count = 0

    for coord in route_coords[::5]:
        route_lng = coord[0]
        route_lat = coord[1]

        for incident in incidents:
            d = distance_km(
                route_lat,
                route_lng,
                incident.latitude,
                incident.longitude,
            )

            if d <= 0.5:
                crime_count += 1

    risk_score = min(crime_count * 5, 100)
    safety_score = max(100 - risk_score, 0)

    return safety_score, crime_count


@router.post("/safe-route")
def get_safe_route(data: SafeRouteRequest, db: Session = Depends(get_db)):
    api_key = os.getenv("ORS_API_KEY")

    if not api_key:
        raise HTTPException(status_code=500, detail="ORS API key missing")

    url = "https://api.openrouteservice.org/v2/directions/driving-car/geojson"

    body = {
        "coordinates": [
            [data.pickup_lng, data.pickup_lat],
            [data.drop_lng, data.drop_lat],
        ],
        "alternative_routes": {
            "target_count": 3,
            "share_factor": 0.6,
            "weight_factor": 1.4,
        },
        "instructions": True,
    }

    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json",
    }

    response = requests.post(url, json=body, headers=headers)

    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail=response.text,
        )

    route_data = response.json()
    incidents = db.query(Incident).all()

    routes = []

    for feature in route_data["features"]:
        coords = feature["geometry"]["coordinates"]
        summary = feature["properties"]["summary"]
        segments = feature["properties"]["segments"]

        safety_score, nearby_crimes = calculate_route_risk(coords, incidents)

        directions = []

        for segment in segments:
            for step in segment["steps"]:
                directions.append({
                    "instruction": step["instruction"],
                    "distance": round(step["distance"] / 1000, 2),
                    "duration": round(step["duration"] / 60, 2),
                })

        routes.append({
            "distance_km": round(summary["distance"] / 1000, 2),
            "duration_min": round(summary["duration"] / 60, 2),
            "safety_score": safety_score,
            "nearby_crimes": nearby_crimes,
            "coordinates": [[lat, lng] for lng, lat in coords],
            "directions": directions,
        })

    routes = sorted(routes, key=lambda r: r["safety_score"], reverse=True)

    return {
        "safest_route": routes[0],
        "all_routes": routes,
    }