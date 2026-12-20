from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from skyguard.schemas import (
    FrameInput,
    FrameAnalysis,
    SessionContext,
    SecurityAlert
)

from skyguard.analyzer import analyze_frame
from skyguard.context_engine import update_context
from skyguard.rules import SecurityRuleEngine
from skyguard.database import SkyGuardDatabase
from skyguard.session_summary import generate_session_summary


class MonitoringStageError(RuntimeError):
    """Identifies the frame and workflow stage that failed."""

    def __init__(self, stage, frame_id, cause):
        self.stage = stage
        self.frame_id = frame_id
        self.cause = cause
        super().__init__(
            f"Frame {frame_id} failed during {stage}: {cause}"
        )


def raise_stage_error(stage, frame, error):
    if isinstance(error, MonitoringStageError):
        raise error

    raise MonitoringStageError(stage, frame.frame_id, error) from error


class SkyGuardState(TypedDict):

    # Complete simulated monitoring session
    frames: list[FrameInput]

    # Current processing position
    current_index: int

    # Current frame and its AI analysis
    current_frame: FrameInput | None
    current_analysis: FrameAnalysis | None

    # Shared session memory
    context: SessionContext

    # Security rule engine instance
    rule_engine: SecurityRuleEngine

    # MySQL database instance
    database: SkyGuardDatabase

    # Results
    analyses: list[FrameAnalysis]
    alerts: list[SecurityAlert]

    session_summary: str | None


def analyze_frame_node(state: SkyGuardState):

    frame = state["frames"][state["current_index"]]

    print(f"Analyzing frame {frame.frame_id}...")

    try:
        analysis = analyze_frame(frame)
    except Exception as error:
        raise_stage_error("frame analysis", frame, error)

    return {
        "current_frame": frame,
        "current_analysis": analysis,
        "analyses": state["analyses"] + [analysis]
    }

def update_context_node(state: SkyGuardState):

    print("Updating session context...")

    frame = state["current_frame"]

    try:
        context = update_context(
            context=state["context"],
            frame=frame,
            analysis=state["current_analysis"]
        )
    except Exception as error:
        raise_stage_error("context update", frame, error)

    return {
        "context": context
    }


def evaluate_rules_node(state: SkyGuardState):

    print("Evaluating security rules...")

    engine = state["rule_engine"]

    frame = state["current_frame"]

    try:
        new_alerts = engine.evaluate(
            frame=frame,
            analysis=state["current_analysis"],
            context=state["context"]
        )
    except Exception as error:
        raise_stage_error("rule evaluation", frame, error)

    if new_alerts:
        for alert in new_alerts:
            print(f"ALERT: {alert.title}")

    return {
        "alerts": engine.get_all_alerts()
    }

def persist_to_mysql_node(state: SkyGuardState):

    print("Saving monitoring results to MySQL...")

    database = state["database"]

    frame = state["current_frame"]
    analysis = state["current_analysis"]
    context = state["context"]
    alerts = state["alerts"]

    try:
        # Save tracked objects first because frame_objects
        # and alerts may reference tracked objects.
        database.save_objects(context)

        # Save the current frame and its AI analysis.
        database.save_frame(
            frame=frame,
            analysis=analysis,
            context=context
        )

        # Save security alerts.
        database.save_alerts(alerts)
    except Exception as error:
        raise_stage_error("MySQL persistence", frame, error)

    print("Monitoring results saved successfully.")

    return {}

def advance_frame_node(state: SkyGuardState):

    return {
        "current_index": state["current_index"] + 1
    }


def generate_session_summary_node(state: SkyGuardState):

    frame = state["current_frame"]

    try:
        summary = generate_session_summary(
            context=state["context"],
            analyses=state["analyses"],
            alerts=state["alerts"]
        )
        state["database"].save_session_summary(
            state["context"].session_id,
            summary
        )
    except Exception as error:
        raise_stage_error("session summary", frame, error)

    return {"session_summary": summary}

def should_continue(state: SkyGuardState):

    if state["current_index"] < len(state["frames"]):
        return "continue"

    return "finish"

def build_skyguard_graph():

    workflow = StateGraph(SkyGuardState)

    # Register nodes
    workflow.add_node(
        "analyze_frame",
        analyze_frame_node
    )

    workflow.add_node(
        "update_context",
        update_context_node
    )

    workflow.add_node(
        "evaluate_rules",
        evaluate_rules_node
    )

    workflow.add_node(
        "persist_to_mysql",
        persist_to_mysql_node
    )

    workflow.add_node(
        "advance_frame",
        advance_frame_node
    )

    workflow.add_node(
        "generate_session_summary",
        generate_session_summary_node
    )

    # Define execution order
    workflow.add_edge(
        START,
        "analyze_frame"
    )

    workflow.add_edge(
        "analyze_frame",
        "update_context"
    )

    workflow.add_edge(
        "update_context",
        "evaluate_rules"
    )

    workflow.add_edge(
        "evaluate_rules",
        "persist_to_mysql"
    )

    workflow.add_edge(
        "persist_to_mysql",
        "advance_frame"
    )

    # Decide whether to process another frame
    workflow.add_conditional_edges(
        "advance_frame",
        should_continue,
        {
            "continue": "analyze_frame",
            "finish": "generate_session_summary"
        }
    )

    workflow.add_edge("generate_session_summary", END)
    

    return workflow.compile()


def run_monitoring(frames: list[FrameInput]):

    if not frames:
        raise ValueError(
            "No frames supplied for monitoring."
        )

    graph = build_skyguard_graph()
    database = SkyGuardDatabase()
    context = SessionContext()

    initial_state: SkyGuardState = {
        "frames": frames,
        "current_index": 0,
        "current_frame": None,
        "current_analysis": None,
        "context": context,
        "rule_engine": SecurityRuleEngine(
            session_id=context.session_id
        ),
        "database": database,
        "analyses": [],
        "alerts": []
        ,"session_summary": None
    }

    result = graph.invoke(initial_state)

    return result
