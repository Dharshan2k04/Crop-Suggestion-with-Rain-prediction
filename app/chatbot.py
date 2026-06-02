import google.generativeai as genai
import os

# ✅ Configure API key (read from environment / .env)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Cache the model so we don't re-list models on every request
_model = None


# ✅ Pick the latest available model automatically (lazy, cached)
def get_model():
    global _model
    if _model is not None:
        return _model

    models = [m.name for m in genai.list_models()]

    # Prefer the newest and stable options
    if "models/gemini-2.5-flash" in models:
        model_name = "models/gemini-2.5-flash"
    elif "models/gemini-2.5-pro" in models:
        model_name = "models/gemini-2.5-pro"
    elif "models/gemini-flash-latest" in models:
        model_name = "models/gemini-flash-latest"
    else:
        model_name = "models/gemini-pro-latest"

    _model = genai.GenerativeModel(model_name)
    return _model


# ✅ Chatbot function
def ask_chatbot(query):
    if not GEMINI_API_KEY:
        return "⚠️ GEMINI_API_KEY is not set. Add it to your environment or .env file."
    try:
        model = get_model()
        response = model.generate_content(query)
        return response.text
    except Exception as e:
        return f"⚠️ Chatbot error: {e}"
