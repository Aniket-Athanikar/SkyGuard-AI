"""Security Overview page."""
import streamlit as st
from components.badges import chip, severity_chip
from components.cards import empty_state, kpi_tile, render
from components.dropdowns import session_selector
from components.html_helpers import human_label, human_text, session_display_name
from components.page_header import page_header, section_title
from components.tables import render_table
from skyguard.session_questions import answer_session_question, build_session_evidence

def _posture(alerts):
    active = {str(alert.get("severity", "")).lower() for alert in alerts if alert.get("status") == "active"}
    if "critical" in active: return "CRITICAL", "critical", "Critical alerts are active and need immediate review."
    if "high" in active: return "ELEVATED", "high", "High-severity alerts are active."
    if "medium" in active: return "GUARDED", "medium", "Medium-severity alerts are active."
    if active: return "ADVISORY", "low", "Low-severity alerts are active."
    return "NOMINAL", "ok", "No active alerts in the selected scope."

def render_page(database, database_error, frames, zones, result):
    page_header("Security Overview", "Monitor property activity and review AI-generated security intelligence.")
    if not database:
        st.error(f"MySQL monitoring history is unavailable. {database_error or ''}")
        return
    selected_session = session_selector(database, "overview_session")
    try:
        counts = database.get_dashboard_counts(selected_session)
        alerts = database.get_alerts(selected_session)
        historical_frames = database.search_frames(session_id=selected_session)
    except Exception as error:
        st.error(f"Could not load monitoring data: {error}")
        return
    label, tone, message = _posture(alerts)
    render(f'<div class="sg-posture sg-posture-{tone}"><div><div class="sg-label">Threat Posture</div><div class="sg-posture-state">{label}</div><div class="sg-posture-msg">{message}</div></div><div><div class="sg-label">Monitoring Scope</div>{chip(session_display_name(selected_session), "accent")}</div></div>')
    active = sum(alert["status"] == "active" for alert in alerts)
    cols = st.columns(4)
    values = [("Total Frames", counts["frames"], "Analysed and stored", "accent"), ("Tracked Objects", counts["objects"], "Persisted identities", "accent"), ("Active Alerts", active, f"{len(alerts)} total in scope", tone if active else "ok"), ("Monitored Locations", len({row["zone"] for row in historical_frames}), f"{len(zones)} in the simulation", "accent")]
    for col, value in zip(cols, values):
        with col: render(kpi_tile(*value))
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        section_title("AI Analyst Briefing")
        if selected_session:
            try:
                summary = database.get_session_summary(selected_session)
                if summary:
                    with st.container(border=True): st.markdown(summary)
                else: empty_state("No Summary Stored", "This monitoring run has no AI summary yet.")
                question = st.text_input("Ask About This Monitoring Run", placeholder="What objects were detected?", key=f"session-question-{selected_session}")
                if st.button("Ask", key=f"ask-session-{selected_session}"):
                    st.markdown(answer_session_question(question, build_session_evidence(database, selected_session)))
            except Exception as error: st.error(f"Could not load AI briefing: {error}")
        else: empty_state("Select a Monitoring Run", "Choose a run to review its AI briefing and ask follow-up questions.")
    with right:
        section_title("Security Status", f"{len(alerts)} Alert(s)")
        if alerts:
            for alert in alerts[:3]:
                render(f'<div class="sg-mini">{severity_chip(alert.get("severity"))}<div class="sg-mini-title">{human_text(alert.get("title"))}</div><div class="sg-mini-sub">{human_label(alert.get("zone"))} · {human_label(alert.get("status"))}</div></div>')
        else: empty_state("All Clear", "No persisted security alerts.")
    section_title("Recent Frame Activity", f"{len(historical_frames)} Persisted Frame(s)")
    render_table([{"Monitoring Session": row["session_id"], "Frame": row["frame_id"], "Timestamp": row["timestamp"], "Location": human_label(row["zone"]), "Altitude": f"{row['altitude_m']} m", "Description": human_text(row["description"])} for row in historical_frames], "No persisted frame activity is available yet.")
