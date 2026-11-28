import sqlite3
import uuid
from urllib.parse import quote

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium


st.set_page_config(
    page_title="RoadRakshak | Safer roads",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# App theme
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
        --ink: #17251f;
        --muted: #66766e;
        --green: #176b50;
        --lime: #d6ef85;
        --paper: #f7f8f3;
        --line: #e3e9e1;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: var(--paper);
        color: var(--ink);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 1320px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        font-family: 'Manrope', sans-serif !important;
        color: var(--ink);
        letter-spacing: -.035em;
    }

    h1 {
        font-size: clamp(2.5rem, 5vw, 4.5rem) !important;
        line-height: 1.02 !important;
    }

    h2 {
        font-size: 1.8rem !important;
    }

    p, label, .stMarkdown {
        color: var(--ink);
    }

    .brand {
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 0 0 1rem;
    }

    .brand-name {
        color: var(--ink);
        font-family: 'Manrope', sans-serif;
        font-size: 1.35rem;
        font-weight: 800;
    }

    .brand-tag {
        color: var(--muted);
        font-size: .72rem;
        letter-spacing: .12em;
    }

    .hero {
        background:
            radial-gradient(circle at 88% 18%, #8ab77a55 0, transparent 26%),
            linear-gradient(120deg, #123f34 0%, #176b50 62%, #4e9272 100%);
        border-radius: 28px;
        padding: clamp(26px, 5vw, 58px);
        color: white;
        position: relative;
        overflow: hidden;
        margin: 0 0 1.5rem;
        box-shadow: 0 18px 45px #176b5020;
    }

    .hero:after {
        content: '🛣️';
        position: absolute;
        right: 5%;
        bottom: -35px;
        font-size: clamp(100px, 18vw, 220px);
        opacity: .13;
        transform: rotate(-12deg);
    }

    .hero h1 {
        color: white !important;
        margin: .4rem 0 .7rem;
        max-width: 720px;
    }

    .hero p {
        color: #e1eee6;
        max-width: 650px;
        font-size: 1.08rem;
        line-height: 1.7;
    }

    .eyebrow {
        color: var(--lime);
        text-transform: uppercase;
        letter-spacing: .15em;
        font-size: .76rem;
        font-weight: 700;
    }

    .pill {
        display: inline-block;
        border: 1px solid #ffffff50;
        color: #f1f8f3;
        border-radius: 999px;
        padding: 7px 12px;
        font-size: .8rem;
        margin-top: 8px;
    }

    .section-intro {
        color: var(--muted);
        margin-top: -.7rem;
        margin-bottom: 1rem;
    }

    div[data-testid="stForm"],
    div[data-testid="stExpander"],
    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid var(--line);
        border-radius: 18px;
    }

    div[data-testid="stForm"] {
        padding: 1.2rem 1.35rem;
    }

    div[data-testid="stMetric"] {
        padding: 1rem 1.1rem;
        box-shadow: 0 5px 18px #193d2810;
        transition: transform .18s, box-shadow .18s;
    }

    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 26px #193d2818;
    }

    div[data-testid="stMetric"] label {
        color: var(--muted);
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: var(--green);
        font-family: 'Manrope', sans-serif;
    }

    .stButton > button,
    .stFormSubmitButton > button,
    .stLinkButton > a {
        border-radius: 12px;
        border: 0;
        background: var(--green);
        color: white;
        font-weight: 700;
        padding: .65rem 1.1rem;
        transition: transform .15s, background .15s;
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover,
    .stLinkButton > a:hover {
        background: #10563f;
        color: white;
        transform: translateY(-1px);
    }

    .stTextInput input,
    .stTextArea textarea,
    [data-baseweb="select"] > div {
        border-radius: 11px !important;
        border-color: #d8e2d8 !important;
        background: #fff !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: #edf1e9;
        border-radius: 14px;
        padding: 6px;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        height: 44px;
        padding: 0 16px;
        color: #52635a;
    }

    .stTabs [aria-selected="true"] {
        background: white !important;
        color: var(--green) !important;
    }

    div[data-testid="stAlert"] {
        border-radius: 14px;
    }

    @media (max-width: 700px) {
        .block-container {
            padding: 1rem 1rem 2rem;
        }

        .hero {
            border-radius: 20px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Database setup and migration for older databases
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

complaint_columns = {
    column[1]
    for column in cursor.execute(
        "PRAGMA table_info(complaints)"
    ).fetchall()
}

if "latitude" not in complaint_columns:
    cursor.execute("ALTER TABLE complaints ADD COLUMN latitude REAL")

if "longitude" not in complaint_columns:
    cursor.execute("ALTER TABLE complaints ADD COLUMN longitude REAL")

conn.commit()

geolocator = Nominatim(user_agent="roadrakshak_app")


# Logo
st.markdown(
    """
    <div class="brand">
      <svg width="54" height="54" viewBox="0 0 160 160"
           role="img" aria-label="RoadRakshak shield and road logo">
        <defs>
          <linearGradient id="brandShield" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="#1b7658"/>
            <stop offset="1" stop-color="#104638"/>
          </linearGradient>
        </defs>
        <path d="M80 5 145 29v48c0 42-27 70-65 88C42 147 15 119 15 77V29z"
              fill="url(#brandShield)"/>
        <path d="m68 28 24 0-7 31h22l-8 30h18l-8 34H54l8-34H44l8-30h10z"
              fill="#fff"/>
        <path d="m80 39-5 20h17l-5 18h17l-4 14H76l7-28H61l5-24z"
              fill="#d6ef85"/>
      </svg>
      <div>
        <div class="brand-name">RoadRakshak</div>
        <div class="brand-tag">SAFER ROADS, TOGETHER</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# Welcome banner
st.markdown(
    """
    <section class="hero">
      <div class="eyebrow">Community powered · Safer streets</div>
      <h1>Make every road<br>safer together.</h1>
      <p>
        Spot a pothole or a damaged street? Share it with your community
        and help put safer journeys on the map.
      </p>
      <span class="pill">📍 Report · Map · Improve</span>
    </section>
    """,
    unsafe_allow_html=True,
)


# At-a-glance counts
cursor.execute("SELECT COUNT(*) FROM complaints")
complaint_total = cursor.fetchone()[0]

cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE latitude IS NOT NULL AND longitude IS NOT NULL
""")
mapped_total = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM sos_alerts")
sos_total = cursor.fetchone()[0]

metric1, metric2, metric3 = st.columns(3)
metric1.metric("📝 Community reports", complaint_total)
metric2.metric("📍 Issues on the map", mapped_total)
metric3.metric("🚨 SOS alerts recorded", sos_total)


# Main app tabs
st.write("")
report_tab, map_tab, dashboard_tab, sos_tab = st.tabs(
    [
        "✍️ Report an issue",
        "🗺️ Road map",
        "📊 Insights",
        "🚨 Emergency SOS",
    ]
)


# Road complaint form and recent reports
with report_tab:
    st.header("Help improve a road")
    st.markdown(
        '<p class="section-intro">'
        "A few details help the right people understand what needs attention."
        "</p>",
        unsafe_allow_html=True,
    )
    st.info(
        "For better map accuracy, include the road, city, state, and country.",
        icon="📍",
    )

    with st.form("complaint_form", clear_on_submit=True):
        name = st.text_input("Your name", placeholder="Name")
        location = st.text_input(
            "Road location",
            placeholder="Example: MG Road, Bhopal, Madhya Pradesh, India",
        )
        problem = st.selectbox(
            "What did you notice?",
            [
                "Pothole",
                "Damaged Road",
                "Waterlogging",
                "Broken Street Light",
                "Other",
            ],
        )
        description = st.text_area(
            "Describe the problem",
            placeholder="Add a short description…",
            height=110,
        )
        submitted = st.form_submit_button(
            "🌱 Submit road report",
            use_container_width=True,
        )

    if submitted:
        if name.strip() and location.strip() and description.strip():
            complaint_id = str(uuid.uuid4())[:8]
            latitude = None
            longitude = None

            try:
                with st.spinner("Finding the location…"):
                    location_data = geolocator.geocode(
                        location.strip(),
                        timeout=10,
                    )

                if location_data:
                    latitude = location_data.latitude
                    longitude = location_data.longitude
                else:
                    st.warning(
                        "We couldn't find map coordinates. "
                        "Your report will still be saved."
                    )
            except Exception:
                st.warning(
                    "Location lookup isn't available right now. "
                    "Your report will still be saved."
                )

            cursor.execute("""
                INSERT INTO complaints
                    (id, name, location, problem, description, latitude, longitude)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                complaint_id,
                name.strip(),
                location.strip(),
                problem,
                description.strip(),
                latitude,
                longitude,
            ))
            conn.commit()

            st.success(
                f"Report submitted! Your reference ID is **{complaint_id}**."
            )
        else:
            st.error("Please fill in your name, location, and description.")

    st.subheader("Recent community reports")

    cursor.execute("""
        SELECT id, name, location, problem, description
        FROM complaints
        ORDER BY rowid DESC
        LIMIT 20
    """)
    recent_complaints = cursor.fetchall()

    if recent_complaints:
        for item in recent_complaints:
            with st.expander(
                f"🔸 {item[3]}  ·  {item[2]}  ·  Ref {item[0]}"
            ):
                st.write(f"**Reported by:** {item[1]}")
                st.write(f"**Details:** {item[4]}")
    else:
        st.caption(
            "No reports yet. Your community can be the first to add one."
        )


# Interactive road map
with map_tab:
    st.header("Road issues, at a glance")
    st.markdown(
        '<p class="section-intro">'
        "Explore submitted reports with a location that could be matched."
        "</p>",
        unsafe_allow_html=True,
    )

    cursor.execute("""
        SELECT id, name, location, problem, description, latitude, longitude
        FROM complaints
    """)
    complaints = cursor.fetchall()

    road_map = folium.Map(
        location=[23.2599, 77.4126],
        zoom_start=12,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    plotted = 0

    for item in complaints:
        if item[5] is not None and item[6] is not None:
            folium.Marker(
                location=[item[5], item[6]],
                popup=folium.Popup(
                    f"<b>{item[3]}</b><br>{item[2]}<br>{item[4]}",
                    max_width=280,
                ),
                tooltip=f"{item[3]} · {item[2]}",
                icon=folium.Icon(
                    color="darkgreen",
                    icon="exclamation-sign",
                    prefix="glyphicon",
                ),
            ).add_to(road_map)
            plotted += 1

    st_folium(
        road_map,
        width=1000,
        height=540,
        key="road_map",
    )

    if not plotted:
        st.caption(
            "No reports with map coordinates yet. "
            "Add a detailed location when submitting a report."
        )


# Complaint statistics
with dashboard_tab:
    st.header("Community road insights")
    st.markdown(
        '<p class="section-intro">'
        "A quick picture of the problems people have reported."
        "</p>",
        unsafe_allow_html=True,
    )

    cursor.execute("""
        SELECT problem, COUNT(*)
        FROM complaints
        GROUP BY problem
        ORDER BY problem
    """)
    problem_data = cursor.fetchall()

    if problem_data:
        stats_df = pd.DataFrame(
            problem_data,
            columns=["Road issue", "Reports"],
        )

        chart = px.bar(
            stats_df,
            x="Road issue",
            y="Reports",
            color="Road issue",
            color_discrete_sequence=[
                "#176b50",
                "#8dbb6a",
                "#f0a35a",
                "#6596a2",
                "#9a83b8",
            ],
            template="plotly_white",
            text="Reports",
        )
        chart.update_layout(
            showlegend=False,
            margin=dict(l=10, r=10, t=20, b=10),
            plot_bgcolor="white",
            paper_bgcolor="white",
            font=dict(family="DM Sans", color="#17251f"),
            xaxis_title=None,
            yaxis_title="Number of reports",
        )
        chart.update_traces(
            marker_line_width=0,
            textposition="outside",
            cliponaxis=False,
        )

        st.plotly_chart(chart, use_container_width=True)
        st.dataframe(
            stats_df,
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.info(
            "Once reports come in, their categories will appear here.",
            icon="🌿",
        )


# Emergency SOS
with sos_tab:
    st.header("Need urgent help?")
    st.markdown(
        '<p class="section-intro">'
        "Use this to prepare an SOS message for someone you trust."
        "</p>",
        unsafe_allow_html=True,
    )
    st.error(
        "If you are in immediate danger in India, call **112** now. "
        "This app does not contact emergency services.",
        icon="⚠️",
    )

    with st.form("sos_form"):
        sos_contact = st.text_input(
            "Trusted contact’s WhatsApp number",
            placeholder="Country code + number, digits only",
        )
        sos_location = st.text_input(
            "Your location",
            placeholder="Road, city, state",
        )
        sos_submit = st.form_submit_button(
            "🚨 Prepare SOS message",
            use_container_width=True,
        )

    if sos_submit:
        if sos_contact.strip() and sos_location.strip():
            sos_id = str(uuid.uuid4())[:8]
            sos_latitude = None
            sos_longitude = None

            try:
                with st.spinner("Looking up your location…"):
                    sos_location_data = geolocator.geocode(
                        sos_location.strip(),
                        timeout=10,
                    )

                if sos_location_data:
                    sos_latitude = sos_location_data.latitude
                    sos_longitude = sos_location_data.longitude
            except Exception:
                st.warning(
                    "We couldn't look up coordinates. "
                    "Your typed location will be included."
                )

            cursor.execute("""
                INSERT INTO sos_alerts
                    (sos_id, contact_number, location, latitude, longitude, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                sos_id,
                sos_contact.strip(),
                sos_location.strip(),
                sos_latitude,
                sos_longitude,
                "SOS PREPARED",
            ))
            conn.commit()

            message = (
                f"EMERGENCY! I need assistance. "
                f"My location is: {sos_location.strip()}"
            )

            if sos_latitude is not None and sos_longitude is not None:
                message += (
                    f"\nMap: https://www.google.com/maps?"
                    f"q={sos_latitude},{sos_longitude}"
                )

            whatsapp_url = (
                f"https://wa.me/{sos_contact.strip()}?text={quote(message)}"
            )

            st.success(f"SOS message is ready. Reference ID: **{sos_id}**")
            st.link_button(
                "📲 Open WhatsApp message",
                whatsapp_url,
                use_container_width=True,
            )
            st.markdown("[📞 Call emergency services at 112](tel:112)")
        else:
            st.error("Enter both the trusted contact number and your location.")


st.markdown(
    '<div class="footer">'
    "🛣️ RoadRakshak · Small reports can make a big difference."
    "</div>",
    unsafe_allow_html=True,
)

conn.close()
