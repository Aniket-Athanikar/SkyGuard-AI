"""Reusable dashboard cards and information panels."""
import streamlit as st
from .html_helpers import esc

def render(markup: str) -> None:
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)

def kpi_tile(label, value, sub: str = "", tone: str = "accent") -> str:
    return (
        f'<div class="sg-kpi sg-edge-{tone}">'
        '<div class="sg-kpi-top">'
        f'<div class="sg-label">{esc(label)}</div>'
        '<span class="sg-kpi-orb"></span>'
        '</div>'
        f'<div class="sg-kpi-value">{esc(value)}</div>'
        f'<div class="sg-kpi-sub">{esc(sub, "&nbsp;")}</div>'
        '</div>'
    )

def empty_state(title: str, message: str) -> None:
    render(f'<div class="sg-empty"><b>{esc(title)}</b><br>{esc(message)}</div>')

def panel(title: str, body: str) -> None:
    render(f'<div class="sg-panel"><div class="sg-panel-title">{esc(title)}</div>{body}</div>')
