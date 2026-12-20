"""Database-backed dashboard selection controls."""
import streamlit as st
from .html_helpers import cache_session_labels, session_display_name

def session_selector(database, key: str) -> str | None:
    if not database:
        return None
    try:
        sessions = database.get_monitoring_sessions()
    except Exception as error:
        st.error(f"Could not load monitoring sessions: {error}")
        return None
    cache_session_labels(sessions)
    return st.selectbox("Monitoring Session", [None] + sessions, format_func=session_display_name, key=key)
