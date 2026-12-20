"""Consistent status and severity indicators."""
from .html_helpers import esc, human_label

SEVERITY_ORDER = ["critical", "high", "medium", "low"]

def chip(label, tone: str = "muted", live_dot: bool = False) -> str:
    dot = '<span class="sg-dot sg-dot-live"></span>' if live_dot else ""
    return f'<span class="sg-chip sg-{tone}">{dot}{esc(label)}</span>'

def severity_chip(severity) -> str:
    level = str(severity or "").lower()
    return chip(human_label(level or "unknown"), level if level in SEVERITY_ORDER else "muted")

def status_chip(status) -> str:
    value = str(status or "").lower()
    tone = {"active": "critical", "acknowledged": "accent", "resolved": "ok"}.get(value, "muted")
    return chip(human_label(value or "unknown"), tone)

def severity_class(severity) -> str:
    level = str(severity or "").lower()
    return f"sev-{level}" if level in SEVERITY_ORDER else ""
