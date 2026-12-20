
"""Sidebar navigation and shared application status rail."""

import streamlit as st

from components.badges import chip


NAV_ICONS = {
    "Overview": "◧",
    "Live Monitoring": "◉",
    "Frame Explorer": "▤",
    "Object Tracking": "◈",
    "Alerts Center": "⚑",
}


def render_sidebar() -> str:
    """Render application branding and page navigation."""

    with st.sidebar:
        st.markdown(
            """
            <div class="sg-side-brand-shell">
                <div class="sg-side-brand">
                    <div class="sg-side-logo"><span>◈</span></div>
                    <div>
                        <div class="sg-side-name">SkyGuard <b>AI</b></div>
                        <div class="sg-side-tag">Drone Security Operations</div>
                    </div>
                </div>
            </div>
            <div class="sg-side-divider"></div>
            <div class="sg-side-nav-label">Workspace</div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigation",
            list(NAV_ICONS),
            format_func=lambda name: f"{NAV_ICONS[name]}   {name}",
            label_visibility="collapsed",
        )

        st.markdown(
            """
            <div class="sg-side-footer">
                <span class="sg-side-footer-mark"></span>
                Security Operations Console
            </div>
            """,
            unsafe_allow_html=True,
        )

    return page


def status_rail(current_page, database, result):
    """Display the shared application status bar."""

    analyses = result.get("analyses", []) if isinstance(result, dict) else []
    alerts = result.get("alerts", []) if isinstance(result, dict) else []

    if result:
        run_chip = chip(
            f"RUN LOADED · {len(analyses)} FRAMES · {len(alerts)} ALERTS",
            "accent",
        )
    else:
        run_chip = chip("NO RUN IN THIS BROWSER SESSION", "muted")

    database_chip = chip(
        "MYSQL ONLINE" if database else "MYSQL OFFLINE",
        "ok" if database else "high",
    )

    st.markdown(
        f"""
        <div class="sg-rail">
            <div class="sg-rail-left">
                <div class="sg-brand">SKYGUARD<b>AI</b></div>
                <div class="sg-crumb">{current_page}</div>
            </div>
            <div class="sg-rail-right">
                {run_chip}
                {chip("SIMULATION", "accent", live_dot=True)}
                {database_chip}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
