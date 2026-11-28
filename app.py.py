import sqlite3
import uuid
from urllib.parse import quote

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium


# Page configuration must come before other Streamlit UI commands.
st.set_page_config(
    page_title="RoadRakshak",
    page_icon="🛣️",
    layout="wide",
)


# Database setup
conn = sqlite3.connect("roadrakshak.db")
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        problem TEXT NOT NULL,
        description TEXT NOT NULL
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS sos_alerts (
        sos_id TEXT PRIMARY KEY,
        contact_number TEXT NOT NULL,
        location TEXT NOT NULL,
        latitude REAL,
        longitude REAL,
        status TEXT NOT NULL
    )
""")

# Add coordinates to existing complaint databases.
complaint_columns = {
    column[1]
    for column in cursor.execute("PRAGMA table_info(complaints)").fetchall()
}

if "latitude" not in complaint_columns:
    cursor.execute("ALTER TABLE complaints ADD COLUMN latitude REAL")

if "longitude" not in complaint_columns:
    cursor.execute("ALTER TABLE complaints ADD COLUMN longitude REAL")

conn.commit()


# Database information
with st.expander("Database Information"):
    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
    """)

    for (table_name,) in cursor.fetchall():
        st.write(f"Table: {table_name}")
        # Table names come from sqlite_master, but quote them safely.
        safe_table_name = table_name.replace('"', '""')
        cursor.execute(f'PRAGMA table_info("{safe_table_name}")')
        columns = cursor.fetchall()
        st.write("Columns:", [column[1] for column in columns])


# Geocoding setup
geolocator = Nominatim(user_agent="roadrakshak_app")


# Home page
st.title("🛣️ RoadRakshak")
st.subheader("Safer Roads, Better Future")
st.write(
    "Report potholes and damaged roads "
    "to help make our communities safer."
)


# Emergency SOS
st.divider()
st.header("🚨 Emergency SOS")
st.warning(
    "If you are in immediate danger, contact emergency services. "
    "In India, dial 112."
)

with st.form("sos_form"):
    st.subheader("Request Emergency Assistance")

    sos_contact = st.text_input(
        "Emergency Contact Number",
        placeholder="Example: 919876543210",
        help="Enter the country code and number, digits only, for WhatsApp.",
    )
    sos_location = st.text_input(
        "Your Current Location",
        placeholder="Enter road, city, state",
    )

    sos_submit = st.form_submit_button("🚨 ACTIVATE EMERGENCY SOS")

if sos_submit:
    if sos_contact.strip() and sos_location.strip():
        sos_id = str(uuid.uuid4())[:8]
        sos_latitude = None
        sos_longitude = None

        try:
            with st.spinner("Finding your location..."):
                sos_location_data = geolocator.geocode(
                    sos_location.strip(),
                    timeout=10,
                )

            if sos_location_data:
                sos_latitude = sos_location_data.latitude
                sos_longitude = sos_location_data.longitude
            else:
                st.warning("Could not find coordinates for that location.")
        except Exception:
            st.warning("Location lookup failed. The SOS alert will still be saved.")

        cursor.execute(
            """
            INSERT INTO sos_alerts
                (sos_id, contact_number, location, latitude, longitude, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                sos_id,
                sos_contact.strip(),
                sos_location.strip(),
                sos_latitude,
                sos_longitude,
                "SOS ACTIVATED",
            ),
        )
        conn.commit()

        st.error("🚨 Emergency SOS recorded.")
        st.write("SOS ID:", sos_id)
        st.write("Location:", sos_location.strip())

        message = (
            f"EMERGENCY! I need assistance. "
            f"My location is: {sos_location.strip()}"
        )

        if sos_latitude is not None and sos_longitude is not None:
            map_url = (
                f"https://www.google.com/maps?q="
                f"{sos_latitude},{sos_longitude}"
            )
            message += (
                f"\nCoordinates: {sos_latitude}, {sos_longitude}"
                f"\nMap: {map_url}"
            )
            st.write("Coordinates:", sos_latitude, sos_longitude)

        whatsapp_url = (
            f"https://wa.me/{sos_contact.strip()}?text={quote(message)}"
        )
        st.link_button("📲 Send SOS Message on WhatsApp", whatsapp_url)
        st.markdown("[📞 Call Emergency Number 112](tel:112)")
    else:
        st.error("Please enter your emergency contact number and location.")


# Complaint form
st.header("📝 Report a Road Problem")
st.info(
    "Enter a complete location including city, state, and country "
    "for better map accuracy."
)

with st.form("complaint_form"):
    name = st.text_input("Your Name")
    location = st.text_input("Road Location")

    problem = st.selectbox(
        "Select Problem",
        [
            "Pothole",
            "Damaged Road",
            "Waterlogging",
            "Broken Street Light",
            "Other",
        ],
    )

    description = st.text_area("Describe the Problem")
    photo = st.file_uploader(
        "Upload Road Photograph",
        type=["jpg", "jpeg", "png"],
    )

    submitted = st.form_submit_button("Submit Complaint")

if submitted:
    if name.strip() and location.strip() and description.strip():
        complaint_id = str(uuid.uuid4())[:8]
        latitude = None
        longitude = None

        try:
            with st.spinner("Finding road location..."):
                location_data = geolocator.geocode(
                    location.strip(),
                    timeout=10,
                )

            if location_data:
                latitude = location_data.latitude
                longitude = location_data.longitude
            else:
                st.warning(
                    "Could not find that location. "
                    "The complaint will still be saved."
                )
        except Exception:
            st.warning(
                "Location lookup failed. "
                "The complaint will still be saved."
            )

        cursor.execute(
            """
            INSERT INTO complaints
                (id, name, location, problem, description, latitude, longitude)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_id,
                name.strip(),
                location.strip(),
                problem,
                description.strip(),
                latitude,
                longitude,
            ),
        )
        conn.commit()

        st.success("Complaint submitted successfully!")
        st.write("Complaint ID:", complaint_id)
        st.write("Name:", name.strip())
        st.write("Location:", location.strip())
        st.write("Problem:", problem)

        if latitude is not None and longitude is not None:
            st.write("Coordinates:", latitude, longitude)

        if photo is not None:
            st.image(photo, caption="Road Photograph")
    else:
        st.error("Please fill in your name, location, and description.")


# Previous complaints
st.divider()
st.header("📋 Previous Complaints")

cursor.execute("""
    SELECT id, name, location, problem, description
    FROM complaints
    ORDER BY rowid DESC
""")
previous_complaints = cursor.fetchall()

if previous_complaints:
    for complaint in previous_complaints:
        with st.expander(f"Complaint ID: {complaint[0]}"):
            st.write("Name:", complaint[1])
            st.write("Location:", complaint[2])
            st.write("Problem:", complaint[3])
            st.write("Description:", complaint[4])
else:
    st.info("No complaints registered yet.")


# Interactive road map
st.subheader("🗺️ Road Problem Locations")

road_map = folium.Map(
    location=[23.2599, 77.4126],
    zoom_start=12,
)

cursor.execute("""
    SELECT id, name, location, problem, description, latitude, longitude
    FROM complaints
""")
complaints = cursor.fetchall()

for complaint in complaints:
    if complaint[5] is not None and complaint[6] is not None:
        folium.Marker(
            location=[complaint[5], complaint[6]],
            popup=f"{complaint[3]} - {complaint[2]}",
            tooltip=complaint[3],
            icon=folium.Icon(color="red"),
        ).add_to(road_map)

st_folium(road_map, width=1000, height=600)


# Admin dashboard
st.subheader("📊 RoadRakshak Admin Dashboard")

cursor.execute("SELECT COUNT(*) FROM complaints")
total = cursor.fetchone()[0]

cursor.execute("""
    SELECT problem, COUNT(*)
    FROM complaints
    GROUP BY problem
    ORDER BY problem
""")
problem_data = cursor.fetchall()

col1, col2 = st.columns(2)

with col1:
    st.metric("Total Complaints", total)

with col2:
    st.metric("Problem Categories", len(problem_data))

st.subheader("Complaint Statistics")

if problem_data:
    stats_df = pd.DataFrame(problem_data, columns=["Problem", "Count"])
    chart = px.bar(
        stats_df,
        x="Problem",
        y="Count",
        title="Complaints by Problem Type",
    )
    st.plotly_chart(chart, use_container_width=True)
else:
    st.info("There are no complaint statistics to display yet.")


conn.close()