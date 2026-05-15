from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from app.auth import get_current_user
from app.db.database import get_db
from app.models.incident import Incident

from app.services.safety_engine import (
    calculate_risk,
    get_risk_level,
    haversine,
    CRIME_WEIGHTS,
)

router = APIRouter()


@router.post("/report-incident")
def report_incident(
    lat: float,
    lon: float,
    type: str,
    time: str = "12:00",
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    crime_type = type.upper()

    risk_score = CRIME_WEIGHTS.get(crime_type, 1)

    incident = Incident(
        latitude=lat,
        longitude=lon,
        crime_type=crime_type,
        city="Indore",
        time=time,
        risk_score=risk_score,
        reported_at=datetime.utcnow(),
        user_id=user["uid"],
        user_email=user.get("email") or user.get("phone_number"),
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return {
        "message": "Incident stored successfully in SQLite",
        "crime_type": crime_type,
        "risk_score": risk_score,
        "reported_by": user["uid"],
        "phone_number": user.get("phone_number"),
        "id": incident.id,
    }


@router.get("/incidents-nearby")
def get_nearby_incidents(
    lat: float,
    lon: float,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Incident)
        .filter(Incident.latitude >= lat - 0.005)
        .filter(Incident.latitude <= lat + 0.005)
        .filter(Incident.longitude >= lon - 0.005)
        .filter(Incident.longitude <= lon + 0.005)
        .limit(120)
        .all()
    )

    nearby = []

    for incident in rows:
        distance = haversine(
            lat,
            lon,
            incident.latitude,
            incident.longitude,
        )

        if distance <= 1.5:
            nearby.append(
                {
                    "id": incident.id,
                    "latitude": incident.latitude,
                    "longitude": incident.longitude,
                    "type": incident.crime_type,
                    "risk_score": incident.risk_score,
                    "distance_km": round(distance, 2),
                }
            )

    return {
        "count": len(nearby),
        "incidents": nearby,
    }


@router.get("/risk-score")
def get_risk_score(
    lat: float,
    lon: float,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Incident)
        .filter(Incident.latitude >= lat - 0.005)
        .filter(Incident.latitude <= lat + 0.005)
        .filter(Incident.longitude >= lon - 0.005)
        .filter(Incident.longitude <= lon + 0.005)
        .limit(120)
        .all()
    )

    incidents = []

    for data in rows:
        incidents.append(
            {
                "latitude": data.latitude,
                "longitude": data.longitude,
                "type": data.crime_type,
                "risk_score": data.risk_score,
                "time": data.time or "12:00",
            }
        )

    if len(incidents) == 0:
        return {
            "location": {
                "lat": lat,
                "lon": lon,
            },
            "nearby_cases": 0,
            "risk_score": 15,
            "risk_level": "Unknown",
            "advice": "Insufficient nearby data.",
        }

    risk = calculate_risk(lat, lon, incidents)

    level, advice = get_risk_level(risk)

    return {
        "location": {
            "lat": lat,
            "lon": lon,
        },
        "nearby_cases": len(incidents),
        "risk_score": risk,
        "risk_level": level,
        "advice": advice,
    }

@router.get("/heatmap")
def get_heatmap_points(db: Session = Depends(get_db)):
    incidents = db.query(Incident).all()

    points = []

    for incident in incidents:
        if incident.latitude is not None and incident.longitude is not None:
            points.append({
                "lat": incident.latitude,
                "lng": incident.longitude,
                "intensity": 0.8,
            })

    return {
        "total": len(points),
        "points": points
    }