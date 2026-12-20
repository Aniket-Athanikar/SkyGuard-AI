from skyguard.context_engine import update_context
from skyguard.rules import SecurityRuleEngine
from skyguard.schemas import (
    FrameAnalysis,
    ObjectObservation,
    SessionContext,
)
from skyguard.simulator import load_demo_frames


def test_separate_sessions_use_distinct_object_and_alert_ids():

    frame = load_demo_frames()[0]
    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary="Vehicle at main gate",
        observations=[
            ObjectObservation(
                object_type="vehicle",
                description="blue Ford F150",
                color="blue",
                make_model="Ford F150",
                location="main_gate",
                activity="entering",
                confidence=0.95,
            )
        ],
    )

    first_context = SessionContext(session_id="session-one")
    second_context = SessionContext(session_id="session-two")

    update_context(first_context, frame, analysis)
    update_context(second_context, frame, analysis)

    first_engine = SecurityRuleEngine(session_id=first_context.session_id)
    second_engine = SecurityRuleEngine(session_id=second_context.session_id)
    high_altitude_frame = frame.model_copy(
        update={
            "telemetry": frame.telemetry.model_copy(
                update={"altitude_m": 35}
            )
        }
    )

    first_alert = first_engine.check_altitude(high_altitude_frame)[0]
    second_alert = second_engine.check_altitude(high_altitude_frame)[0]

    first_object_id = first_context.objects[0].object_id
    second_object_id = second_context.objects[0].object_id

    assert first_object_id == "session-one:vehicle_001"
    assert second_object_id == "session-two:vehicle_001"
    assert first_object_id != second_object_id

    assert first_alert.alert_id == "session-one:ALERT-001"
    assert second_alert.alert_id == "session-two:ALERT-001"
    assert first_alert.alert_id != second_alert.alert_id
