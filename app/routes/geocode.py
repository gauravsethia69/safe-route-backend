from fastapi import APIRouter, HTTPException
from dotenv import load_dotenv
from pathlib import Path
import requests
import os

# Load .env explicitly
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

router = APIRouter()


@router.get("/geocode")
def geocode_location(location: str):

    try:
        ors_api_key = os.getenv("ORS_API_KEY")

        print("ORS_API_KEY:", ors_api_key)

        if not ors_api_key:
            raise HTTPException(
                status_code=500,
                detail="ORS_API_KEY missing"
            )

        search_text = location.strip()

        if "indore" not in search_text.lower():
            search_text = f"{search_text}, Indore, Madhya Pradesh, India"

        url = "https://api.openrouteservice.org/geocode/search"

        headers = {
            "Authorization": ors_api_key
        }

        params = {
            "text": search_text,
            "size": 1,
            "boundary.country": "IN"
        }

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=10
        )

        print("STATUS:", response.status_code)
        print("TEXT:", response.text)

        data = response.json()

        if response.status_code != 200:
            raise HTTPException(
                status_code=response.status_code,
                detail=data
            )

        features = data.get("features", [])

        if not features:
            raise HTTPException(
                status_code=404,
                detail="Location not found"
            )

        coords = features[0]["geometry"]["coordinates"]

        return {
            "location": search_text,
            "longitude": coords[0],
            "latitude": coords[1]
        }

    except HTTPException:
        raise

    except Exception as e:
        print("GEOCODE ERROR:", str(e))

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )