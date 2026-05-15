import csv

from app.db.database import SessionLocal, engine, Base
from app.models.incident import Incident
from app.services.safety_engine import CRIME_WEIGHTS

Base.metadata.create_all(bind=engine)


def get_crime_type(row):
    if int(row["act379"]) == 1:
        return "THEFT"
    elif int(row["act302"]) == 1:
        return "MURDER"
    elif int(row["act323"]) == 1:
        return "ASSAULT"
    elif int(row["act279"]) == 1:
        return "RASH DRIVING"
    elif int(row["act363"]) == 1:
        return "KIDNAPPING"
    elif int(row["act13"]) == 1:
        return "GAMBLING"
    else:
        return "OTHER"


db = SessionLocal()

db.query(Incident).delete()
db.commit()

with open("indore_crime_dataset.csv", "r") as file:
    reader = csv.DictReader(file)

    for row in reader:
        crime_type = get_crime_type(row)

        incident = Incident(
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            timestamp=row["timestamp"],
            crime_type=crime_type,
            city="Indore",
            time="12:00",
            risk_score=CRIME_WEIGHTS.get(crime_type, 1),
            act379=int(row["act379"]),
            act13=int(row["act13"]),
            act279=int(row["act279"]),
            act323=int(row["act323"]),
            act363=int(row["act363"]),
            act302=int(row["act302"])
        )

        db.add(incident)

db.commit()
db.close()

print("Data loaded into SQLite successfully")