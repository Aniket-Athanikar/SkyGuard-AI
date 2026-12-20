from datetime import datetime

from skyguard.session_questions import (
    answer_session_question,
    build_session_evidence,
)


class Database:

    def __init__(self):
        self.calls = []

    def get_session_summary(self, session_id):
        self.calls.append(("summary", session_id))
        return f"Summary for {session_id}"

    def search_frames(self, session_id):
        self.calls.append(("frames", session_id))
        return [{
            "session_id": session_id,
            "frame_id": 1,
            "timestamp": datetime(2026, 12, 18, 0, 5),
            "zone": "main_gate",
        }]

    def get_tracked_objects(self, session_id):
        self.calls.append(("objects", session_id))
        return [{
            "object_type": "vehicle",
            "description": "blue Ford F150",
            "entry_count": 2,
        }]

    def get_alerts(self, session_id):
        self.calls.append(("alerts", session_id))
        return [{"severity": "high", "title": "Late-night activity"}]


def test_object_question_uses_session_evidence():

    evidence = build_session_evidence(Database(), "session-one")

    assert "blue Ford F150" in answer_session_question(
        "What objects were detected?", evidence
    )


def test_alert_question_uses_session_evidence():

    evidence = build_session_evidence(Database(), "session-one")

    assert "Late-night activity" in answer_session_question(
        "Was suspicious activity detected?", evidence
    )


def test_evidence_is_retrieved_only_for_selected_session():

    database = Database()
    evidence = build_session_evidence(database, "session-one")

    assert evidence["session_id"] == "session-one"
    assert all(session_id == "session-one" for _, session_id in database.calls)


def test_missing_information_and_provider_failure_use_grounded_fallback():

    empty = {
        "session_id": "empty",
        "summary": None,
        "frames": [],
        "objects": [],
        "alerts": [],
    }
    assert "No persisted monitoring data" in answer_session_question(
        "What happened?", empty
    )

    class FailingLLM:
        def invoke(self, payload):
            raise RuntimeError("provider unavailable")

    evidence = build_session_evidence(Database(), "session-one")
    assert "Vehicles recorded 2" in answer_session_question(
        "How many vehicles entered?", evidence, llm=FailingLLM()
    )
