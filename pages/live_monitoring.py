"""Live Monitoring page."""
import streamlit as st
from components.badges import chip
from components.cards import empty_state, kpi_tile, render
from components.page_header import page_header, section_title
from skyguard.agent import run_monitoring

def render_page(frames, zones, result):
    page_header("Live Drone Monitoring", "Run the complete Agentic AI workflow across simulated drone frames.")
    if st.session_state.pop("run_notice", False): st.success("Monitoring session completed successfully.")
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        render(f'<div class="sg-panel"><div class="sg-panel-title">Monitoring Configuration</div><div class="sg-kv"><span>Frames Available</span><span>{len(frames)}</span></div><div class="sg-kv"><span>Locations Monitored</span><span>{len(zones)}</span></div><div class="sg-kv"><span>Processing Engine</span><span>LangGraph Agent</span></div><div class="sg-kv"><span>Storage</span><span>MySQL</span></div></div>')
        if st.button("Start Complete Monitoring", type="primary", width="stretch"):
            with st.spinner("SkyGuard AI is processing all frames..."):
                try:
                    st.session_state.monitoring_result = run_monitoring(frames)
                    st.session_state.run_notice = True
                    st.rerun()
                except Exception as error: st.error(f"Monitoring stopped before completion. Details: {error}")
    with right:
        section_title("Session Results", "Current Browser Session")
        if result:
            analyses, alerts, objects = result["analyses"], result["alerts"], result["context"].objects
            for col, item in zip(st.columns(3), [("Processed Frames", len(analyses), "", "ok"), ("Tracked Objects", len(objects), "", "accent"), ("Generated Alerts", len(alerts), "", "high" if alerts else "ok")]):
                with col: render(kpi_tile(*item))
        else: empty_state("No Current-Session Results", "Start monitoring to process the demo frames.")
    section_title("Agent Pipeline", "Completed" if result else "Waiting for a Run")
    stages = [("Frame Input", "Simulator", f"{len(frames)} frames"), ("AI Analyzer", "Object and activity extraction", f"{len(result['analyses']) if result else 0} analyses"), ("Context Engine", "Cross-frame tracking", f"{len(result['context'].objects) if result else 0} objects"), ("Security Rules", "Alert generation", f"{len(result['alerts']) if result else 0} alerts"), ("MySQL Storage", "Persistence", "Stored" if result else "Awaiting run")]
    render('<div class="sg-pipeline">' + ''.join(f'<div class="sg-stage {"done" if result else ""}">{chip("Complete" if result else "Idle", "ok" if result else "muted")}<div class="sg-stage-name">{name}</div><div class="sg-stage-role">{role}</div><div class="sg-stage-stat">{stat}</div></div>' for name, role, stat in stages) + '</div>')
