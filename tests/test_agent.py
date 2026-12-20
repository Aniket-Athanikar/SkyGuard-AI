from datetime import datetime
import sys
import types

import pytest

langgraph = types.ModuleType("langgraph")
langgraph_graph = types.ModuleType("langgraph.graph")
langgraph_graph.StateGraph = object
langgraph_graph.START = "START"
langgraph_graph.END = "END"
sys.modules.setdefault("langgraph", langgraph)
sys.modules.setdefault("langgraph.graph", langgraph_graph)

analyzer = types.ModuleType("skyguard.analyzer")
analyzer.analyze_frame = lambda frame: None
sys.modules.setdefault("skyguard.analyzer", analyzer)

import skyguard.agent as agent
from skyguard.database import SkyGuardDatabase
from skyguard.rules import SecurityRuleEngine
from skyguard.schemas import (
    FrameAnalysis,
    FrameInput,
    SessionContext,
    Telemetry,
)


class RecordingDatabase:

    def __init__(self, fail_frame_id=None):
        self.fail_frame_id = fail_frame_id
        self.persisted_frame_ids = []
        self.session_summaries = []

    def save_objects(self, context):
        return None

    def save_frame(self, frame, analysis, context):
        if frame.frame_id == self.fail_frame_id:
            raise RuntimeError("database unavailable")

        self.persisted_frame_ids.append(frame.frame_id)

    def save_alerts(self, alerts):
        return None

    def save_session_summary(self, session_id, summary):
        self.session_summaries.append((session_id, summary))


def make_frames():
    return [
        FrameInput(
            frame_id=frame_id,
            timestamp=datetime(2026, 12, 18, 12, frame_id),
            description=f"Frame {frame_id}",
            telemetry=Telemetry(
                latitude=18.5204,
                longitude=73.8567,
                altitude_m=20,
                zone="main_gate"
            )
        )
        for frame_id in [1, 2]
    ]


def initial_state(frames, database):
    context = SessionContext(session_id="agent-test-session")

    return {
        "frames": frames,
        "current_index": 0,
        "current_frame": None,
        "current_analysis": None,
        "context": context,
        "rule_engine": SecurityRuleEngine(session_id=context.session_id),
        "database": database,
        "analyses": [],
        "alerts": []
    }


def successful_analysis(frame):
    return FrameAnalysis(
        frame_id=frame.frame_id,
        summary=frame.description,
        observations=[]
    )


def process_frames(state):
    while state["current_index"] < len(state["frames"]):
        state.update(agent.analyze_frame_node(state))
        state.update(agent.update_context_node(state))
        state.update(agent.evaluate_rules_node(state))
        state.update(agent.persist_to_mysql_node(state))
        state.update(agent.advance_frame_node(state))


def test_analysis_failure_reports_stage_and_frame(monkeypatch):

    monkeypatch.setattr(
        agent,
        "analyze_frame",
        lambda frame: (_ for _ in ()).throw(RuntimeError("LLM unavailable"))
    )

    with pytest.raises(agent.MonitoringStageError) as error:
        process_frames(initial_state(make_frames(), RecordingDatabase()))

    assert error.value.stage == "frame analysis"
    assert error.value.frame_id == 1
    assert "LLM unavailable" in str(error.value)


def test_persistence_failure_reports_stage_and_preserves_earlier_frame(monkeypatch):

    monkeypatch.setattr(agent, "analyze_frame", successful_analysis)
    database = RecordingDatabase(fail_frame_id=2)

    with pytest.raises(agent.MonitoringStageError) as error:
        process_frames(initial_state(make_frames(), database))

    assert error.value.stage == "MySQL persistence"
    assert error.value.frame_id == 2
    assert database.persisted_frame_ids == [1]


def test_database_connection_is_closed_on_success_and_failure(monkeypatch):

    class Connection:
        def __init__(self):
            self.committed = False
            self.rolled_back = False
            self.closed = False

        def commit(self):
            self.committed = True

        def rollback(self):
            self.rolled_back = True

        def close(self):
            self.closed = True

    connections = []

    def connect(**config):
        connection = Connection()
        connections.append(connection)
        return connection

    monkeypatch.setattr("skyguard.database.mysql.connector.connect", connect)
    database = object.__new__(SkyGuardDatabase)
    database.config = {}

    with database.connection():
        pass

    assert connections[0].committed and connections[0].closed

    with pytest.raises(RuntimeError):
        with database.connection():
            raise RuntimeError("write failed")

    assert connections[1].rolled_back and connections[1].closed


def test_session_summary_is_persisted_for_the_active_session(monkeypatch):

    database = RecordingDatabase()
    state = initial_state(make_frames(), database)
    state["current_frame"] = state["frames"][0]
    state["analyses"] = [successful_analysis(state["current_frame"])]
    monkeypatch.setattr(
        agent,
        "generate_session_summary",
        lambda **kwargs: "Completed session summary."
    )

    result = agent.generate_session_summary_node(state)

    assert result["session_summary"] == "Completed session summary."
    assert database.session_summaries == [
        ("agent-test-session", "Completed session summary.")
    ]
