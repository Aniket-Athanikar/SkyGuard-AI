"""SkyGuard AI Streamlit entry point.

This module deliberately owns only application setup, shared runtime state and
navigation. Page-specific presentation lives in ``pages``; reusable UI pieces
live in ``components``.
"""

import streamlit as st

from components.sidebar import render_sidebar, status_rail
from pages import alerts_center, frame_explorer, live_monitoring, object_tracking, overview
from skyguard.database import SkyGuardDatabase
from skyguard.simulator import load_demo_frames
from styles.theme import THEME_CSS


st.set_page_config(
    page_title="SkyGuard AI | Security Operations",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(THEME_CSS, unsafe_allow_html=True)


@st.cache_resource
def get_database() -> SkyGuardDatabase:
    """Create the existing MySQL integration from environment configuration."""

    return SkyGuardDatabase()


def load_runtime():
    """Load simulation data and expose MySQL availability without blocking the UI."""

    frames = load_demo_frames()
    zones = {frame.telemetry.zone for frame in frames}
    try:
        return frames, zones, get_database(), None
    except Exception as error:
        return frames, zones, None, str(error)


def main() -> None:
    if "monitoring_result" not in st.session_state:
        st.session_state.monitoring_result = None

    frames, zones, database, database_error = load_runtime()
    result = st.session_state.monitoring_result
    page = render_sidebar()
    status_rail(page, database, result)

    if page == "Overview":
        overview.render_page(database, database_error, frames, zones, result)
    elif page == "Live Monitoring":
        live_monitoring.render_page(frames, zones, result)
    elif page == "Frame Explorer":
        frame_explorer.render_page(database, database_error)
    elif page == "Object Tracking":
        object_tracking.render_page(database, database_error)
    elif page == "Alerts Center":
        alerts_center.render_page(database, database_error)


if __name__ == "__main__":
    main()
