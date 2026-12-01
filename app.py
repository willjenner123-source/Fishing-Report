import streamlit as st
import pandas as pd
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="Chifley Fishing Intelligence",
    page_icon="🎣",
    layout="wide"
)

st.title("🎣 Chifley Fishing Intelligence")
st.subheader("Your personal AI fishing assistant")

st.info(
    "Home: Chifley NSW 2036 | "
    "Maximum driving time: 60 minutes"
)

st.sidebar.title("Fishing Settings")

fishing_style = st.sidebar.multiselect(
    "Fishing style",
    ["Land-based", "Boat", "Kayak", "Beach / Surf"],
    default=["Land-based", "Boat", "Kayak", "Beach / Surf"]
)

water = st.sidebar.selectbox(
    "Water type",
    ["Both", "Saltwater", "Freshwater"]
)

st.sidebar.success("Your fishing preferences are saved for this session.")

@st.cache_data(ttl=1800)
def get_weather():
    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": -33.95,
        "longitude": 151.24,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation,"
            "wind_speed_10m,"
            "wind_gusts_10m"
        ),
        "timezone": "Australia/Sydney"
    }

    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()["current"]

st.header("Today's conditions")

try:
    weather = get_weather()

    a, b, c, d = st.columns(4)

    a.metric(
        "Temperature",
        f"{weather['temperature_2m']} °C"
    )

    b.metric(
        "Wind",
        f"{weather['wind_speed_10m']} km/h"
    )

    c.metric(
        "Wind gusts",
        f"{weather['wind_gusts_10m']} km/h"
    )

    d.metric(
        "Rain",
        f"{weather['precipitation']} mm"
    )

    st.caption("Live weather near Chifley, Sydney.")

except Exception as error:
    st.warning(f"Weather data temporarily unavailable: {error}")

st.divider()

st.header("Fishing locations")

spots = pd.DataFrame([
    {
        "Location": "Malabar Beach",
        "Style": "Beach / Land-based",
        "Water": "Saltwater"
    },
    {
        "Location": "Botany Bay",
        "Style": "Boat / Kayak / Land-based",
        "Water": "Saltwater"
    },
    {
        "Location": "Dolls Point",
        "Style": "Land-based",
        "Water": "Saltwater"
    },
    {
        "Location": "Lake Parramatta",
        "Style": "Land-based / Kayak",
        "Water": "Freshwater"
    },
    {
        "Location": "Middle Harbour",
        "Style": "Boat / Kayak",
        "Water": "Saltwater"
    }
])

if water != "Both":
    spots = spots[
        spots["Water"] == water
    ]

st.dataframe(
    spots,
    use_container_width=True,
    hide_index=True
)

st.divider()

st.header("AI Fishing Assistant")

question = st.text_input(
    "Ask your fishing assistant",
    placeholder="Where should I fish this weekend?"
)

if st.button("Ask CFI"):
    if question:
        st.info(
            "Your question has been received. "
            "The AI integration will be activated in the next development stage."
        )

st.divider()

st.caption(
    "CFI Version 0.1 | Chifley NSW | "
    + datetime.now(ZoneInfo("Australia/Sydney")).strftime(
        "%d %B %Y %H:%M"
    )
)
