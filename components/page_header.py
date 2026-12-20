"""Shared page and section headings."""
from .cards import render
from .html_helpers import esc

def page_header(title: str, description: str) -> None:
    render(
        '<div class="sg-pagehead">'
        '<div class="sg-pagehead-eyebrow"><span></span>Security Operations Center</div>'
        f'<div class="sg-title">{esc(title)}</div>'
        f'<div class="sg-sub">{esc(description)}</div>'
        '</div>'
    )

def section_title(title: str, meta: str = "") -> None:
    render(f'<div class="sg-section"><div class="sg-section-title">{esc(title)}</div><div class="sg-section-meta">{esc(meta, "")}</div></div>')
