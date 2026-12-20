
import re
from difflib import SequenceMatcher

from skyguard.schemas import (
    FrameInput,
    FrameAnalysis,
    ObjectObservation,
    ObjectActivityEvent,
    TrackedObject,
    SessionContext
)


def normalize_text(value: str | None) -> str:
    """
    Normalize text for consistent object comparison.
    """

    if not value:
        return ""

    return re.sub(
        r"[^a-z0-9]",
        "",
        value.lower()
    )


def is_vehicle_match(
    tracked: TrackedObject,
    observation: ObjectObservation
) -> bool:
    """
    Match vehicles using their known attributes.
    """

    if tracked.object_type != "vehicle":
        return False

    old_model = normalize_text(tracked.make_model)
    new_model = normalize_text(observation.make_model)

    old_color = normalize_text(tracked.color)
    new_color = normalize_text(observation.color)

    if old_model and new_model:
        if old_model != new_model:
            return False

        if old_color and new_color:
            return old_color == new_color

        return True

    return descriptions_match(tracked.description, observation.description)


def descriptions_match(first: str, second: str) -> bool:
    """Match minor wording variations without treating unrelated text as equal."""

    normalized_first = normalize_text(first)
    normalized_second = normalize_text(second)

    if not normalized_first or not normalized_second:
        return False

    if normalized_first == normalized_second:
        return True

    return SequenceMatcher(
        None,
        normalized_first,
        normalized_second
    ).ratio() >= 0.78


def find_matching_object(
    context: SessionContext,
    observation: ObjectObservation,
    frame: FrameInput
) -> TrackedObject | None:
    """
    Find an existing tracked object.
    """

    candidates = []

    for tracked in context.objects:

        if tracked.object_type != observation.object_type:
            continue

        # Vehicle matching
        if observation.object_type == "vehicle":

            if is_vehicle_match(tracked, observation):
                return tracked

        # Person matching
        elif observation.object_type == "person":

            time_gap = (
                frame.timestamp - tracked.last_seen
            ).total_seconds() / 60

            same_zone = (
                tracked.current_zone
                == frame.telemetry.zone
            )

            within_time_window = (
                0 <= time_gap <= 10
            )

            if (
                same_zone
                and within_time_window
                and descriptions_match(
                    tracked.description,
                    observation.description
                )
            ):
                candidates.append(tracked)

        # Other objects: conservative description matching
        else:

            if (
                descriptions_match(
                    tracked.description,
                    observation.description
                )
                and tracked.current_zone == frame.telemetry.zone
            ):
                return tracked

    # Avoid merging multiple possible people into one identity.
    if len(candidates) == 1:
        return candidates[0]

    return None


def update_activity_counts(
    tracked: TrackedObject,
    activity: str,
    frame: FrameInput
):
    """
    Count distinct entering and leaving transitions.
    """

    current_activity = activity.lower().strip()
    previous_activity = tracked.last_activity.lower().strip()

    if (
        "enter" in current_activity
        and "enter" not in previous_activity
    ):
        tracked.entry_count += 1

    if (
        "leav" in current_activity
        or "exiting" in current_activity
    ):

        if (
            "leav" not in previous_activity
            and "exiting" not in previous_activity
        ):
            tracked.exit_count += 1

    tracked.last_activity = current_activity

    tracked.activities.append(
        ObjectActivityEvent(
            timestamp=frame.timestamp,
            frame_id=frame.frame_id,
            zone=frame.telemetry.zone,
            activity=activity
        )
    )


def update_context(
    context: SessionContext,
    frame: FrameInput,
    analysis: FrameAnalysis
) -> SessionContext:
    """
    Update session memory using a newly analyzed frame.
    """

    # Prevent duplicate processing.
    if frame.frame_id in context.processed_frame_ids:
        return context

    for observation in analysis.observations:

        tracked = find_matching_object(
            context,
            observation,
            frame
        )

        if tracked:

            tracked.description = observation.description

            tracked.color = (
                observation.color or tracked.color
            )

            tracked.make_model = (
                observation.make_model or tracked.make_model
            )

            tracked.current_zone = frame.telemetry.zone

            tracked.last_seen = frame.timestamp

            tracked.observation_count += 1

            tracked.frame_ids.append(frame.frame_id)

            update_activity_counts(
                tracked,
                observation.activity,
                frame
            )

        else:

            object_type = observation.object_type

            existing_count = sum(
                1
                for item in context.objects
                if item.object_type == object_type
            )

            object_id = (
                f"{context.session_id}:{object_type}_"
                f"{existing_count + 1:03d}"
            )

            tracked = TrackedObject(
                object_id=object_id,
                object_type=object_type,
                description=observation.description,
                color=observation.color,
                make_model=observation.make_model,
                current_zone=frame.telemetry.zone,
                first_seen=frame.timestamp,
                last_seen=frame.timestamp,
                frame_ids=[frame.frame_id]
            )

            update_activity_counts(
                tracked,
                observation.activity,
                frame
            )

            context.objects.append(tracked)

    context.processed_frame_ids.append(frame.frame_id)

    return context


def generate_context_summary(
    context: SessionContext
) -> list[str]:
    """
    Generate a summary of tracked objects.
    """

    summaries = []

    for tracked in context.objects:

        name = (
            tracked.make_model
            or tracked.description
        )

        summaries.append(
            f"{name}: observed {tracked.observation_count} "
            f"times, entered {tracked.entry_count} times, "
            f"exited {tracked.exit_count} times. "
            f"Current zone: {tracked.current_zone}."
        )

    return summaries
