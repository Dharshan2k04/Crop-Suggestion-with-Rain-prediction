# app/crop_recommendation.py
import joblib
import numpy as np
from tensorflow.keras.models import load_model
from .weather_api import fetch_weather
from .location import get_location

MODEL_PATH = "./model/crop_lstm_model.h5"
SCALER_PATH = "./model/scaler.save"
LABEL_PATH = "./model/label_encoder.save"

# Cache artifacts so the heavy model is loaded from disk only once
_model = None
_scaler = None
_le = None


def _load_artifacts():
    global _model, _scaler, _le
    if _model is None:
        _model = load_model(MODEL_PATH)
        _scaler = joblib.load(SCALER_PATH)
        _le = joblib.load(LABEL_PATH)
    return _model, _scaler, _le


def recommend_crop_auto(N, P, K, pH):
    """Recommend crop using soil values + live weather"""
    model, scaler, le = _load_artifacts()

    # Auto-detect location
    lat, lon, city, region, country = get_location()

    # Fetch live weather
    weather = fetch_weather(lat, lon, timezone="Asia/Kolkata")
    temp = weather["temperature"]
    humidity = weather["humidity"]
    rainfall = weather["rainfall"]

    # Prepare input
    x = np.array([[N, P, K, temp, humidity, pH, rainfall]])
    x_scaled = scaler.transform(x)
    x_seq = x_scaled.reshape((1, 1, x_scaled.shape[1]))

    # Predict crop
    preds = model.predict(x_seq)[0]
    crop = le.inverse_transform([preds.argmax()])[0]

    return crop, weather, {"city": city, "region": region, "country": country}
