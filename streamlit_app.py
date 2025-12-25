import streamlit as st
from datetime import datetime
from app.crop_recommendation import recommend_crop_auto
from app.weather_api import get_rain_forecast
from app.location import get_location
from app.chatbot import ask_chatbot

# ------------------- PAGE CONFIG -------------------
st.set_page_config(page_title="🌱 Smart Farming Assistant", layout="centered")

# ------------------- CUSTOM CSS -------------------
st.markdown("""
<style>
/* Page background */
body {
    background-color: #f4f6f9;
}

/* Section card */
.section {
    background: #ffffff;
    padding: 25px;
    border-radius: 15px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    margin-bottom: 25px;
}

# /* Chat container */
# .chat-container {
#     max-width: 700px;
#     margin: auto;
#     height: 420px;
#     overflow-y: auto;
#     padding: 15px;
#     background: #fafafa;
#     border-radius: 15px;
#     border: 1px solid #ddd;
# }

/* User message bubble (right side) */
.user-msg {
    text-align: right;
    background: #000000;
    color: white;
    padding: 10px 14px;
    border-radius: 15px 15px 0 15px;
    margin: 8px 0;
    display: inline-block;
    max-width: 70%;
    word-wrap: break-word;
    float: right;
    clear: both;
}

/* Bot message bubble (left side) */
.bot-msg {
    text-align: left;
    background: #e6e6e6;
    color: black;
    padding: 10px 14px;
    border-radius: 15px 15px 15px 0;
    margin: 8px 0;
    display: inline-block;
    max-width: 70%;
    word-wrap: break-word;
    float: left;
    clear: both;
}

/* Input box */
.stTextInput>div>div>input {
    border-radius: 10px;
    padding: 10px;
}
</style>
""", unsafe_allow_html=True)


# ------------------- SIDEBAR NAVIGATION -------------------
st.sidebar.title("🌱 Smart Farming Assistant")
page = st.sidebar.radio("Choose a section:", ["Crop Recommendation", "Rain Forecast", "AI Chatbot"])


# ------------------- CROP RECOMMENDATION PAGE -------------------
# ------------------- CROP RECOMMENDATION PAGE -------------------
import requests
import streamlit as st

if page == "Crop Recommendation":
    st.markdown("<div class='section'>", unsafe_allow_html=True)
    st.header("🌾 Crop Recommendation")
    
    # Neutral pH (fixed)
    pH = 7.0
    
    if st.button("🔍 Recommend Crop"):
        # Fetch latest feed from ThingSpeak (PRIVATE CHANNEL)
        channel_id = "3098201"
        read_api_key = "4ZZYO0LP4YF9N6XI"
        
        # Fetch the latest 10 entries to handle null data
        url = f"https://api.thingspeak.com/channels/{channel_id}/feeds.json?api_key={read_api_key}&results=10"
        
        try:
            # Fetch from ThingSpeak
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Extract and check feeds
            feeds = data.get("feeds", [])
            
            if not feeds:
                st.error("❌ No feed data available in the channel.")
            else:
                # Find the latest valid (non-null) feed entry
                latest_valid_feed = next(
                    (f for f in reversed(feeds)
                     if f.get("field1") and f.get("field2") and f.get("field3")),
                    None
                )
                
                if latest_valid_feed:
                    # Extract values
                    N = int(float(latest_valid_feed["field1"]))
                    P = int(float(latest_valid_feed["field2"]))
                    K = int(float(latest_valid_feed["field3"]))
                    
                    # Call your crop recommendation function
                    crop, weather, loc = recommend_crop_auto(N, P, K, pH)
                    
                    # Display results in a clean format
                    st.success(f"🌱 **Recommended Crop:** {crop}")
                    
                    # Soil details
                    st.subheader("🌍 Soil Details")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Nitrogen (N)", f"{N} mg/kg")
                    with col2:
                        st.metric("Phosphorus (P)", f"{P} mg/kg")
                    with col3:
                        st.metric("Potassium (K)", f"{K} mg/kg")
                    with col4:
                        st.metric("pH Level", pH)
                    
                    # Weather details
                    if weather:
                        st.subheader("☀️ Weather Details")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Temperature", f"{weather.get('temperature', 'N/A')}°C")
                            st.metric("Humidity", f"{weather.get('humidity', 'N/A')}%")
                        with col2:
                            st.metric("Rainfall", f"{weather.get('rainfall', 'N/A')} mm")
                            if 'condition' in weather:
                                st.info(f"🌤️ Condition: {weather['condition']}")
                    
                    # Location
                    if loc:
                        st.subheader("📍 Location")
                        st.info(f"📌 {loc}")
                
                else:
                    st.error("❌ No valid NPK data found in the recent ThingSpeak entries.")
                    st.info("Check if your ThingSpeak updates are sending valid N, P, K values.")
        
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Failed to fetch data from ThingSpeak: {str(e)}")
        except (ValueError, TypeError) as e:
            st.error(f"❌ Error converting values: {str(e)}")
        except Exception as e:
            st.error(f"❌ Unexpected error: {str(e)}")
    
    st.markdown("</div>", unsafe_allow_html=True)


    
# ------------------- RAIN FORECAST PAGE -------------------
elif page == "Rain Forecast":
    def format_time(timestamp):
        dt = datetime.strptime(timestamp, "%Y-%m-%dT%H:%M")
        return dt.strftime("%b %d, %I:%M %p")

    st.markdown("<div class='section'>", unsafe_allow_html=True)
    st.header("🌧 Rain Forecast")

    if st.button("🌦 Check Rain Forecast"):
        lat, lon, city, _, _ = get_location()

        forecast, prob_string = get_rain_forecast(lat, lon, timezone="Asia/Kolkata")

        if forecast:
            st.success(f"📍 Location: **{city}**")
            st.info(f"📊 12-hourly Rain Probabilities uploaded to ThingSpeak: `{prob_string}`")

            # Show nicely in UI
            for item in forecast:
                start = format_time(item['time'])
                prob = item['prob']
                st.markdown(f"⏰ {start} → 🌧 Probability: **{prob}%**")

        else:
            st.info("☀️ No rain data available ✅")

    st.markdown("</div>", unsafe_allow_html=True)



# ------------------- AI CHATBOT PAGE -------------------
elif page == "AI Chatbot":
    st.markdown("<div class='section'>", unsafe_allow_html=True)
    st.header("🤖 Farming AI Chatbot")

    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    # Chat window
    st.markdown("<div class='chat-container'>", unsafe_allow_html=True)
    for msg in st.session_state["messages"]:
        if msg["role"] == "user":
            st.markdown(f"<div class='user-msg'>👨‍🌾 {msg['content']}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='bot-msg'>🤖 {msg['content']}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # Chat input
    with st.form(key="chat_form", clear_on_submit=True):
        query = st.text_input("💬 Type your message:")
        send = st.form_submit_button("📩 Send")

    if send and query.strip():
        st.session_state["messages"].append({"role": "user", "content": query})
        answer = ask_chatbot(query)
        st.session_state["messages"].append({"role": "bot", "content": answer})
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
