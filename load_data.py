import csv
import firebase_admin

from firebase_admin import credentials
from firebase_admin import firestore


# Firebase connect
cred = credentials.Certificate("serviceAccountKey.json")

if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)

db = firestore.client()


uploaded = 0


with open("crime_dataset_india.csv", "r") as file:

    reader = csv.DictReader(file)

    for index, row in enumerate(reader):

        lat = float(row["latitude"])
        lon = float(row["longitude"])

        timestamp = row["timestamp"]

        # determine crime type
        if int(row["act379"]) == 1:
            crime_type = "Theft"

        elif int(row["act302"]) == 1:
            crime_type = "Murder"

        elif int(row["act323"]) == 1:
            crime_type = "Assault"

        elif int(row["act279"]) == 1:
            crime_type = "Rash Driving"

        elif int(row["act363"]) == 1:
            crime_type = "Kidnapping"

        elif int(row["act13"]) == 1:
            crime_type = "Gambling"

        else:
            crime_type = "Other"

        # risk score
        risk_score = (
            int(row["act379"]) +
            int(row["act13"]) +
            int(row["act279"]) +
            int(row["act323"]) +
            int(row["act363"]) +
            int(row["act302"])
        )

        # grid id
        grid_id = f"{round(lat, 2)}_{round(lon, 2)}"

        data = {

            "latitude": lat,
            "longitude": lon,

            "timestamp": timestamp,

            "crime_type": crime_type,

            "risk_score": risk_score,

            "grid_id": grid_id,

            "city": "Indore",

            "acts": {
                "act379": int(row["act379"]),
                "act13": int(row["act13"]),
                "act279": int(row["act279"]),
                "act323": int(row["act323"]),
                "act363": int(row["act363"]),
                "act302": int(row["act302"])
            }
        }

        doc_id = f"incident_{index}"

        db.collection("incidents").document(doc_id).set(data)

        uploaded += 1

        print("Uploaded:", doc_id)

print("Total uploaded:", uploaded)
print("Data uploaded successfully")