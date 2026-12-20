"""Safe HTML and presentation helpers for Streamlit dashboard components.

These functions format values only at the rendering boundary. Database IDs and
stored values remain unchanged for queries, relationships, and business logic.
"""

import html
import json
import re

import streamlit as st


FIELD_LABELS = {
    "session_id": "Monitoring Session", "Session": "Monitoring Session",
    "frame_id": "Frame", "Frame": "Frame", "timestamp": "Timestamp",
    "Timestamp": "Timestamp", "zone": "Location", "Zone": "Location",
    "altitude_m": "Altitude (m)", "Altitude": "Altitude",
    "description": "Description", "Description": "Description",
    "summary": "AI Analysis", "detected_objects": "Detected Objects",
    "object_id": "Object", "object_type": "Object Type",
    "current_zone": "Current Location", "last_activity": "Last Activity",
    "first_seen": "First Seen", "last_seen": "Last Seen",
    "related_object_id": "Related Object", "related_frame_ids": "Related Frames",
    "rule_name": "Rule", "severity": "Severity", "status": "Status",
    "activities": "Observation History", "object_query": "Object",
    "start_time": "Start Time", "end_time": "End Time", "activity": "Activity",
    "alert_type": "Alert Type",
}


def esc(value, default: str = "—") -> str:
    """HTML-escape dynamic content before it is placed in dashboard markup."""

    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    return html.escape(str(value), quote=True).replace("$", "&#36;").replace("\n", "<br>")


def human_label(value, default: str = "—") -> str:
    """Turn an internal identifier into a title-cased display label."""

    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    text = str(value).strip().rsplit(":", 1)[-1]
    text = re.sub(r"[_-]+", " ", text)
    return re.sub(r"\s+", " ", text).title().replace("Ai", "AI")


def human_text(value, default: str = "—") -> str:
    """Make persisted prose readable without mutating stored content."""

    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    text = re.sub(r"\s+", " ", re.sub(r"[_-]+", " ", str(value).strip()))
    return text[:1].upper() + text[1:]


def session_display_name(session_id: str | None) -> str:
    """Use a friendly run label while retaining the UUID as the widget value."""

    if session_id is None:
        return "All Monitoring Runs"
    return st.session_state.get("session_display_labels", {}).get(session_id, "Monitoring Run")


def cache_session_labels(sessions: list[str]) -> None:
    st.session_state["session_display_labels"] = {
        session_id: f"Monitoring Run {index:03d}"
        for index, session_id in enumerate(sessions, start=1)
    }


def format_ids(value) -> str:
    """Format related IDs for display without leaking session prefixes."""

    if value is None or value == "":
        return "None"
    if isinstance(value, str) and value.strip().startswith("["):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            pass
    if isinstance(value, (list, tuple, set)):
        return ", ".join(human_label(item) for item in value) or "None"
    return human_label(value)


def format_activity_history(value) -> list[dict]:
    """Normalize Pydantic, dict, JSON, and legacy-string activity histories."""

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = [value] if value.strip() else []
    if not isinstance(value, (list, tuple)):
        value = [value] if value is not None else []

    history = []
    for event in value:
        if hasattr(event, "model_dump"):
            event = event.model_dump()
        if isinstance(event, dict):
            history.append({
                "Timestamp": event.get("timestamp", "Unknown"),
                "Frame": event.get("frame_id", "Unknown"),
                "Location": human_label(event.get("zone"), "Unknown"),
                "Activity": human_text(event.get("activity"), "Unknown"),
            })
        else:
            history.append({
                "Timestamp": "Legacy Record",
                "Frame": "—",
                "Location": "—",
                "Activity": human_text(event),
            })
    return history
