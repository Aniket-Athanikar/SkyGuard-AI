
from skyguard.simulator import load_demo_frames

from skyguard.schemas import (
    FrameAnalysis,
    ObjectObservation,
    SessionContext
)

from skyguard.context_engine import update_context


def test_vehicle_tracking():

    frames = load_demo_frames()

    activities = {
        4: "entering",
        5: "parking",
        6: "leaving",
        7: "entering",
        8: "parking"
    }

    context = SessionContext()

    for frame in frames:

        if frame.frame_id not in activities:
            continue

        observation = ObjectObservation(
            object_type="vehicle",
            description="Blue Ford F150",
            color="blue",
            make_model="Ford F150",
            location=frame.telemetry.zone,
            activity=activities[frame.frame_id],
            confidence=0.95
        )

        analysis = FrameAnalysis(
            frame_id=frame.frame_id,
            summary=frame.description,
            observations=[observation]
        )

        context = update_context(
            context,
            frame,
            analysis
        )

    assert len(context.objects) == 1

    vehicle = context.objects[0]

    assert vehicle.observation_count == 5
    assert vehicle.entry_count == 2
    assert vehicle.exit_count == 1

    assert vehicle.frame_ids == [4, 5, 6, 7, 8]
    assert [event.frame_id for event in vehicle.activities] == [4, 5, 6, 7, 8]
    assert vehicle.activities[-1].zone == "garage"
    assert vehicle.activities[-1].activity == "parking"


def test_person_tracking():

    frames = load_demo_frames()

    context = SessionContext()

    for frame in frames[:3]:

        observation = ObjectObservation(
            object_type="person",
            description="Person wearing dark jacket",
            color=None,
            make_model=None,
            location="main_gate",
            activity="standing",
            confidence=0.95
        )

        analysis = FrameAnalysis(
            frame_id=frame.frame_id,
            summary=frame.description,
            observations=[observation]
        )

        context = update_context(
            context,
            frame,
            analysis
        )

    assert len(context.objects) == 1

    person = context.objects[0]

    assert person.observation_count == 3
    assert person.frame_ids == [1, 2, 3]
    assert person.first_seen == frames[0].timestamp
    assert person.last_seen == frames[2].timestamp


def test_duplicate_frame_is_not_processed_twice():

    frame = load_demo_frames()[3]

    context = SessionContext()

    observation = ObjectObservation(
        object_type="vehicle",
        description="Blue Ford F150",
        color="blue",
        make_model="Ford F150",
        location="main_gate",
        activity="entering",
        confidence=0.95
    )

    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary=frame.description,
        observations=[observation]
    )

    update_context(context, frame, analysis)

    update_context(context, frame, analysis)

    assert len(context.objects) == 1
    assert context.objects[0].observation_count == 1


def test_similar_vehicle_descriptions_keep_the_same_identity():

    frames = load_demo_frames()[3:5]
    context = SessionContext(session_id="matching-session")

    for frame, description in zip(
        frames,
        ["blue Ford F150 pickup truck", "Blue Ford F-150 truck"]
    ):
        context = update_context(
            context,
            frame,
            FrameAnalysis(
                frame_id=frame.frame_id,
                summary=description,
                observations=[ObjectObservation(
                    object_type="vehicle",
                    description=description,
                    color="blue",
                    make_model="Ford F150",
                    location=frame.telemetry.zone,
                    activity="parking",
                    confidence=0.95
                )]
            )
        )

    assert len(context.objects) == 1
    assert context.objects[0].observation_count == 2


def test_objects_are_not_merged_between_sessions():

    frame = load_demo_frames()[3]
    analysis = FrameAnalysis(
        frame_id=frame.frame_id,
        summary="Blue Ford pickup at the gate",
        observations=[ObjectObservation(
            object_type="vehicle",
            description="Blue Ford F150 pickup truck",
            color="blue",
            make_model="Ford F150",
            location=frame.telemetry.zone,
            activity="entering",
            confidence=0.95
        )]
    )
    first_context = update_context(
        SessionContext(session_id="tracking-session-one"),
        frame,
        analysis
    )
    second_context = update_context(
        SessionContext(session_id="tracking-session-two"),
        frame,
        analysis
    )

    assert first_context.objects[0].object_id != second_context.objects[0].object_id
    assert first_context.objects[0].observation_count == 1
    assert second_context.objects[0].observation_count == 1
