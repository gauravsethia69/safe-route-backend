from sqlalchemy import Column, Integer, Float, String, DateTime
from datetime import datetime
from app.db.database import Base

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)

    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    crime_type = Column(String, nullable=False)
    city = Column(String, default="Indore")
    time = Column(String, default="12:00")
    risk_score = Column(Float, default=1)

    reported_at = Column(DateTime, default=datetime.utcnow)

    user_id = Column(String, nullable=True)
    user_email = Column(String, nullable=True)

    timestamp = Column(String, nullable=True)

    act379 = Column(Integer, default=0)
    act13 = Column(Integer, default=0)
    act279 = Column(Integer, default=0)
    act323 = Column(Integer, default=0)
    act363 = Column(Integer, default=0)
    act302 = Column(Integer, default=0)