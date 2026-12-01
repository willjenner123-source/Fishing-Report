import streamlit as st
import pandas as pd
import requests

from datetime import datetime
from zoneinfo import ZoneInfo
from supabase import create_client

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Fishing Assistant",
    page_icon="🎣",
    layout="wide"
)

st.title("🎣 Fishing Assistant")
st.caption("Your personal AI-powered fishing intelligence")

# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

@st.cache_resource
def get_database():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


def load_settings():
    db = get_database()

    result = (
        db.table("app_settings")
        .select("*")
        .eq("id", "default")
        .limit(1)
        .execute()
    )

    if result.data:
        return result.data[0]

    # Create initial settings if none exist.
    initial = {
        "id": "default",
        "app_name": "Fishing Assistant",
        "home_location": "Chifley, NSW 2036, Australia",
        "max_drive_minutes": 60,
        "water_type": "Both",
        "fishing_styles": [
            "Land-based",
            "Boat",
            "Kayak",
            "Beach / Surf"
        ],
        "target_species": ["All species"]
    }

    db.table("app_settings").insert(initial).execute()
    return initial


def save_settings(location, drive_time, water):
    db = get_database()

    settings = {
        "id": "default",
        "app_name": "Fishing Assistant",
        "home_location": location,
        "max_drive_minutes": drive_time,
        "water_type": water,
        "updated_at": datetime.now(
            ZoneInfo("Australia/Sydney")
        ).isoformat()
    }

    db.table("app_settings").upsert(
        settings,
        on_conflict="id"
    ).execute()


# --------------------------------------------------
# LOAD SAVED SETTINGS
# --------------------------------------------------

try:
    settings = load_settings()

except Exception as error:
    st.error("Unable to connect to your fishing database.")
    st.code(str(error))
    st.stop()


# --------------------------------------------------
# SETTINGS PANEL
# --------------------------------------------------

st.sidebar.title("⚙️ Fishing Settings")

st.sidebar.success("Database connected")

with st.sidebar.form("fishing_settings"):

    st.subheader("Your fishing area")

    location = st.text_input(
        "Starting location",
        value=settings["home_location"]
    )

    drive_time = st.slider(
        "Maximum driving time (minutes)",
        min_value=15,
        max_value=240,
        step=15,
        value=int(settings["max_drive_minutes"])
    )

    water = st.selectbox(
        "Water type",
        ["Both", "Saltwater", "Freshwater"],
        index=[
            "Both", "Saltwater", "Freshwater"
        ].index(settings["water_type"])
    )

    save_button = st.form_submit_button(
        "Save my settings",
        use_container_width=True
    )

    if save_button:

        if not location.strip():
            st.error("Please enter a starting location.")

        else:
            try:
                save_settings(
                    location.strip(),
                    drive_time,
                    water
                )

                st.success("Your settings have been saved!")

                st.rerun()

            except Exception as error:
                st.error("Could not save your settings.")
                st.code(str(error))


# --------------------------------------------------
# CURRENT CONFIGURATION
# --------------------------------------------------

st.header("Your fishing configuration")

a, b, c = st.columns(3)

a.metric(
    "Starting location",
    settings["home_location"]
)

b.metric(
    "Maximum drive",
    f"{settings['max_drive_minutes']} min"
)

c.metric(
    "Water type",
    settings["water_type"]
)

st.divider()


# --------------------------------------------------
# LIVE WEATHER
# --------------------------------------------------

st.header("🌤️ Current weather")

@st.cache_data(ttl=1800)
def get_weather():

    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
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
        },
        timeout=20
    )

    response.raise_for_status()

    return response.json()["current"]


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

    st.caption(
        "Current weather near the original Chifley area. "
        "Location-specific weather integration is our next upgrade."
    )

except Exception as error:

    st.warning(f"Weather data unavailable: {error}")


# --------------------------------------------------
# FISHING LOCATIONS
# --------------------------------------------------

st.divider()

st.header("📍 Fishing locations")

st.info(
    f"Future location searches will use "
    f"{settings['home_location']} and a maximum "
    f"drive of {settings['max_drive_minutes']} minutes."
)

st.write(
    "The next development stage will connect road routing "
    "and a verified fishing location database."
)


# --------------------------------------------------
# AI ASSISTANT PLACEHOLDER
# --------------------------------------------------

st.divider()

st.header("🤖 Your AI Fishing Assistant")

question = st.text_input(
    "Ask a fishing question",
    placeholder="Where should I fish this weekend?"
)

if st.button("Ask Fishing Assistant"):

    if question:
        st.info(
            "Your AI assistant will be connected in the next "
            "development stage."
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Fishing Assistant | Version 0.2 | "
    + datetime.now(
        ZoneInfo("Australia/Sydney")
    ).strftime("%d %B %Y %H:%M")
)
