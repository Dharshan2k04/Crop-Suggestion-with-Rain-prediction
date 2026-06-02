import os
import requests
import time
from datetime import datetime

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
THINGSPEAK_UPDATE_URL = "https://api.thingspeak.com/update"

# 🔑 ThingSpeak Write API Key (read from environment / .env)
THINGSPEAK_WRITE_API_KEY = os.getenv("THINGSPEAK_WRITE_API_KEY")


def fetch_weather(lat, lon, timezone="IST"):
    """Fetch current weather details (temperature, humidity, rainfall)"""
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relativehumidity_2m,precipitation",
        "timezone": timezone,
        "forecast_days": 1
    }

    r = requests.get(OPEN_METEO_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()

    temp = data["hourly"]["temperature_2m"][0]
    humidity = data["hourly"]["relativehumidity_2m"][0]
    rainfall = data["hourly"]["precipitation"][0]

    return {"temperature": temp, "humidity": humidity, "rainfall": rainfall}


def get_rain_forecast(lat, lon, timezone="IST"):
    """Fetch 12 rain probabilities, upload each to ThingSpeak with delay, and return results for Streamlit"""
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation_probability",
        "timezone": timezone,
        "forecast_days": 1
    }

    r = requests.get(OPEN_METEO_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()

    times = data["hourly"]["time"]
    probs = data["hourly"]["precipitation_probability"]

    events = []
    for i in range(0, 24, 2):  # take 12 readings
        events.append({"time": times[i], "prob": probs[i]})

    # String for displaying in Streamlit
    prob_string = ",".join([str(e["prob"]) for e in events])

    # Upload each probability one by one (15s delay)
    for idx, e in enumerate(events):
        prob = e["prob"]
        payload = {
            "api_key": THINGSPEAK_WRITE_API_KEY,
            "field3": prob
        }
        try:
            response = requests.post(THINGSPEAK_UPDATE_URL, data=payload, timeout=10)
            if response.status_code == 200 and response.text != "0":
                print(f"✅ Uploaded {idx+1}/12 → {prob}% (Entry ID={response.text})")
            else:
                print(f"⚠️ Failed {idx+1}/12 → {prob}% | Response={response.text}")
        except Exception as e:
            print(f"❌ Error uploading {idx+1}/12 → {prob}% | {e}")

        if idx < len(events) - 1:  # avoid extra delay after last upload
            time.sleep(15)

    return events, prob_string
