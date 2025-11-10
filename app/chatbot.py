import google.generativeai as genai
import os

# ✅ Configure API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyDCSEx_h5-5D8Sfl7RNOwr91HNiK7yqyIw")
genai.configure(api_key=GEMINI_API_KEY)

# ✅ Pick the latest available model automatically
def get_model():
    models = [m.name for m in genai.list_models()]
    print("Available models:", models[:5], "...")  # just preview top 5

    # Prefer the newest and stable options
    if "models/gemini-2.5-flash" in models:
        model_name = "models/gemini-2.5-flash"
    elif "models/gemini-2.5-pro" in models:
        model_name = "models/gemini-2.5-pro"
    elif "models/gemini-flash-latest" in models:
        model_name = "models/gemini-flash-latest"
    else:
        model_name = "models/gemini-pro-latest"

    print(f"✅ Using model: {model_name}")
    return genai.GenerativeModel(model_name)

model = get_model()

# ✅ Chatbot function
def ask_chatbot(query):
    try:
        response = model.generate_content(query)
        return response.text
    except Exception as e:
        return f"⚠️ Chatbot error: {e}"

# Example usage
print(ask_chatbot("Hello Gemini 2.5! How are you?"))
