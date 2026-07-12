
import os
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import snowflake.connector
import streamlit as st
from dotenv import load_dotenv
from streamlit_autorefresh import st_autorefresh

# ==============================================================================
# CONFIG
# ==============================================================================
load_dotenv()

APP_TITLE = "Smart City Air Quality Monitoring Dashboard"
REFRESH_INTERVAL_MS = 10_000  # 10 seconds
CACHE_TTL_SECONDS = 10

SEVERITY_ORDER = ["GOOD", "MODERATE", "UNHEALTHY", "HAZARDOUS"]
SEVERITY_COLORS = {
    "GOOD": "#22c55e",
    "MODERATE": "#eab308",
    "UNHEALTHY": "#ef4444",
    "HAZARDOUS": "#a855f7",
}
UNHEALTHY_LEVELS = ("UNHEALTHY", "HAZARDOUS")

NUMERIC_COLUMNS = [
    "PM25", "PM10", "CO2_PPM", "TEMPERATURE_C",
    "HUMIDITY_PCT", "WIND_SPEED_KMH", "AQI_VALUE",
]

PLOTLY_TEMPLATE = "plotly_dark"
CHART_COLOR_SEQUENCE = [
    "#38bdf8", "#a855f7", "#22c55e", "#f97316",
    "#ec4899", "#eab308", "#06b6d4", "#f43f5e",
]

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# CUSTOM CSS — DARK THEME / GLASSMORPHISM
# ==============================================================================
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Poppins:wght@500;600;700;800&display=swap');

:root{
    --bg-primary:#0b0f19;
    --bg-secondary:#0f1420;
    --glass-bg: rgba(255,255,255,0.045);
    --glass-border: rgba(255,255,255,0.09);
    --accent-blue:#38bdf8;
    --accent-purple:#a855f7;
    --accent-green:#22c55e;
    --accent-red:#ef4444;
    --accent-yellow:#eab308;
    --text-primary:#f1f5f9;
    --text-secondary:#94a3b8;
}

html, body, [class*="css"]  { font-family:'Inter', sans-serif; }

.stApp{
    background: radial-gradient(circle at 15% 0%, #14192b 0%, #0b0f19 45%, #070a12 100%);
    color: var(--text-primary);
}

#MainMenu, footer, header {visibility:hidden;}
.block-container{ padding-top:1.2rem; padding-bottom:2rem; max-width:1500px;}

/* ---------- Gradient Header ---------- */
.gradient-header{
    background: linear-gradient(120deg, rgba(56,189,248,0.18), rgba(168,85,247,0.18) 60%, rgba(34,197,94,0.12));
    border:1px solid var(--glass-border);
    border-radius:22px;
    padding:28px 34px;
    margin-bottom:22px;
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    box-shadow: 0 8px 32px rgba(0,0,0,0.35);
    position:relative;
    overflow:hidden;
}
.gradient-header::before{
    content:"";
    position:absolute; inset:0;
    background: radial-gradient(600px circle at 90% -10%, rgba(56,189,248,0.25), transparent 40%);
    pointer-events:none;
}
.header-title{
    font-family:'Poppins', sans-serif;
    font-size:2.15rem;
    font-weight:800;
    background: linear-gradient(90deg, #38bdf8, #a855f7 55%, #22c55e);
    -webkit-background-clip:text;
    -webkit-text-fill-color:transparent;
    margin:0;
    letter-spacing:-0.5px;
}
.header-subtitle{
    color: var(--text-secondary);
    font-size:1.02rem;
    margin-top:4px;
    font-weight:500;
}
.header-meta{
    display:flex; gap:28px; margin-top:18px; flex-wrap:wrap;
}
.meta-chip{
    background: var(--glass-bg);
    border:1px solid var(--glass-border);
    border-radius:12px;
    padding:9px 16px;
    font-size:0.86rem;
    color: var(--text-secondary);
    font-weight:500;
    display:flex; align-items:center; gap:8px;
}
.live-dot{
    height:9px; width:9px; border-radius:50%;
    background:#22c55e;
    display:inline-block;
    box-shadow: 0 0 0 0 rgba(34,197,94,0.7);
    animation: pulse 1.8s infinite;
}
@keyframes pulse{
    0%   { box-shadow: 0 0 0 0 rgba(34,197,94,0.55);}
    70%  { box-shadow: 0 0 0 9px rgba(34,197,94,0);}
    100% { box-shadow: 0 0 0 0 rgba(34,197,94,0);}
}

/* ---------- KPI Cards ---------- */
.kpi-card{
    background: var(--glass-bg);
    border:1px solid var(--glass-border);
    border-radius:18px;
    padding:18px 20px;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    height:128px;
    display:flex; flex-direction:column; justify-content:space-between;
    position:relative;
    overflow:hidden;
}
.kpi-card:hover{
    transform: translateY(-4px);
    border-color: rgba(56,189,248,0.5);
    box-shadow: 0 12px 28px rgba(56,189,248,0.12);
}
.kpi-icon{ font-size:1.5rem; opacity:0.9;}
.kpi-label{
    color: var(--text-secondary);
    font-size:0.8rem;
    font-weight:600;
    text-transform:uppercase;
    letter-spacing:0.6px;
}
.kpi-value{
    font-family:'Poppins', sans-serif;
    font-size:1.85rem;
    font-weight:700;
    color: var(--text-primary);
    margin-top:2px;
}
.kpi-accent-blue   { border-left:3px solid var(--accent-blue); }
.kpi-accent-purple { border-left:3px solid var(--accent-purple); }
.kpi-accent-green  { border-left:3px solid var(--accent-green); }
.kpi-accent-red    { border-left:3px solid var(--accent-red); }
.kpi-accent-yellow { border-left:3px solid var(--accent-yellow); }

/* ---------- Section / Chart Card wrapper ---------- */
.section-title{
    font-family:'Poppins', sans-serif;
    font-size:1.15rem;
    font-weight:700;
    color: var(--text-primary);
    margin: 22px 0 10px 2px;
    display:flex; align-items:center; gap:8px;
}
.chart-card{
    background: var(--glass-bg);
    border:1px solid var(--glass-border);
    border-radius:18px;
    padding:14px 16px 4px 16px;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    margin-bottom:18px;
    transition: border-color 0.25s ease;
}
.chart-card:hover{ border-color: rgba(168,85,247,0.4); }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"]{
    background: linear-gradient(180deg, #0d1220 0%, #0a0e18 100%);
    border-right:1px solid var(--glass-border);
}
section[data-testid="stSidebar"] .stMarkdown h3{
    color: var(--accent-blue);
    font-family:'Poppins', sans-serif;
}
.sidebar-info-box{
    background: var(--glass-bg);
    border:1px solid var(--glass-border);
    border-radius:14px;
    padding:14px;
    font-size:0.82rem;
    color: var(--text-secondary);
    line-height:1.55;
}

/* ---------- Buttons ---------- */
.stButton>button, .stDownloadButton>button{
    background: linear-gradient(90deg, var(--accent-blue), var(--accent-purple));
    color:white; border:none; border-radius:10px;
    font-weight:600; padding:0.5rem 1rem;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    width:100%;
}
.stButton>button:hover, .stDownloadButton>button:hover{
    transform: translateY(-2px);
    box-shadow: 0 8px 18px rgba(56,189,248,0.3);
}

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"]{ gap:6px; }
.stTabs [data-baseweb="tab"]{
    background: var(--glass-bg);
    border:1px solid var(--glass-border);
    border-radius:10px 10px 0 0;
    color: var(--text-secondary);
    font-weight:600;
    padding:10px 16px;
}
.stTabs [aria-selected="true"]{
    color: var(--accent-blue) !important;
    border-bottom:2px solid var(--accent-blue) !important;
}

/* ---------- Dataframe ---------- */
[data-testid="stDataFrame"]{
    border-radius:14px;
    overflow:hidden;
    border:1px solid var(--glass-border);
}

/* ---------- Footer ---------- */
.app-footer{
    margin-top:36px;
    padding:22px 28px;
    text-align:center;
    background: var(--glass-bg);
    border:1px solid var(--glass-border);
    border-radius:18px;
    color: var(--text-secondary);
    font-size:0.86rem;
    line-height:1.7;
}
.app-footer b{ color: var(--text-primary); }

hr{ border-color: var(--glass-border); }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ==============================================================================
# SNOWFLAKE DATA ACCESS
# ==============================================================================
@st.cache_resource(show_spinner=False)
def get_snowflake_connection():
    """
    Create (and cache) a Snowflake connection using the existing project
    credentials from .env. Connection details are NOT modified — this simply
    reuses the standard snowflake-connector-python client.
    """
    return snowflake.connector.connect(
        user=os.environ.get("SNOWFLAKE_USER"),
        password=os.environ.get("SNOWFLAKE_PASSWORD"),
        account=os.environ.get("SNOWFLAKE_ACCOUNT"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE"),
        database=os.environ.get("SNOWFLAKE_DATABASE"),
        schema=os.environ.get("SNOWFLAKE_SCHEMA"),
        role=os.environ.get("SNOWFLAKE_ROLE") or None,
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def fetch_sensor_readings(_refresh_token: int) -> pd.DataFrame:
    """
    Pull the full SENSOR_READINGS table straight from Snowflake.
    `_refresh_token` is only used to bust the cache on manual refresh clicks;
    it is not used inside the query itself.
    """
    table_name = os.environ.get("SNOWFLAKE_TABLE", "SENSOR_READINGS")
    query = f"""
        SELECT
            sensor_id, city, zone_type, pm25, pm10, co2_ppm,
            temperature_c, humidity_pct, wind_speed_kmh,
            aqi_value, severity, recorded_at
        FROM {table_name}
        ORDER BY recorded_at DESC
    """
    conn = get_snowflake_connection()
    cur = conn.cursor()
    try:
        cur.execute(query)
        cols = [c[0].upper() for c in cur.description]
        rows = cur.fetchall()
    finally:
        cur.close()

    df = pd.DataFrame(rows, columns=cols)
    return clean_dataframe(df)


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize types, handle nulls, and standardize categorical values."""
    if df.empty:
        return df

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "RECORDED_AT" in df.columns:
        df["RECORDED_AT"] = pd.to_datetime(df["RECORDED_AT"], errors="coerce")

    if "SEVERITY" in df.columns:
        df["SEVERITY"] = df["SEVERITY"].astype(str).str.upper().str.strip()

    if "CITY" in df.columns:
        df["CITY"] = df["CITY"].astype(str).str.strip()

    if "ZONE_TYPE" in df.columns:
        df["ZONE_TYPE"] = df["ZONE_TYPE"].astype(str).str.strip().str.title()

    df = df.dropna(subset=["AQI_VALUE"]) if "AQI_VALUE" in df.columns else df
    return df.reset_index(drop=True)


# ==============================================================================
# HELPERS
# ==============================================================================
def apply_filters(df: pd.DataFrame, cities, zones, severities) -> pd.DataFrame:
    filtered = df.copy()
    if cities:
        filtered = filtered[filtered["CITY"].isin(cities)]
    if zones:
        filtered = filtered[filtered["ZONE_TYPE"].isin(zones)]
    if severities:
        filtered = filtered[filtered["SEVERITY"].isin(severities)]
    return filtered


def kpi_card(col, icon, label, value, accent="blue"):
    with col:
        st.markdown(
            f"""
            <div class="kpi-card kpi-accent-{accent}">
                <div class="kpi-icon">{icon}</div>
                <div>
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{value}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def section_title(icon, text):
    st.markdown(f'<div class="section-title">{icon} {text}</div>', unsafe_allow_html=True)


def style_fig(fig, height=380):
    """Apply consistent dark/glass styling to every Plotly figure."""
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#e2e8f0", size=12),
        margin=dict(l=10, r=10, t=45, b=10),
        height=height,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#1e293b", font_size=12, font_family="Inter"),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.08)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.08)")
    return fig


def chart_container():
    return st.container()


def empty_state(message="No data matches the current filters."):
    st.info(f"ℹ️ {message}")


# ==============================================================================
# SIDEBAR
# ==============================================================================
def render_sidebar(df: pd.DataFrame):
    st.sidebar.markdown("### 🎛️ Control Panel")
    st.sidebar.markdown("---")

    st.sidebar.markdown("#### 🏙️ City Filter")
    all_cities = sorted(df["CITY"].dropna().unique().tolist()) if not df.empty else []
    selected_cities = st.sidebar.multiselect("Select cities", all_cities, default=[], label_visibility="collapsed")

    st.sidebar.markdown("#### 🏭 Zone Filter")
    all_zones = sorted(df["ZONE_TYPE"].dropna().unique().tolist()) if not df.empty else []
    selected_zones = st.sidebar.multiselect("Select zones", all_zones, default=[], label_visibility="collapsed")

    st.sidebar.markdown("#### ⚠️ Severity Filter")
    all_severities = [s for s in SEVERITY_ORDER if s in df["SEVERITY"].unique()] if not df.empty else []
    selected_severities = st.sidebar.multiselect("Select severity", all_severities, default=[], label_visibility="collapsed")

    st.sidebar.markdown("---")
    col_a, col_b = st.sidebar.columns(2)
    with col_a:
        manual_refresh = st.button("🔄 Refresh", use_container_width=True)
    with col_b:
        if not df.empty:
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ CSV", data=csv_bytes, file_name="sensor_readings_export.csv",
                mime="text/csv", use_container_width=True,
            )

    st.sidebar.markdown("---")
    st.sidebar.markdown("#### ℹ️ Project Information")
    st.sidebar.markdown(
        f"""
        <div class="sidebar-info-box">
        <b>Project:</b> Smart City Air Quality Monitoring System<br>
        <b>Source:</b> Live Snowflake — SENSOR_READINGS<br>
        <b>Auto-refresh:</b> every 10 seconds<br>
        <b>Cities monitored:</b> {len(all_cities)}<br>
        <b>Total records loaded:</b> {len(df):,}<br>
        <b>Developer:</b> Muhammad Owais Hasan Khan<br>
        <b>Roll No:</b> CDE-801202<br>
        <b>Instructor:</b> Sir Ayan Hussain<br>
        <b>Event:</b> Data Engineering Hackathon 2026
        </div>
        """,
        unsafe_allow_html=True,
    )

    return selected_cities, selected_zones, selected_severities, manual_refresh


# ==============================================================================
# HEADER
# ==============================================================================
def render_header():
    now = datetime.now()
    st.markdown(
        f"""
        <div class="gradient-header">
            <div class="header-title">🌍 {APP_TITLE}</div>
            <div class="header-subtitle">Real-Time Air Quality Analytics · Powered by Snowflake &amp; Streamlit</div>
            <div class="header-meta">
                <div class="meta-chip">📅 {now.strftime('%A, %d %B %Y')}</div>
                <div class="meta-chip">🕒 {now.strftime('%I:%M:%S %p')}</div>
                <div class="meta-chip"><span class="live-dot"></span> Live &amp; Streaming</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# KPI ROW
# ==============================================================================
def render_kpis(df: pd.DataFrame):
    section_title("📌", "Key Performance Indicators")

    if df.empty:
        empty_state("No sensor data available to compute KPIs.")
        return

    total_sensors = df["SENSOR_ID"].nunique()
    cities_covered = df["CITY"].nunique()
    avg_aqi = df["AQI_VALUE"].mean()
    max_aqi = df["AQI_VALUE"].max()
    min_aqi = df["AQI_VALUE"].min()
    avg_pm25 = df["PM25"].mean()
    avg_pm10 = df["PM10"].mean()
    unhealthy_count = df[df["SEVERITY"].isin(UNHEALTHY_LEVELS)]["CITY"].nunique()

    row1 = st.columns(4)
    kpi_card(row1[0], "📡", "Total Sensors", f"{total_sensors:,}", "blue")
    kpi_card(row1[1], "🏙️", "Cities Covered", f"{cities_covered:,}", "purple")
    kpi_card(row1[2], "📊", "Average AQI", f"{avg_aqi:,.1f}", "green")
    kpi_card(row1[3], "🔺", "Maximum AQI", f"{max_aqi:,.1f}", "red")

    row2 = st.columns(4)
    kpi_card(row2[0], "🔻", "Minimum AQI", f"{min_aqi:,.1f}", "yellow")
    kpi_card(row2[1], "🌫️", "Average PM2.5", f"{avg_pm25:,.1f} µg/m³", "blue")
    kpi_card(row2[2], "💨", "Average PM10", f"{avg_pm10:,.1f} µg/m³", "purple")
    kpi_card(row2[3], "⚠️", "Unhealthy Locations", f"{unhealthy_count:,}", "red")


# ==============================================================================
# CHART BUILDERS
# ==============================================================================
def bar_by_city(df, value_col, title, color):
    agg = df.groupby("CITY", as_index=False)[value_col].mean().sort_values(value_col, ascending=False)
    fig = px.bar(
        agg, x="CITY", y=value_col, title=title, text_auto=".1f",
        color_discrete_sequence=[color],
    )
    fig.update_traces(marker_line_width=0, textposition="outside")
    return style_fig(fig)


def severity_donut(df):
    counts = df["SEVERITY"].value_counts().reindex(SEVERITY_ORDER).dropna()
    fig = go.Figure(data=[go.Pie(
        labels=counts.index, values=counts.values, hole=0.62,
        marker=dict(colors=[SEVERITY_COLORS.get(s, "#64748b") for s in counts.index]),
        textinfo="label+percent",
    )])
    fig.update_layout(title="Severity Distribution")
    return style_fig(fig)


def zone_distribution(df):
    counts = df["ZONE_TYPE"].value_counts().reset_index()
    counts.columns = ["ZONE_TYPE", "COUNT"]
    fig = px.pie(
        counts, names="ZONE_TYPE", values="COUNT", title="Zone Type Distribution",
        hole=0.35, color_discrete_sequence=CHART_COLOR_SEQUENCE,
    )
    return style_fig(fig)


def aqi_gauge(df):
    avg_aqi = df["AQI_VALUE"].mean()
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=round(avg_aqi, 1),
        delta={"reference": 100, "increasing": {"color": "#ef4444"}, "decreasing": {"color": "#22c55e"}},
        title={"text": "Average AQI Meter"},
        gauge={
            "axis": {"range": [0, 500], "tickcolor": "#94a3b8"},
            "bar": {"color": "#38bdf8"},
            "steps": [
                {"range": [0, 50], "color": "#22c55e"},
                {"range": [50, 100], "color": "#eab308"},
                {"range": [100, 200], "color": "#f97316"},
                {"range": [200, 300], "color": "#ef4444"},
                {"range": [300, 500], "color": "#a855f7"},
            ],
            "threshold": {"line": {"color": "white", "width": 3}, "thickness": 0.8, "value": avg_aqi},
        },
    ))
    return style_fig(fig, height=340)


def aqi_trend(df):
    trend = df.dropna(subset=["RECORDED_AT"]).sort_values("RECORDED_AT")
    if trend.empty:
        return None
    fig = px.line(
        trend, x="RECORDED_AT", y="AQI_VALUE", color="CITY",
        title="AQI Trend Over Time", color_discrete_sequence=CHART_COLOR_SEQUENCE,
    )
    fig.update_traces(mode="lines+markers", marker=dict(size=4))
    return style_fig(fig, height=420)


def scatter_chart(df, x, y, title, color="SEVERITY"):
    fig = px.scatter(
        df, x=x, y=y, color=color, title=title, opacity=0.8,
        color_discrete_map=SEVERITY_COLORS if color == "SEVERITY" else None,
        color_discrete_sequence=CHART_COLOR_SEQUENCE,
    )
    return style_fig(fig)


def bubble_chart(df):
    agg = df.groupby(["CITY", "ZONE_TYPE"], as_index=False).agg(
        AQI_VALUE=("AQI_VALUE", "mean"),
        PM25=("PM25", "mean"),
        READINGS=("AQI_VALUE", "count"),
    )
    fig = px.scatter(
        agg, x="CITY", y="AQI_VALUE", size="PM25", color="ZONE_TYPE",
        size_max=45, title="Bubble Chart — AQI vs City (sized by PM2.5)",
        color_discrete_sequence=CHART_COLOR_SEQUENCE,
        hover_data=["READINGS"],
    )
    return style_fig(fig)


def treemap_chart(df):
    agg = df.groupby(["CITY", "ZONE_TYPE"], as_index=False)["AQI_VALUE"].mean()
    fig = px.treemap(
        agg, path=["CITY", "ZONE_TYPE"], values="AQI_VALUE", color="AQI_VALUE",
        color_continuous_scale=["#22c55e", "#eab308", "#f97316", "#ef4444", "#a855f7"],
        title="Treemap — City → Zone (colored by AQI)",
    )
    return style_fig(fig, height=430)


def box_plot(df):
    fig = px.box(
        df, x="CITY", y="AQI_VALUE", color="CITY", title="AQI Spread by City (Box Plot)",
        color_discrete_sequence=CHART_COLOR_SEQUENCE, points="outliers",
    )
    fig.update_layout(showlegend=False)
    return style_fig(fig)


def histogram_chart(df):
    fig = px.histogram(
        df, x="AQI_VALUE", nbins=30, title="AQI Distribution (Histogram)",
        color_discrete_sequence=["#38bdf8"],
    )
    return style_fig(fig)


def correlation_heatmap(df):
    corr_cols = [c for c in NUMERIC_COLUMNS if c in df.columns]
    corr = df[corr_cols].corr().round(2)
    fig = px.imshow(
        corr, text_auto=True, aspect="auto", title="Correlation Matrix",
        color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
    )
    return style_fig(fig, height=440)


def city_zone_heatmap(df):
    pivot = df.pivot_table(index="CITY", columns="ZONE_TYPE", values="AQI_VALUE", aggfunc="mean")
    fig = px.imshow(
        pivot, text_auto=".0f", aspect="auto", title="Heatmap — Avg AQI (City × Zone)",
        color_continuous_scale=["#22c55e", "#eab308", "#f97316", "#ef4444", "#a855f7"],
    )
    return style_fig(fig, height=420)


# ==============================================================================
# CHART TABS
# ==============================================================================
def render_charts(df: pd.DataFrame):
    if df.empty:
        empty_state("No sensor data available to render charts.")
        return

    tab_overview, tab_pollutants, tab_environment, tab_trends, tab_advanced, tab_table = st.tabs(
        ["📊 Overview", "🌫️ Pollutants", "🌡️ Environmental", "📈 Trends & Correlation",
         "🗺️ Distribution & Advanced", "📋 Data Table"]
    )

    # ---------------- OVERVIEW ----------------
    with tab_overview:
        c1, c2 = st.columns([1, 1])
        with c1:
            with st.container():
                st.markdown('<div class="chart-card">', unsafe_allow_html=True)
                st.plotly_chart(severity_donut(df), use_container_width=True, config={"displayModeBar": False})
                st.markdown('</div>', unsafe_allow_html=True)
        with c2:
            with st.container():
                st.markdown('<div class="chart-card">', unsafe_allow_html=True)
                st.plotly_chart(zone_distribution(df), use_container_width=True, config={"displayModeBar": False})
                st.markdown('</div>', unsafe_allow_html=True)

        c3, c4 = st.columns([1, 1])
        with c3:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(aqi_gauge(df), use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        with c4:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bubble_chart(df), use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- POLLUTANTS ----------------
    with tab_pollutants:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bar_by_city(df, "AQI_VALUE", "AQI by City", "#38bdf8"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bar_by_city(df, "PM25", "PM2.5 by City", "#a855f7"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)

        c3, c4 = st.columns(2)
        with c3:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bar_by_city(df, "PM10", "PM10 by City", "#f97316"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        with c4:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bar_by_city(df, "CO2_PPM", "CO2 by City", "#22c55e"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(scatter_chart(df, "PM25", "PM10", "PM2.5 vs PM10 (Scatter)"),
                         use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- ENVIRONMENTAL ----------------
    with tab_environment:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bar_by_city(df, "TEMPERATURE_C", "Temperature by City", "#ec4899"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(bar_by_city(df, "HUMIDITY_PCT", "Humidity by City", "#06b6d4"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(bar_by_city(df, "WIND_SPEED_KMH", "Wind Speed by City", "#eab308"),
                         use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

        c3, c4 = st.columns(2)
        with c3:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(scatter_chart(df, "TEMPERATURE_C", "AQI_VALUE", "Temperature vs AQI"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        with c4:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(scatter_chart(df, "HUMIDITY_PCT", "AQI_VALUE", "Humidity vs AQI"),
                             use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- TRENDS & CORRELATION ----------------
    with tab_trends:
        trend_fig = aqi_trend(df)
        if trend_fig is not None:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(trend_fig, use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            empty_state("No valid timestamps available for trend analysis.")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(box_plot(df), use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(histogram_chart(df), use_container_width=True, config={"displayModeBar": False})
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(correlation_heatmap(df), use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- DISTRIBUTION & ADVANCED ----------------
    with tab_advanced:
        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(treemap_chart(df), use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(city_zone_heatmap(df), use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- DATA TABLE ----------------
    with tab_table:
        render_data_table(df)


# ==============================================================================
# DATA TABLE (search, sort, filter, pagination, download)
# ==============================================================================
def render_data_table(df: pd.DataFrame):
    section_title("📋", "Interactive Sensor Readings Table")

    search_col, page_size_col = st.columns([3, 1])
    with search_col:
        search_term = st.text_input("🔍 Search (sensor ID, city, zone, severity)", "")
    with page_size_col:
        page_size = st.selectbox("Rows per page", [10, 25, 50, 100], index=1)

    table_df = df.copy()
    if search_term:
        mask = pd.Series(False, index=table_df.index)
        for col in ["SENSOR_ID", "CITY", "ZONE_TYPE", "SEVERITY"]:
            if col in table_df.columns:
                mask |= table_df[col].astype(str).str.contains(search_term, case=False, na=False)
        table_df = table_df[mask]

    sort_col, sort_dir_col = st.columns([2, 1])
    with sort_col:
        sortable_cols = [c for c in table_df.columns]
        sort_column = st.selectbox("Sort by", sortable_cols,
                                    index=sortable_cols.index("RECORDED_AT") if "RECORDED_AT" in sortable_cols else 0)
    with sort_dir_col:
        sort_ascending = st.selectbox("Order", ["Descending", "Ascending"]) == "Ascending"

    table_df = table_df.sort_values(sort_column, ascending=sort_ascending)

    total_rows = len(table_df)
    total_pages = max(1, int(np.ceil(total_rows / page_size)))
    page_number = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)

    start_idx = (page_number - 1) * page_size
    end_idx = start_idx + page_size
    page_df = table_df.iloc[start_idx:end_idx]

    st.dataframe(page_df, use_container_width=True, height=460)
    st.caption(f"Showing rows {start_idx + 1:,}–{min(end_idx, total_rows):,} of {total_rows:,} "
               f"(page {page_number} of {total_pages})")

    csv_bytes = table_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Filtered Data (CSV)", data=csv_bytes,
        file_name="sensor_readings_filtered.csv", mime="text/csv",
    )


# ==============================================================================
# FOOTER
# ==============================================================================
def render_footer():
    st.markdown(
        """
        <div class="app-footer">
            🌆 <b>Smart City Air Quality Monitoring System</b> · Data Engineering Hackathon 2026<br>
            Developed By <b>Muhammad Owais Hasan Khan</b> (CDE-801202) &nbsp;|&nbsp;
            Instructor: <b>Sir Ayan Hussain</b><br>
            Built with Python · Pandas · NumPy · Snowflake · Streamlit · Plotly
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# MAIN APP
# ==============================================================================
def main():
    # Auto-refresh every 10 seconds; the returned counter also acts as our
    # cache-busting token for manual refreshes.
    refresh_count = st_autorefresh(interval=REFRESH_INTERVAL_MS, key="auto_refresh_counter")

    render_header()

    try:
        with st.spinner("⏳ Fetching latest readings from Snowflake..."):
            raw_df = fetch_sensor_readings(refresh_count)
    except Exception as exc:
        st.error(f"❌ Failed to fetch data from Snowflake: {exc}")
        st.stop()
        return

    selected_cities, selected_zones, selected_severities, manual_refresh = render_sidebar(raw_df)

    if manual_refresh:
        fetch_sensor_readings.clear()
        st.rerun()

    filtered_df = apply_filters(raw_df, selected_cities, selected_zones, selected_severities)

    render_kpis(filtered_df)
    render_charts(filtered_df)
    render_footer()


if __name__ == "__main__":
    main()