
"""Shared SkyGuard AI visual system."""

THEME_CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* =========================================================
   1. DESIGN TOKENS
========================================================= */

:root {
    --bg: #0A0F1C;
    --panel: #0F1626;
    --raised: #151F33;
    --line: #1E2A42;
    --line-soft: #172036;

    --text: #E6EDF7;
    --muted: #8A97AD;
    --faint: #5B6880;

    --accent: #38BDF8;
    --critical: #F43F5E;
    --high: #F97316;
    --medium: #F59E0B;
    --low: #60A5FA;
    --ok: #10B981;

    --mono: 'JetBrains Mono', monospace;
}

/* =========================================================
   2. GLOBAL APPLICATION
========================================================= */

.stApp {
    background:
        radial-gradient(
            1100px 480px at 90% -12%,
            rgba(56,189,248,.07),
            transparent 60%
        ),
        var(--bg);
    color: var(--text);
    font-family: Inter, system-ui, sans-serif;
}

header[data-testid="stHeader"] {
    background: transparent;
}

#MainMenu,
footer {
    visibility: hidden;
}

.block-container {
    max-width: 1500px;
    padding-top: 1.2rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4, p, label {
    color: var(--text);
}

/* =========================================================
   3. SIDEBAR
========================================================= */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #0B1323 0%,
        #090F1B 100%
    );
    border-right: 1px solid #20304A;
}

/* Hide Streamlit's automatic multipage navigation.
   Keep the custom navigation rendered by sidebar.py. */

[data-testid="stSidebarNav"] {
    display: none !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding: 14px 10px 16px;
    min-width: 240px;
}

/* Custom navigation */

[data-testid="stSidebar"] div[role="radiogroup"] {
    gap: 5px;
}

[data-testid="stSidebar"] div[role="radiogroup"] > label {
    position: relative;
    width: 100%;
    min-height: 44px;
    padding: 11px 13px;
    border-radius: 9px;
    border: 1px solid transparent;
    transition: background .16s ease, border-color .16s ease;
}

[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
    background: rgba(21,31,51,.92);
    border-color: rgba(56,189,248,.15);
}

[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(
        90deg,
        rgba(56,189,248,.16),
        rgba(56,189,248,.055)
    );
    border-color: rgba(56,189,248,.30);
    box-shadow: inset 3px 0 0 var(--accent);
}

[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {
    display: none;
}

[data-testid="stSidebar"] div[role="radiogroup"] p {
    color: #B6C3D6;
    font-weight: 500;
    font-size: .9rem;
    letter-spacing: .005em;
}

[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {
    color: #F0F8FF;
    font-weight: 600;
}

/* Sidebar branding */

.sg-side-brand-shell {
    margin: 4px 4px 16px;
    padding: 14px 12px 13px;
    background: linear-gradient(
        135deg,
        rgba(19,35,57,.92),
        rgba(12,20,35,.7)
    );
    border: 1px solid rgba(75,106,145,.34);
    border-radius: 12px;
}

.sg-side-brand {
    display: flex;
    align-items: center;
    gap: 11px;
}

.sg-side-logo {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    background: #102B45;
    border: 1px solid rgba(56,189,248,.48);
    box-shadow: inset 0 0 18px rgba(56,189,248,.11);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #7DD3FC;
    font-size: 1.05rem;
}

.sg-side-name {
    font-weight: 700;
    font-size: 1.03rem;
    letter-spacing: .01em;
    color: #F2F7FD;
}

.sg-side-name b {
    color: var(--accent);
}

.sg-side-tag {
    color: #8495AE;
    font-size: .69rem;
    font-weight: 500;
    letter-spacing: .045em;
    text-transform: uppercase;
    margin-top: 3px;
}

.sg-side-divider {
    height: 1px;
    margin: 0 4px 12px;
    background: linear-gradient(
        90deg,
        transparent,
        var(--line),
        transparent
    );
}

.sg-side-nav-label {
    margin: 0 14px 7px;
    color: #6F819B;
    font-size: .66rem;
    font-weight: 700;
    letter-spacing: .12em;
    text-transform: uppercase;
}

.sg-side-footer {
    position: fixed;
    bottom: 18px;
    left: 18px;
    right: 18px;
    color: #687A93;
    font-size: .7rem;
    font-weight: 500;
    letter-spacing: .025em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.sg-side-footer-mark {
    display: inline-block;
    width: 6px;
    height: 6px;
    margin: 0 7px 1px 1px;
    border-radius: 50%;
    background: #38BDF8;
    box-shadow: 0 0 8px rgba(56,189,248,.7);
}

/* =========================================================
   4. INPUTS AND DROPDOWNS
========================================================= */

[data-testid="stWidgetLabel"] p {
    color: var(--muted);
    font-size: .78rem;
    font-weight: 500;
}

.stTextInput input,
.stDateInput input,
.stTextArea textarea,
[data-baseweb="select"] > div {
    min-height: 42px;
    background: var(--panel) !important;
    border: 1px solid var(--line) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
}

[data-baseweb="select"] * {
    color: var(--text) !important;
}

[data-baseweb="select"] > div:hover,
[data-baseweb="select"] > div:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 1px rgba(56,189,248,.3);
}

[data-baseweb="popover"],
[role="listbox"] {
    background: var(--panel) !important;
    border-color: var(--line) !important;
}

[role="option"]:hover,
[role="option"][aria-selected="true"] {
    background: rgba(56,189,248,.12) !important;
}

/* =========================================================
   5. BUTTONS
========================================================= */

.stButton > button {
    min-height: 38px;
    padding: .5rem 1.1rem;
    border-radius: 8px;
    background: var(--raised);
    color: var(--text);
    border: 1px solid var(--line);
    font-weight: 600;
}

.stButton > button:hover {
    border-color: var(--accent);
    color: var(--accent);
}

.stButton > button[kind="primary"] {
    background: linear-gradient(
        180deg,
        #38BDF8,
        #0EA5E9
    );
    color: #04111F;
    border: 0;
}

/* =========================================================
   6. DATA TABLES
========================================================= */

[data-testid="stDataFrame"] {
    border: 1px solid var(--line);
    border-radius: 10px;
}

[data-testid="stDataFrame"] [role="columnheader"] {
    background: #111B2D !important;
    color: #AFC0D8 !important;
    font-size: .75rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: .045em;
}

[data-testid="stDataFrame"] [role="gridcell"] {
    color: var(--text) !important;
    border-color: var(--line-soft) !important;
}

[data-testid="stDataFrame"] [role="row"]:hover [role="gridcell"] {
    background: rgba(56,189,248,.045) !important;
}

/* =========================================================
   7. GENERAL PANELS
========================================================= */

[data-testid="stExpander"],
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--panel);
    border-color: var(--line);
    border-radius: 12px;
}

.sg-rail,
.sg-panel,
.sg-kpi,
.sg-alert,
.sg-obj {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 12px;
}

.sg-rail {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px 18px;
    padding: 10px 16px;
    margin-bottom: 22px;
}

.sg-brand,
.sg-title {
    color: var(--text);
    font-weight: 700;
}

.sg-brand {
    letter-spacing: .12em;
    font-size: .86rem;
}

.sg-brand b {
    color: var(--accent);
}

.sg-crumb,
.sg-sub,
.sg-label {
    color: var(--muted);
}

.sg-crumb {
    border-left: 1px solid var(--line);
    padding-left: 14px;
    font-size: .84rem;
}

.sg-pagehead {
    margin: 2px 0 20px;
}

.sg-title {
    font-size: 1.85rem;
    letter-spacing: -.02em;
}

.sg-sub {
    font-size: .95rem;
    margin-top: 4px;
}

.sg-section {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin: 26px 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--line-soft);
}

.sg-section-title {
    color: var(--text);
    font-weight: 600;
    font-size: 1.05rem;
}

.sg-section-meta {
    color: var(--muted);
    font-size: .82rem;
}

/* =========================================================
   8. STATUS AND SEVERITY BADGES
========================================================= */

.sg-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: 999px;
    border: 1px solid var(--line);
    background: var(--raised);
    font-family: var(--mono);
    font-size: .7rem;
    font-weight: 600;
    letter-spacing: .04em;
    white-space: nowrap;
}

.sg-critical {
    color: #FDA4AF;
    background: rgba(244,63,94,.13);
    border-color: rgba(244,63,94,.4);
}

.sg-high {
    color: #FDBA74;
    background: rgba(249,115,22,.13);
    border-color: rgba(249,115,22,.4);
}

.sg-medium {
    color: #FCD34D;
    background: rgba(245,158,11,.13);
    border-color: rgba(245,158,11,.4);
}

.sg-low {
    color: #93C5FD;
    background: rgba(96,165,250,.13);
    border-color: rgba(96,165,250,.4);
}

.sg-ok {
    color: #6EE7B7;
    background: rgba(16,185,129,.12);
    border-color: rgba(16,185,129,.38);
}

.sg-accent {
    color: #7DD3FC;
    background: rgba(56,189,248,.12);
    border-color: rgba(56,189,248,.38);
}

.sg-muted {
    color: var(--muted);
}

.sg-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: currentColor;
    display: inline-block;
}

.sg-dot-live {
    animation: sg-pulse 2s ease-in-out infinite;
}

@keyframes sg-pulse {
    50% {
        opacity: .35;
    }
}

/* =========================================================
   9. KPI CARDS
========================================================= */

.sg-kpi {
    padding: 15px 18px 14px;
    border-left-width: 3px;
}

.sg-edge-accent { border-left-color: var(--accent); }
.sg-edge-critical { border-left-color: var(--critical); }
.sg-edge-high { border-left-color: var(--high); }
.sg-edge-medium { border-left-color: var(--medium); }
.sg-edge-low { border-left-color: var(--low); }
.sg-edge-ok { border-left-color: var(--ok); }

.sg-kpi-value {
    font-family: var(--mono);
    font-size: 2rem;
    font-weight: 600;
    margin-top: 4px;
}

.sg-kpi-sub {
    color: var(--faint);
    font-size: .78rem;
    margin-top: 2px;
}

/* =========================================================
   10. CONTENT PANELS
========================================================= */

.sg-panel {
    padding: 16px 20px;
}

.sg-panel-title {
    font-weight: 600;
    margin-bottom: 10px;
}

.sg-kv {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 8px 0;
    border-bottom: 1px solid var(--line-soft);
}

.sg-kv span:first-child {
    color: var(--muted);
}

.sg-kv span:last-child {
    font-family: var(--mono);
    font-size: .85rem;
}

.sg-empty {
    border: 1px dashed var(--line);
    border-radius: 12px;
    padding: 18px 20px;
    color: var(--muted);
    background: rgba(15,22,38,.5);
}

.sg-empty b {
    color: var(--text);
}

.sg-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
}

/* =========================================================
   11. SECURITY POSTURE
========================================================= */

.sg-posture {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    border-radius: 14px;
    padding: 18px 22px;
    margin-bottom: 18px;
    background: var(--panel);
    border: 1px solid var(--line);
    border-left-width: 5px;
}

.sg-posture-state {
    font-size: 1.5rem;
    font-weight: 700;
}

.sg-posture-msg {
    color: var(--muted);
    font-size: .9rem;
}

.sg-posture-critical { border-left-color: var(--critical); }
.sg-posture-high { border-left-color: var(--high); }
.sg-posture-medium { border-left-color: var(--medium); }
.sg-posture-low { border-left-color: var(--low); }
.sg-posture-ok { border-left-color: var(--ok); }

/* =========================================================
   12. AGENT PIPELINE
========================================================= */

.sg-pipeline {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 16px;
}

.sg-stage {
    background: var(--panel);
    border: 1px solid var(--line);
    border-top: 3px solid var(--accent);
    border-radius: 12px;
    padding: 14px 16px;
}

.sg-stage.done {
    border-top-color: var(--ok);
}

.sg-stage-name {
    font-weight: 600;
    margin: 8px 0 2px;
}

.sg-stage-role {
    color: var(--muted);
    font-size: .8rem;
}

.sg-stage-stat,
.sg-meta-value {
    font-family: var(--mono);
    font-size: .85rem;
    margin-top: 8px;
}

/* =========================================================
   13. ALERT CARDS
========================================================= */

.sg-alert {
    border-left: 4px solid var(--faint);
    padding: 18px 20px;
    margin-top: 14px;
}

.sg-alert.sev-critical { border-left-color: var(--critical); }
.sg-alert.sev-high { border-left-color: var(--high); }
.sg-alert.sev-medium { border-left-color: var(--medium); }
.sg-alert.sev-low { border-left-color: var(--low); }

.sg-alert-top {
    display: flex;
    justify-content: space-between;
    gap: 14px;
    flex-wrap: wrap;
}

.sg-alert-title {
    font-size: 1.08rem;
    font-weight: 600;
}

.sg-alert-sub,
.sg-mini-sub {
    color: var(--muted);
    font-size: .84rem;
    font-family: var(--mono);
}

.sg-alert-desc {
    background: #0B1220;
    border: 1px solid var(--line-soft);
    border-radius: 8px;
    line-height: 1.6;
    margin: 14px 0;
    padding: 12px 14px;
}

.sg-meta {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 14px;
}

.sg-mini {
    background: var(--raised);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 10px;
}

.sg-mini-title {
    font-weight: 600;
    margin: 6px 0 2px;
}

/* =========================================================
   14. OBJECT TRACKING
========================================================= */

.sg-obj {
    padding: 18px 20px;
    margin-top: 14px;
}

.sg-obj-head {
    display: flex;
    gap: 12px;
    align-items: center;
}

.sg-obj-icon {
    width: 40px;
    height: 40px;
    border-radius: 10px;
    background: rgba(56,189,248,.1);
    border: 1px solid rgba(56,189,248,.3);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.2rem;
}

.sg-obj-type {
    font-size: 1.05rem;
    font-weight: 600;
    text-transform: capitalize;
}

.sg-obj-id {
    font-family: var(--mono);
    color: var(--faint);
    font-size: .75rem;
}

.sg-obj-desc {
    color: #C3CDDD;
    font-size: .9rem;
    margin: 12px 0;
    line-height: 1.5;
}

.sg-stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-bottom: 14px;
}

.sg-stat {
    background: #0B1220;
    border: 1px solid var(--line-soft);
    border-radius: 8px;
    padding: 8px 12px;
}

.sg-stat-value {
    font-family: var(--mono);
    font-size: 1.3rem;
    font-weight: 600;
}

/* =========================================================
   15. ACTIVITY TIMELINE
========================================================= */

.sg-timeline {
    margin-top: 14px;
    border-left: 1px solid var(--line);
    padding-left: 14px;
}

.sg-tl-item {
    position: relative;
    margin-bottom: 10px;
}

.sg-tl-item:before {
    content: '';
    position: absolute;
    left: -19px;
    top: 5px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 0 3px var(--panel);
}

.sg-tl-act {
    font-size: .87rem;
}

.sg-tl-meta {
    color: var(--faint);
    font-size: .74rem;
    font-family: var(--mono);
}

/* =========================================================
   16. FRAME INDICATORS
========================================================= */

.sg-frame {
    display: inline-flex;
    flex-direction: column;
    padding: 5px 10px;
    border-radius: 8px;
    border: 1px solid var(--line);
    background: var(--panel);
    font-family: var(--mono);
    margin: 0 6px 6px 0;
}

.sg-frame-on {
    border-color: var(--accent);
    background: rgba(56,189,248,.12);
}

.sg-frame i {
    color: var(--faint);
    font-size: .66rem;
}

/* =========================================================
   17. ELEVATED COMMAND-CENTER SURFACES
========================================================= */

.block-container {
    padding-left: 2.15rem;
    padding-right: 2.15rem;
}

.sg-rail {
    position: relative;
    overflow: hidden;
    background: linear-gradient(100deg, rgba(15, 28, 47, .96), rgba(12, 20, 35, .92));
    border-color: rgba(72, 105, 146, .38);
    box-shadow: 0 12px 30px rgba(0, 0, 0, .15);
}

.sg-rail:before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    width: 118px;
    height: 1px;
    background: linear-gradient(90deg, var(--accent), transparent);
}

.sg-pagehead {
    position: relative;
    padding: 18px 0 22px;
    margin-bottom: 8px;
}

.sg-pagehead:after {
    content: '';
    position: absolute;
    left: 0;
    bottom: 0;
    width: 100%;
    height: 1px;
    background: linear-gradient(90deg, rgba(56, 189, 248, .42), var(--line-soft) 38%, transparent 75%);
}

.sg-pagehead-eyebrow {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 9px;
    color: #8BD8F7;
    font-family: var(--mono);
    font-size: .67rem;
    font-weight: 600;
    letter-spacing: .12em;
    text-transform: uppercase;
}

.sg-pagehead-eyebrow span {
    width: 18px;
    height: 1px;
    background: var(--accent);
    box-shadow: 0 0 8px rgba(56, 189, 248, .75);
}

.sg-title {
    font-size: clamp(1.9rem, 2.8vw, 2.45rem);
    letter-spacing: -.04em;
}

.sg-sub { max-width: 62ch; line-height: 1.55; }

.sg-section { margin-top: 32px; border-bottom-color: rgba(54, 76, 107, .52); }

.sg-section-title:before {
    content: '';
    display: inline-block;
    width: 4px;
    height: 14px;
    margin-right: 9px;
    border-radius: 8px;
    background: var(--accent);
    vertical-align: -1px;
}

.sg-kpi,
.sg-panel,
.sg-alert,
.sg-obj,
.sg-stage,
.sg-mini {
    box-shadow: 0 10px 24px rgba(0, 0, 0, .10);
    transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
}

.sg-kpi:hover,
.sg-panel:hover,
.sg-stage:hover,
.sg-mini:hover {
    transform: translateY(-2px);
    border-color: rgba(56, 189, 248, .34);
    box-shadow: 0 16px 34px rgba(0, 0, 0, .18);
}

.sg-kpi {
    min-height: 128px;
    position: relative;
    overflow: hidden;
    background: linear-gradient(145deg, rgba(22, 35, 57, .98), rgba(14, 23, 39, .98));
    border-left-width: 4px;
}

.sg-kpi:after {
    content: '';
    position: absolute;
    right: -20px;
    bottom: -33px;
    width: 92px;
    height: 92px;
    border: 1px solid rgba(56, 189, 248, .14);
    border-radius: 50%;
}

.sg-kpi-top { display: flex; align-items: center; justify-content: space-between; }
.sg-kpi-orb { width: 8px; height: 8px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 14px rgba(56, 189, 248, .75); }
.sg-edge-critical .sg-kpi-orb { background: var(--critical); box-shadow: 0 0 14px rgba(244, 63, 94, .7); }
.sg-edge-high .sg-kpi-orb { background: var(--high); box-shadow: 0 0 14px rgba(249, 115, 22, .7); }
.sg-edge-ok .sg-kpi-orb { background: var(--ok); box-shadow: 0 0 14px rgba(16, 185, 129, .7); }
.sg-kpi-value { font-size: 2.15rem; letter-spacing: -.055em; }
.sg-kpi-sub { position: relative; z-index: 1; margin-top: 4px; }

.sg-panel { background: linear-gradient(145deg, rgba(16, 27, 46, .98), rgba(12, 20, 34, .98)); }
.sg-panel-title { color: #F0F6FC; font-size: .83rem; letter-spacing: .055em; text-transform: uppercase; }
.sg-kv { padding: 10px 0; }

.sg-posture {
    overflow: hidden;
    position: relative;
    box-shadow: 0 14px 30px rgba(0, 0, 0, .14);
}

.sg-posture:after {
    content: '';
    position: absolute;
    right: 25px;
    top: -43px;
    width: 115px;
    height: 115px;
    border: 1px solid rgba(255,255,255,.06);
    border-radius: 50%;
}

.sg-alert { background: linear-gradient(125deg, rgba(18, 30, 49, .99), rgba(13, 22, 37, .99)); }
.sg-alert:hover,.sg-obj:hover { border-color: rgba(106, 160, 207, .40); box-shadow: 0 16px 35px rgba(0, 0, 0, .18); }
.sg-alert-desc { background: rgba(5, 12, 23, .56); border-color: rgba(56, 86, 120, .38); }
.sg-obj { background: linear-gradient(140deg, rgba(17, 29, 48, .98), rgba(12, 20, 34, .98)); }
.sg-obj-icon { box-shadow: inset 0 0 18px rgba(56, 189, 248, .10), 0 0 0 4px rgba(56, 189, 248, .035); }
.sg-stat { background: rgba(6, 14, 26, .48); }

[data-testid="stDataFrame"] { background: rgba(12, 21, 36, .92); box-shadow: 0 14px 28px rgba(0, 0, 0, .14); }
[data-testid="stDataFrame"] [role="gridcell"] { min-height: 42px; }

/* =========================================================
   18. RESPONSIVE LAYOUT
========================================================= */

@media (max-width: 700px) {

    .block-container { padding-left: 1rem; padding-right: 1rem; }

    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        min-width: 0;
        padding: 10px 8px;
    }

    .sg-side-brand-shell {
        margin: 2px 2px 12px;
    }

    .sg-side-footer {
        position: static;
        margin: 20px 10px 0;
    }

    .sg-stats {
        grid-template-columns: 1fr;
    }

}

</style>
"""
