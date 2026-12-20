
from datetime import datetime, timedelta

from skyguard.simulator import load_demo_frames

from skyguard.schemas import (
    FrameAnalysis,
    FrameInput,
    ObjectActivityEvent,
    SessionContext,
    TrackedObject
)

from skyguard.rules import SecurityRuleEngine


def test_person_loitering_alert():

    frame = load_demo_frames()[2]

    person = TrackedObject(
        object_id="person_001",
        object_type="person",
        description="Person wearing dark jacket",
        current_zone="main_gate",
        first_seen=frame.timestamp - timedelta(minutes=4),
        last_seen=frame.timestamp,
        observation_count=3,
        frame_ids=[1, 2, 3],
        activities=["standing", "standing", "waiting"],
        last_activity="waiting"
    )

    context = SessionContext(objects=[person])

    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary="Person waiting near gate",
        observations=[]
    )

    engine = SecurityRuleEngine()

    alerts = engine.evaluate(
        frame,
        analysis,
        context
    )

    loitering_alerts = [
        alert for alert in alerts
        if alert.rule_name == "person_loitering"
    ]

    assert len(loitering_alerts) == 1

    assert loitering_alerts[0].severity == "high"

    assert loitering_alerts[0].related_frame_ids == [1, 2, 3]


def test_loitering_alert_not_duplicated():

    frame = load_demo_frames()[2]

    person = TrackedObject(
        object_id="person_001",
        object_type="person",
        description="Person near gate",
        current_zone="main_gate",
        first_seen=frame.timestamp - timedelta(minutes=5),
        last_seen=frame.timestamp,
        observation_count=3,
        frame_ids=[1, 2, 3],
        activities=["standing", "waiting"],
        last_activity="waiting"
    )

    context = SessionContext(objects=[person])

    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary="Person waiting",
        observations=[]
    )

    engine = SecurityRuleEngine()

    first_result = engine.evaluate(
        frame,
        analysis,
        context
    )

    second_result = engine.evaluate(
        frame,
        analysis,
        context
    )

    assert len(first_result) == 2
    assert len(second_result) == 0

    assert len(engine.get_all_alerts()) == 2


def test_altitude_violation():

    original_frame = load_demo_frames()[0]

    frame = original_frame.model_copy(
        update={
            "telemetry": original_frame.telemetry.model_copy(
                update={"altitude_m": 35}
            )
        }
    )

    engine = SecurityRuleEngine()

    alerts = engine.check_altitude(frame)

    assert len(alerts) == 1

    assert alerts[0].rule_name == "altitude_violation"

    assert alerts[0].severity == "high"


def test_restricted_zone_entry():

    original_frame = load_demo_frames()[0]

    frame = original_frame.model_copy(
        update={
            "telemetry": original_frame.telemetry.model_copy(
                update={"zone": "restricted_area"}
            )
        }
    )

    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary="Person inside restricted zone",
        observations=[]
    )

    engine = SecurityRuleEngine()

    alerts = engine.check_restricted_zone(
        frame,
        analysis
    )

    assert len(alerts) == 0

    # Add an observed person.
    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary="Person inside restricted zone",
        observations=[
            {
                "object_type": "person",
                "description": "Person inside restricted area",
                "location": "restricted_area",
                "activity": "standing",
                "confidence": 0.95
            }
        ]
    )

    alerts = engine.check_restricted_zone(
        frame,
        analysis
    )

    assert len(alerts) == 1

    assert alerts[0].severity == "critical"


def make_person_context(timestamp, session_id="rule-session"):

    person = TrackedObject(
        object_id=f"{session_id}:person_001",
        object_type="person",
        description="Person in dark jacket",
        current_zone="main_gate",
        first_seen=timestamp - timedelta(minutes=5),
        last_seen=timestamp,
        observation_count=3,
        frame_ids=[1, 2, 3],
        activities=[
            {
                "timestamp": timestamp - timedelta(minutes=5),
                "frame_id": 1,
                "zone": "main_gate",
                "activity": "standing"
            },
            {
                "timestamp": timestamp,
                "frame_id": 3,
                "zone": "main_gate",
                "activity": "waiting"
            },
        ],
        last_activity="waiting"
    )

    return SessionContext(session_id=session_id, objects=[person])


def test_midnight_loitering_alert_and_deduplication():

    timestamp = datetime(2026, 12, 18, 0, 5)
    frame = FrameInput.model_validate({
        "frame_id": 3,
        "timestamp": timestamp,
        "description": "Person waiting at gate",
        "telemetry": {
            "latitude": 18.5204,
            "longitude": 73.8567,
            "altitude_m": 18,
            "zone": "main_gate"
        }
    })
    context = make_person_context(timestamp)
    engine = SecurityRuleEngine(session_id=context.session_id)
    analysis = FrameAnalysis(frame_id=3, summary="", observations=[])

    first_alerts = engine.evaluate(frame, analysis, context)
    second_alerts = engine.evaluate(frame, analysis, context)

    midnight_alerts = [
        alert for alert in first_alerts
        if alert.rule_name == "late_night_loitering"
    ]
    assert len(midnight_alerts) == 1
    assert midnight_alerts[0].severity == "high"
    assert midnight_alerts[0].related_object_id == context.objects[0].object_id
    assert not second_alerts


def test_daytime_loitering_does_not_trigger_midnight_alert():

    timestamp = datetime(2026, 12, 18, 12, 5)
    context = make_person_context(timestamp)
    engine = SecurityRuleEngine(session_id=context.session_id)

    assert engine.check_midnight_loitering(context) == []


def test_suspicious_repeated_entries_alert_is_session_scoped():

    timestamp = datetime(2026, 12, 18, 14, 0)
    context = make_person_context(timestamp, session_id="pattern-session-one")
    person = context.objects[0]
    person.entry_count = 2
    person.activities.append(ObjectActivityEvent(
        timestamp=timestamp,
        frame_id=4,
        zone="garage",
        activity="entering"
    ))
    first_engine = SecurityRuleEngine(session_id=context.session_id)
    second_engine = SecurityRuleEngine(session_id="pattern-session-two")

    first_alerts = first_engine.check_suspicious_patterns(context)
    duplicate_alerts = first_engine.check_suspicious_patterns(context)
    second_alerts = second_engine.check_suspicious_patterns(context)

    assert len(first_alerts) == 1
    assert first_alerts[0].rule_name == "suspicious_repeated_activity"
    assert first_alerts[0].related_frame_ids == [1, 2, 3]
    assert not duplicate_alerts
    assert second_alerts[0].alert_id != first_alerts[0].alert_id
