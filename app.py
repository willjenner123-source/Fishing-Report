import streamlit as st
import pandas as pd
import requests
import uuid
import mimetypes

from datetime import datetime, date
from zoneinfo import ZoneInfo
from supabase import create_client
from streamlit_geolocation import streamlit_geolocation

# ==========================================
# FISHING ASSISTANT
# VERSION 0.3
# ==========================================

st.set_page_config(
    page_title="Fishing Assistant",
    page_icon="🎣",
    layout="wide"
)

st.title("🎣 Fishing Assistant")
st.caption("Your personal fishing intelligence and catch diary")

# ==========================================
# DATABASE CONNECTION
# ==========================================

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

    initial = {
        "id": "default",
        "app_name": "Fishing Assistant",
        "home_location": "Chifley, NSW 2036, Australia",
        "max_drive_minutes": 90,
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

    db.table("app_settings").upsert(
        {
            "id": "default",
            "app_name": "Fishing Assistant",
            "home_location": location,
            "max_drive_minutes": drive_time,
            "water_type": water,
            "updated_at": datetime.now(
                ZoneInfo("Australia/Sydney")
            ).isoformat()
        },
        on_conflict="id"
    ).execute()


# ==========================================
# LOAD SETTINGS
# ==========================================

try:

    settings = load_settings()

except Exception as error:

    st.error("Unable to connect to the database.")
    st.code(str(error))
    st.stop()
# ==========================================
# SIDEBAR SETTINGS
# ==========================================

st.sidebar.title("⚙️ Fishing Settings")
st.sidebar.success("Database connected")

with st.sidebar.form("fishing_settings"):

    st.subheader("Fishing area")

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

    water_options = [
        "Both",
        "Saltwater",
        "Freshwater"
    ]

    current_water = settings.get("water_type", "Both")

    water = st.selectbox(
        "Water type",
        water_options,
        index=water_options.index(current_water)
        if current_water in water_options else 0
    )

    save_button = st.form_submit_button(
        "Save my settings",
        use_container_width=True
    )

    if save_button:

        if not location.strip():

            st.error("Enter a starting location.")

        else:

            try:

                save_settings(
                    location.strip(),
                    drive_time,
                    water
                )

                st.success("Settings saved!")
                st.rerun()

            except Exception as error:

                st.error("Unable to save settings.")
                st.code(str(error))


# ==========================================
# DASHBOARD SUMMARY
# ==========================================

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


# ==========================================
# WEATHER
# ==========================================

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

    weather = @st.cache_data(ttl=1800)
def get_weather():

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

    last_error = None

    # Try twice if the weather service is slow
    for attempt in range(2):

        try:

            response = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params=params,
                timeout=(10, 45)
            )

            response.raise_for_status()

            return response.json()["current"]

        except (requests.exceptions.RequestException,
                KeyError,
                ValueError) as error:

            last_error = error

    raise RuntimeError(
        f"Weather unavailable after two attempts: {last_error}"
    )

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
        "Weather currently uses the original Chifley-area "
        "coordinates. Location-specific weather is a future upgrade."
    )

except Exception as error:

    st.warning(f"Weather unavailable: {error}")


st.divider()

# ==========================================
# PHOTO STORAGE
# ==========================================

def upload_photos(files, record_id):

    db = get_database()
    uploaded_paths = []

    for file in files:

        extension = mimetypes.guess_extension(
            file.type or "image/jpeg"
        ) or ".jpg"

        safe_name = f"{uuid.uuid4()}{extension}"

        storage_path = f"{record_id}/{safe_name}"

        db.storage.from_("catch-photos").upload(
            path=storage_path,
            file=file.getvalue(),
            file_options={
                "content-type": file.type or "image/jpeg",
                "upsert": "false"
            }
        )

        uploaded_paths.append(storage_path)

    return uploaded_paths


def get_photo_url(path):

    db = get_database()

    result = db.storage.from_("catch-photos").create_signed_url(
        path,
        3600
    )

    if isinstance(result, dict):

        return (
            result.get("signedURL")
            or result.get("signedUrl")
        )

    return None


# ==========================================
# CATCH DIARY
# ==========================================

st.header("📖 My Catch Diary")

st.write(
    "Record your catches, save GPS locations "
    "and upload photographs."
)

tab_add, tab_history, tab_map = st.tabs(
    [
        "➕ Add a catch",
        "📚 Catch history",
        "🗺️ My fishing map"
    ]
)


# ==========================================
# ADD A CATCH
# ==========================================

with tab_add:

    st.subheader("Record a new catch")

    st.markdown("### 📍 GPS location")

    st.caption(
        "Allow location access in your browser "
        "to capture your current GPS coordinates."
    )

    gps_result = None

    try:

        gps_result = streamlit_geolocation()

    except Exception:

        st.info(
            "Automatic GPS unavailable. "
            "Enter coordinates manually."
        )

    gps_lat = None
    gps_lon = None

    if isinstance(gps_result, dict):

        gps_lat = gps_result.get("latitude")
        gps_lon = gps_result.get("longitude")

        if gps_lat is not None and gps_lon is not None:

            st.success(
                f"GPS captured: {gps_lat:.6f}, "
                f"{gps_lon:.6f}"
            )

    with st.form("new_catch", clear_on_submit=True):

        spot_name = st.text_input(
            "Fishing spot name",
            value="My favourite spot"
        )

        species_options = [
            "Dusky flathead",
            "Bream",
            "Snapper",
            "Kingfish",
            "Australian bass",
            "Tailor",
            "Whiting",
            "Trevally",
            "Australian salmon",
            "Mulloway",
            "Luderick",
            "Squid",
            "Other"
        ]

        species = st.selectbox(
            "Species caught",
            species_options
        )

        if species == "Other":

            species = st.text_input(
                "Enter species name",
                key="other_species"
            )

        fishing_method = st.selectbox(
            "Fishing method",
            [
                "Land-based",
                "Boat",
                "Kayak",
                "Beach / surf"
            ]
        )

        catch_date = st.date_input(
            "Date caught",
            value=date.today(),
            max_value=date.today()
        )

        st.markdown("### Manual GPS coordinates")

        use_manual = st.checkbox(
            "Enter GPS coordinates manually",
            value=False
        )

        if use_manual:

            col1, col2 = st.columns(2)

            with col1:

                gps_lat = st.number_input(
                    "Latitude",
                    min_value=-90.0,
                    max_value=90.0,
                    value=-33.95,
                    format="%.6f"
                )

            with col2:

                gps_lon = st.number_input(
                    "Longitude",
                    min_value=-180.0,
                    max_value=180.0,
                    value=151.24,
                    format="%.6f"
                )

        notes = st.text_area(
            "Catch notes",
            placeholder=(
                "Bait, lure, tide, weather, "
                "time, fish size and other details..."
            )
        )

        st.markdown("### 📸 Catch photographs")

        photos = st.file_uploader(
            "Upload catch photographs",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True
        )

        if photos:

            st.caption(
                f"{len(photos)} photograph(s) selected"
            )

            photo_columns = st.columns(3)

            for index, photo in enumerate(photos):

                with photo_columns[index % 3]:

                    st.image(
                        photo,
                        caption=photo.name,
                        use_container_width=True
                    )

        submitted = st.form_submit_button(
            "💾 Save catch record",
            use_container_width=True
        )

        if submitted:

            if not spot_name.strip():

                st.error(
                    "Please enter a fishing spot name."
                )

            elif not species or not species.strip():

                st.error(
                    "Please select or enter a species."
                )

            elif (gps_lat is None) != (gps_lon is None):

                st.error(
                    "Both GPS coordinates are required."
                )

            else:

                try:

                    db = get_database()

                    record_id = str(uuid.uuid4())

                    photo_paths = upload_photos(
                        photos or [],
                        record_id
                    )

                    record = {
                        "id": record_id,
                        "spot_name": spot_name.strip(),
                        "species": species.strip(),
                        "fishing_method": fishing_method,
                        "caught_at": catch_date.isoformat(),
                        "latitude": gps_lat,
                        "longitude": gps_lon,
                        "notes": notes,
                        "photo_paths": photo_paths
                    }

                    db.table("catch_records").insert(
                        record
                    ).execute()

                    st.success(
                        "Your catch has been saved successfully!"
                    )

                    st.balloons()

                except Exception as error:

                    st.error(
                        "Unable to save your catch record."
                    )

                    st.code(str(error))

# ==========================================
# CATCH HISTORY
# ==========================================

with tab_history:

    st.subheader("Your previous catches")

    try:

        db = get_database()

        result = (
            db.table("catch_records")
            .select("*")
            .order("caught_at", desc=True)
            .execute()
        )

        catches = result.data or []

        if not catches:

            st.info(
                "No catches recorded yet. "
                "Add your first catch above!"
            )

        else:

            st.metric(
                "Total catch records",
                len(catches)
            )

            for catch in catches:

                with st.expander(
                    f"🐟 {catch['species']} — "
                    f"{catch['spot_name']} — "
                    f"{catch['caught_at']}"
                ):

                    st.write(
                        "**Fishing method:**",
                        catch["fishing_method"]
                    )

                    if catch.get("latitude") is not None:

                        st.write(
                            "**GPS:**",
                            f"{catch['latitude']}, "
                            f"{catch['longitude']}"
                        )

                    if catch.get("notes"):

                        st.write(
                            "**Notes:**",
                            catch["notes"]
                        )

                    for path in catch.get(
                        "photo_paths", []
                    ):

                        try:

                            photo_url = get_photo_url(path)

                            if photo_url:

                                st.image(
                                    photo_url,
                                    use_container_width=True
                                )

                        except Exception:

                            st.warning(
                                "Unable to load one of the photographs."
                            )

    except Exception as error:

        st.error("Unable to load catch history.")
        st.code(str(error))


# ==========================================
# PERSONAL FISHING MAP
# ==========================================

with tab_map:

    st.subheader("🗺️ Your personal fishing map")

    try:

        db = get_database()

        result = (
            db.table("catch_records")
            .select(
                "spot_name,species,latitude,longitude,caught_at"
            )
            .execute()
        )

        catches = result.data or []

        mapped_catches = [
            catch for catch in catches
            if catch.get("latitude") is not None
            and catch.get("longitude") is not None
        ]

        if mapped_catches:

            map_data = pd.DataFrame([

                {
                    "lat": catch["latitude"],
                    "lon": catch["longitude"],
                    "Spot": catch["spot_name"],
                    "Species": catch["species"],
                    "Date": catch["caught_at"]
                }

                for catch in mapped_catches

            ])

            st.map(
                map_data,
                latitude="lat",
                longitude="lon",
                size=30
            )

            st.write("### Your mapped catches")

            st.dataframe(
                map_data[
                    ["Spot", "Species", "Date"]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Your map will display catch markers "
                "after you save records with GPS coordinates."
            )

    except Exception as error:

        st.error("Unable to load your fishing map.")
        st.code(str(error))


# ==========================================
# LOCATION INTELLIGENCE
# ==========================================

st.divider()

st.header("📍 Fishing location intelligence")

st.info(
    f"Your current search area is "
    f"{settings['home_location']} with a "
    f"{settings['max_drive_minutes']}-minute driving limit. "
    "Verified fishing locations and road routing "
    "will be added in a future release."
)


# ==========================================
# AI FISHING ASSISTANT
# ==========================================

st.divider()

st.header("🤖 AI Fishing Assistant")

question = st.text_input(
    "Ask your fishing assistant",
    placeholder=(
        "Where should I target dusky flathead this weekend?"
    )
)

if st.button("Ask Fishing Assistant"):

    if question:

        st.info(
            "AI analysis and personalised fishing "
            "recommendations will be activated in "
            "the next development stage."
        )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Fishing Assistant | Version 0.3 | "
    + datetime.now(
        ZoneInfo("Australia/Sydney")
    ).strftime("%d %B %Y %H:%M")
)
