"""Consistent data-table rendering."""
import pandas as pd
import streamlit as st
from .cards import empty_state
from .html_helpers import FIELD_LABELS, human_label, human_text, session_display_name

def render_table(rows: list[dict], empty_message: str) -> None:
    if not rows:
        empty_state("Nothing to Show", empty_message)
        return
    display_rows = []
    for row in rows:
        display = {FIELD_LABELS.get(key, key): value for key, value in dict(row).items()}
        if "Monitoring Session" in display:
            display["Monitoring Session"] = session_display_name(display["Monitoring Session"])
        for field in ("Location", "Current Location", "Object Type", "Rule", "Severity", "Status"):
            if field in display:
                display[field] = human_label(display[field])
        for field in ("Description", "Last Activity", "Activity"):
            if field in display:
                display[field] = human_text(display[field])
        if "Object" in display:
            display["Object"] = human_label(display["Object"])
        display_rows.append(display)
    st.dataframe(pd.DataFrame(display_rows), width="stretch", hide_index=True)
