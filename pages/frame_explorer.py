"""Persisted frame search and inspection page."""
from datetime import datetime, time
import streamlit as st
from components.badges import chip
from components.cards import empty_state, kpi_tile, render
from components.dropdowns import session_selector
from components.html_helpers import FIELD_LABELS, human_label, human_text, session_display_name
from components.page_header import page_header, section_title
from components.tables import render_table
from skyguard.historical_search import search_historical_events

def render_page(database, database_error):
    page_header("Frame Explorer", "Search and inspect persisted drone frame history.")
    if not database:
        st.error(f"MySQL monitoring history is unavailable. {database_error or ''}")
        return
    top_left, top_right = st.columns([1, 2], gap="large")
    with top_left: session_id = session_selector(database, "frame_session")
    with top_right: query = st.text_input("Ask Historical Search", placeholder="Show me when a blue vehicle entered the property.", key="historical-query")
    if query:
        try:
            criteria, events = search_historical_events(database, query, session_id=session_id)
            render('<div class="sg-chips">' + ''.join(chip(f"{FIELD_LABELS.get(key, human_label(key))}: {human_label(value) if key not in {'start_time','end_time'} else value}", "accent") for key, value in criteria.model_dump(exclude_none=True).items()) + '</div>')
            render_table(events, "No historical events matched this search.")
        except Exception as error: st.error(f"Could not search historical events: {error}")
    section_title("Filters")
    try: zones = sorted({row["zone"] for row in database.search_frames(session_id=session_id)})
    except Exception as error: st.error(f"Could not load locations: {error}"); zones = []
    c1, c2, c3, c4 = st.columns(4)
    with c1: object_query = st.text_input("Object Search", placeholder="Ford F150, person...")
    with c2: zone = st.selectbox("Filter by Location", ["All Locations"] + zones, format_func=lambda value: value if value == "All Locations" else human_label(value))
    with c3: start_date = st.date_input("Start Date", value=None)
    with c4: end_date = st.date_input("End Date", value=None)
    if start_date and end_date and start_date > end_date:
        st.warning("Start date must be on or before the end date."); filtered = []
    else:
        try: filtered = database.search_frames(object_query=object_query or None, zone=None if zone == "All Locations" else zone, start_time=datetime.combine(start_date, time.min) if start_date else None, end_time=datetime.combine(end_date, time.max) if end_date else None, session_id=session_id)
        except Exception as error: st.error(f"Could not search frame history: {error}"); filtered = []
    section_title("Frame History", f"{len(filtered)} Matching Persisted Frames")
    render_table(filtered, "No persisted frames match the selected filters.")
    if not filtered: return
    section_title("Frame Inspector")
    key = st.selectbox("Choose Frame", [(row["session_id"], row["frame_id"]) for row in filtered], format_func=lambda item: f"{session_display_name(item[0])} · Frame {item[1]}")
    render(''.join(f'<span class="sg-frame {"sg-frame-on" if (row["session_id"],row["frame_id"]) == key else ""}"><b>Frame {row["frame_id"]}</b><i>{human_label(row["zone"])}</i></span>' for row in filtered[:80]))
    try:
        selected = database.get_frame(key[1], session_id=key[0])
        row = next(item for item in filtered if (item["session_id"], item["frame_id"]) == key)
        for col, item in zip(st.columns(3), [("Location", human_label(row["zone"]), f"Frame {selected['frame_id']}"), ("Altitude", f"{row['altitude_m']} m", "Drone telemetry"), ("Timestamp", row["timestamp"], session_display_name(selected["session_id"]))]):
            with col: render(kpi_tile(*item))
        left, right = st.columns(2, gap="large")
        with left: render(f'<div class="sg-panel"><div class="sg-panel-title">Scene Description</div><div class="sg-obj-desc">{human_text(selected["description"])}</div></div>')
        with right:
            st.caption("AI Frame Analysis")
            with st.container(border=True): st.markdown(selected["summary"])
    except Exception as error: st.error(f"Could not load the selected frame: {error}")
