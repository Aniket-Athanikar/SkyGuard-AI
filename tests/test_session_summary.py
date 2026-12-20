from datetime import datetime

from skyguard.schemas import FrameAnalysis, SessionContext
from skyguard.session_summary import generate_session_summary


def make_analysis():
    return [FrameAnalysis(
        frame_id=1,
        summary="A blue vehicle entered the main gate.",
        observations=[]
    )]


def test_session_summary_uses_ai_result():

    class Summarizer:
        def invoke(self, payload):
            return "AI summary for this session."

    summary = generate_session_summary(
        SessionContext(session_id="summary-one"),
        make_analysis(),
        [],
        summarizer=Summarizer()
    )

    assert summary == "AI summary for this session."


def test_empty_session_summary_is_graceful():

    assert generate_session_summary(
        SessionContext(session_id="empty-session"), [], []
    ) == "No frames were processed in this monitoring session."


def test_ai_failure_uses_grounded_fallback_and_keeps_sessions_separate():

    class FailingSummarizer:
        def invoke(self, payload):
            raise RuntimeError("provider unavailable")

    first = generate_session_summary(
        SessionContext(session_id="summary-one"),
        make_analysis(),
        [],
        summarizer=FailingSummarizer()
    )
    second = generate_session_summary(
        SessionContext(session_id="summary-two"), [], [],
        summarizer=FailingSummarizer()
    )

    assert "Processed 1 frames" in first
    assert second == "No frames were processed in this monitoring session."
