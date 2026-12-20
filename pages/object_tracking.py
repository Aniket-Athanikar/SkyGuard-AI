"""Tracked-object intelligence page."""

import streamlit as st

from components.cards import empty_state, render
from components.dropdowns import session_selector
from components.html_helpers import esc, format_activity_history, human_label, human_text
from components.page_header import page_header, section_title
from components.tables import render_table


def _timeline_markup(history: list[dict]) -> str:
    """Build optional observation history separately from object-card HTML."""

    timeline_items = []
    for event in history[-4:]:
        timeline_items.append(
            (
                '<div class="sg-tl-item">'
                '<div class="sg-tl-act">{activity}</div>'
                '<div class="sg-tl-meta">Frame {frame} · {location} · {timestamp}</div>'
                '</div>'
            ).format(
                activity=esc(event["Activity"]),
                frame=esc(event["Frame"]),
                location=esc(event["Location"]),
                timestamp=esc(event["Timestamp"]),
            )
        )

    if not timeline_items:
        return ""

    return '<div class="sg-timeline">{items}</div>'.format(
        items="".join(timeline_items)
    )


def _object_card_markup(obj: dict, icon: str, kind: str, timeline_markup: str) -> str:
    """Render an object card using already prepared optional markup."""

    return (
        '<div class="sg-obj">'
        '<div class="sg-obj-head">'
        '<div class="sg-obj-icon">{icon}</div>'
        '<div><div class="sg-obj-type">{object_type}</div>'
        '<div class="sg-obj-id">{object_id}</div></div>'
        '</div>'
        '<div class="sg-obj-desc">{description}</div>'
        '<div class="sg-stats">'
        '<div class="sg-stat"><div class="sg-label">Observations</div>'
        '<div class="sg-stat-value">{observations}</div></div>'
        '<div class="sg-stat"><div class="sg-label">Entries</div>'
        '<div class="sg-stat-value">{entries}</div></div>'
        '<div class="sg-stat"><div class="sg-label">Exits</div>'
        '<div class="sg-stat-value">{exits}</div></div>'
        '</div>'
        '<div class="sg-meta">'
        '<div><div class="sg-label">Current Location</div>'
        '<div class="sg-meta-value">{location}</div></div>'
        '<div><div class="sg-label">Last Activity</div>'
        '<div class="sg-meta-value">{activity}</div></div>'
        '</div>{timeline}</div>'
    ).format(
        icon=icon,
        object_type=esc(human_label(kind)),
        object_id=esc(human_label(obj.get("object_id"))),
        description=esc(human_text(obj.get("description"))),
        observations=esc(obj.get("observation_count"), "0"),
        entries=esc(obj.get("entry_count"), "0"),
        exits=esc(obj.get("exit_count"), "0"),
        location=esc(human_label(obj.get("current_zone"), "Unknown")),
        activity=esc(human_text(obj.get("last_activity"), "Unknown")),
        timeline=timeline_markup,
    )


def render_page(database, database_error):
    """Display persisted tracked objects for the selected monitoring session."""

    page_header(
        "Object Intelligence",
        "Review objects identified and tracked across multiple frames.",
    )

    if not database:
        st.error(f"MySQL monitoring history is unavailable. {database_error or ''}")
        return

    session_id = session_selector(database, "object_session")
    try:
        objects = database.get_tracked_objects(session_id)
    except Exception as error:
        st.error(f"Could not load tracked objects: {error}")
        objects = []

    if not objects:
        empty_state(
            "No Tracked Objects",
            "Run monitoring or choose a monitoring run with stored activity.",
        )
        return

    section_title("Tracked Objects", f"{len(objects)} Object(s)")
    columns = st.columns(2, gap="large")

    for index, obj in enumerate(objects):
        with columns[index % 2]:
            kind = str(obj.get("object_type", "other") or "other")
            icon = (
                "👤" if kind == "person"
                else "🚗" if kind in ("vehicle", "car", "truck")
                else "◈"
            )
            history = format_activity_history(obj.get("activities"))
            timeline = _timeline_markup(history)

            render(_object_card_markup(obj, icon, kind, timeline))

            with st.expander("Observation History"):
                st.caption(
                    "First Seen: {first_seen} · Last Seen: {last_seen}".format(
                        first_seen=obj.get("first_seen", "Unknown"),
                        last_seen=obj.get("last_seen", "Unknown"),
                    )
                )
                render_table(history, "No activity events were stored for this object.")
