# 🌱 Smart Farming Assistant — Crop Recommendation System

An IoT-enabled smart irrigation and farming assistant built with **Streamlit**. It combines live soil-sensor data, real-time weather, and a deep-learning model to recommend the most suitable crop, forecast rainfall, and answer farming questions through an AI chatbot.

**Live demo:** [Streamlit App](https://crop-suggestion-with-rain-prediction-hshcgywtnh5rzwka5tahyd.streamlit.app/)

---

## ✨ Features

| Module | Description |
| --- | --- |
| 🌾 **Crop Recommendation** | Reads live **N-P-K** values from a ThingSpeak IoT channel, fetches current weather, and predicts the best crop using an LSTM neural network. |
| 🌧 **Rain Forecast** | Pulls 12 half-hourly rain-probability readings from the Open-Meteo API and publishes them to ThingSpeak (for the field controller/ESP device) while displaying them in the UI. |
| 🤖 **AI Chatbot** | A farming assistant powered by **Google Gemini** that answers crop, soil, and irrigation questions. |

---

## 🏗 Architecture & Data Flow

```
        Soil Sensor (NPK)                       Open-Meteo API
        ESP32 / Arduino                        (weather + rain %)
               │                                        │
               ▼                                        ▼
     ┌──────────────────┐                     ┌───────────────────┐
     │    ThingSpeak     │ ◀── rain upload ──  │  weather_api.py   │
     │  (IoT cloud feed) │                     └───────────────────┘
     └──────────────────┘                                │
               │ field1=N, field2=P, field3=K            │ temp, humidity, rainfall
               ▼                                          ▼
     ┌─────────────────────────────────────────────────────────────┐
     │                    streamlit_app.py (UI)                     │
     │   ┌──────────────────────┐   ┌──────────────┐   ┌─────────┐  │
     │   │ crop_recommendation  │   │ weather_api  │   │ chatbot │  │
     │   │   (LSTM inference)   │   │  (forecast)  │   │ (Gemini)│  │
     │   └──────────┬───────────┘   └──────────────┘   └─────────┘  │
     └──────────────┼──────────────────────────────────────────────┘
                    ▼
         crop_lstm_model.h5  +  scaler.save  +  label_encoder.save
```

---

## 📂 Project Structure

```
Crop_Recommendation/
├── streamlit_app.py          # Main Streamlit UI: 3 pages (Crop / Rain / Chatbot)
├── app/
│   ├── __init__.py           # Loads .env via python-dotenv on import
│   ├── crop_recommendation.py# LSTM inference: recommend_crop_auto(N, P, K, pH)
│   ├── weather_api.py        # Open-Meteo weather + rain forecast → ThingSpeak
│   ├── location.py           # Returns fixed location (Tumakuru, Karnataka)
│   └── chatbot.py            # Google Gemini chatbot (lazy-loaded model)
├── model/
│   ├── crop_lstm_model.h5     # Trained Keras LSTM model
│   ├── scaler.save           # Fitted StandardScaler (joblib)
│   ├── label_encoder.save    # Fitted LabelEncoder (joblib)
│   └── train_lstm.py         # Training script (run to regenerate artifacts)
├── data/
│   └── Crop_recommendation.csv  # Training dataset (2200 rows, 22 crops)
├── requirements.txt
├── .env.example              # Template for required secrets
├── .gitignore
└── README.md
```

---

## 🧠 Machine Learning Model

A sequential **LSTM** classifier trained on the classic crop-recommendation dataset.

- **Inputs (7 features, in order):** `N`, `P`, `K`, `temperature`, `humidity`, `ph`, `rainfall`
- **Output:** one of **22 crop classes** (rice, maize, chickpea, banana, mango, cotton, coffee, etc.)
- **Pre-processing:** `StandardScaler` on features, `LabelEncoder` on labels.
- **Sequence shape:** each sample is reshaped to `(1 timestep, 7 features)`.

**Architecture** (`model/train_lstm.py`):

```python
Sequential([
    LSTM(128, input_shape=(1, 7)),
    Dropout(0.5),
    Dense(64, activation="relu", kernel_regularizer=l2(0.001)),
    Dense(22, activation="softmax"),
])
# optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"]
# EarlyStopping(monitor="val_loss", patience=5), up to 50 epochs
```

At inference time the model, scaler, and label encoder are loaded **once** and cached in memory (see `app/crop_recommendation.py`).

---

## ⚙️ How It Works

### 1. Crop Recommendation
1. User clicks **🔍 Recommend Crop**.
2. App fetches the latest 10 feed entries from the ThingSpeak channel and picks the most recent entry with valid `field1` (N), `field2` (P), `field3` (K).
3. pH is fixed at **7.0** (neutral) since the current sensor setup has no pH probe.
4. `recommend_crop_auto()` fetches live weather (temperature, humidity, rainfall) for the configured location, scales the 7 features, and runs the LSTM to predict the crop.
5. Results — recommended crop, soil metrics, weather, and location — are displayed.

### 2. Rain Forecast
1. User clicks **🌦 Check Rain Forecast**.
2. `get_rain_forecast()` requests `precipitation_probability` from Open-Meteo (24 hourly values, every 2nd taken → 12 readings).
3. Each probability is uploaded to ThingSpeak `field3` with a **15-second delay** between writes (free-tier rate limit), so an irrigation controller can consume them.
4. The 12 values are shown in the UI as a comma-separated string and a per-time breakdown.

> ⚠️ Because of the mandatory 15 s gap between ThingSpeak writes, this page takes ~**2.5–3 minutes** to finish uploading. This is expected behavior, not a hang.

### 3. AI Chatbot
- On the first message, `chatbot.py` lazily selects the newest available Gemini model (`gemini-2.5-flash` → `gemini-2.5-pro` → latest fallbacks) and caches it.
- Messages are kept in `st.session_state` and rendered as chat bubbles.

---

## 🔐 Configuration (Environment Variables)

All secrets are read from environment variables (loaded from a local `.env` via `python-dotenv`). **Never commit `.env`** — it is gitignored. Copy `.env.example` to `.env` and fill in:

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Google Generative AI key for the chatbot ([get one](https://aistudio.google.com/apikey)). |
| `THINGSPEAK_CHANNEL_ID` | ThingSpeak channel ID holding the NPK sensor feed. |
| `THINGSPEAK_READ_API_KEY` | Read API key for the NPK channel. |
| `THINGSPEAK_WRITE_API_KEY` | Write API key used to upload rain-probability values. |

**On Streamlit Community Cloud**, the local `.env` is not deployed — instead paste these into the app's **Settings → Secrets** in TOML format. Streamlit exposes them both via `st.secrets` and as environment variables, so the existing `os.environ` reads work unchanged:

```toml
GEMINI_API_KEY = "your_key"
THINGSPEAK_CHANNEL_ID = "your_id"
THINGSPEAK_READ_API_KEY = "your_key"
THINGSPEAK_WRITE_API_KEY = "your_key"
```

---

## 🚀 Local Setup

```bash
# 1. Clone
git clone https://github.com/Dharshan2k04/Crop-Suggestion-with-Rain-prediction.git
cd Crop-Suggestion-with-Rain-prediction

# 2. (Recommended) create a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure secrets
cp .env.example .env        # then edit .env with your real keys

# 5. Run
streamlit run streamlit_app.py
```

The app opens at `http://localhost:8501`.

---

## ☁️ Deploy on Streamlit Community Cloud

1. Push the repo to GitHub (model artifacts can be tracked with Git LFS).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub, and click **New app**.
3. Select the repo, branch `main`, and main file `streamlit_app.py`.
4. In **Advanced settings**, set **Python version to 3.11** (TensorFlow has no wheels for Python 3.13, which is the current default). *Changing the Python version after deployment requires deleting and redeploying the app.*
5. Paste your secrets (TOML, as above) into the **Secrets** field.
6. Click **Deploy**.

> Community Cloud's free tier has limited RAM (~1 GB). TensorFlow plus the LSTM is on the heavier side, so a crash/reboot on startup usually points to a memory ceiling — check the logs via **Manage app**.

---

## 🔁 Retraining the Model

```bash
cd model
python train_lstm.py
```

This reads `../data/Crop_recommendation.csv`, trains the LSTM, prints a classification report and confusion matrix, and saves `crop_lstm_model.h5`, `scaler.save`, and `label_encoder.save` into the `model/` directory.

> If you retrain, keep the model, scaler, and label encoder together — they form a matched set. A scaler/encoder from a different run will produce wrong predictions with another run's model.

---

## 📡 IoT / Hardware Notes

- A microcontroller (e.g. **ESP32**) with an NPK soil sensor publishes readings to the ThingSpeak channel:
  `field1 → Nitrogen`, `field2 → Phosphorus`, `field3 → Potassium`.
- The Rain Forecast module writes back rain-probability values to ThingSpeak `field3`, which the field-side controller can poll to schedule irrigation.

---

## 🛠 Tech Stack

- **Frontend / App:** Streamlit
- **Deployment:** Streamlit Community Cloud
- **ML:** TensorFlow / Keras (LSTM), scikit-learn (scaling, encoding), NumPy, pandas
- **Weather:** Open-Meteo API
- **IoT cloud:** ThingSpeak
- **LLM:** Google Gemini (`google-generativeai`)
- **Config:** python-dotenv

> **Deployment note:** `requirements.txt` pins `tensorflow==2.19.0`, and the app runs on **Python 3.11** (selected in Streamlit Cloud's Advanced settings) because TensorFlow has no wheels for Python 3.13. The trained model is saved in **Keras 3** format, so it requires TensorFlow 2.16 or newer to load — older versions (e.g. 2.15) fail with an `Unrecognized keyword arguments: ['batch_shape']` error.

---

## 🧩 Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| Chatbot replies `⚠️ GEMINI_API_KEY is not set` | `GEMINI_API_KEY` missing — add it to `.env` (local) or Streamlit Cloud **Secrets** (deployed). |
| Chatbot error about an expired/invalid key | Renew the key at [Google AI Studio](https://aistudio.google.com/apikey). |
| `THINGSPEAK_CHANNEL_ID / READ_API_KEY are not set` | Add the ThingSpeak variables to `.env` / Streamlit Cloud **Secrets**. |
| "No valid NPK data found" | The sensor hasn't pushed valid `field1/2/3` values recently. |
| Rain Forecast takes minutes | Expected — 15 s gap between the 12 ThingSpeak uploads. |
| `No matching distribution found for tensorflow==...` | Streamlit is building on Python 3.13 — select **Python 3.11** in Advanced settings (delete + redeploy to change it). |
| `Unrecognized keyword arguments: ['batch_shape']` | Keras version mismatch — the model is Keras 3, so use `tensorflow>=2.16` (this repo pins 2.19.0). |

---

## 📜 License

This project is provided for educational and research purposes.