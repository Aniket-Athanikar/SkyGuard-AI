
from uuid import uuid4

from skyguard.schemas import (
    FrameInput,
    FrameAnalysis,
    SessionContext,
    SecurityAlert
)


class SecurityRuleEngine:

    def __init__(self, session_id=None):

        self.session_id = session_id or str(uuid4())

        # Prototype security configuration
        self.loitering_threshold_minutes = 4

        self.late_night_start_hour = 22

        self.late_night_end_hour = 6

        self.late_night_zones = {
            "main_gate",
            "garage",
            "driveway"
        }

        self.suspicious_entry_threshold = 2

        self.suspicious_movement_zone_threshold = 2

        self.maximum_altitude_m = 30

        self.restricted_zones = {
            "restricted_area",
            "server_room",
            "control_room"
        }

        # Prevent repeated alerts for the same event.
        self.generated_alert_keys = set()

        self.alerts: list[SecurityAlert] = []


    def create_alert(
        self,
        rule_name,
        severity,
        title,
        description,
        timestamp,
        zone,
        object_id=None,
        frame_ids=None,
        deduplication_key=None
    ):

        if deduplication_key is None:
            deduplication_key = (
                f"{rule_name}:{object_id}:{zone}"
            )

        if deduplication_key in self.generated_alert_keys:
            return None

        alert = SecurityAlert(
            alert_id=(
                f"{self.session_id}:ALERT-"
                f"{len(self.alerts) + 1:03d}"
            ),
            rule_name=rule_name,
            severity=severity,
            title=title,
            description=description,
            timestamp=timestamp,
            zone=zone,
            related_object_id=object_id,
            related_frame_ids=frame_ids or []
        )

        self.alerts.append(alert)

        self.generated_alert_keys.add(
            deduplication_key
        )

        return alert


    def check_loitering(
        self,
        context: SessionContext
    ):

        generated = []

        for tracked in context.objects:

            if tracked.object_type != "person":
                continue

            if tracked.current_zone != "main_gate":
                continue

            duration = (
                tracked.last_seen - tracked.first_seen
            ).total_seconds() / 60

            if duration < self.loitering_threshold_minutes:
                continue

            # Only raise loitering alerts when there is
            # evidence of stationary or waiting activity.
            stationary_activities = {
                "standing",
                "waiting",
                "loitering",
                "standing still"
            }

            has_stationary_evidence = any(
                activity.activity.lower() in stationary_activities
                for activity in tracked.activities
            )

            if not has_stationary_evidence:
                continue

            alert = self.create_alert(
                rule_name="person_loitering",
                severity="high",
                title="Person loitering near main gate",
                description=(
                    f"A person was observed near the main gate "
                    f"for approximately {duration:.1f} minutes."
                ),
                timestamp=tracked.last_seen,
                zone=tracked.current_zone,
                object_id=tracked.object_id,
                frame_ids=tracked.frame_ids
            )

            if alert:
                generated.append(alert)

        return generated


    def check_restricted_zone(
        self,
        frame: FrameInput,
        analysis: FrameAnalysis
    ):

        generated = []

        zone = frame.telemetry.zone.lower()

        if zone not in self.restricted_zones:
            return generated

        for observation in analysis.observations:

            alert = self.create_alert(
                rule_name="restricted_zone_entry",
                severity="critical",
                title="Object detected in restricted zone",
                description=(
                    f"{observation.object_type} detected in "
                    f"restricted zone {zone}: "
                    f"{observation.description}"
                ),
                timestamp=frame.timestamp,
                zone=zone,
                frame_ids=[frame.frame_id],
                deduplication_key=(
                    f"restricted_zone_entry:"
                    f"{frame.frame_id}:"
                    f"{zone}"
                )
            )

            if alert:
                generated.append(alert)

        return generated


    def is_late_night(self, timestamp):
        """Return whether a timestamp falls in the configurable overnight window."""

        hour = timestamp.hour

        return (
            hour >= self.late_night_start_hour
            or hour < self.late_night_end_hour
        )


    def check_midnight_loitering(self, context: SessionContext):

        generated = []

        for tracked in context.objects:

            if tracked.object_type != "person":
                continue

            if tracked.current_zone not in self.late_night_zones:
                continue

            if not self.is_late_night(tracked.last_seen):
                continue

            duration = (
                tracked.last_seen - tracked.first_seen
            ).total_seconds() / 60

            if duration < self.loitering_threshold_minutes:
                continue

            stationary = {
                "standing",
                "waiting",
                "loitering",
                "standing still"
            }

            if not any(
                event.activity.lower() in stationary
                for event in tracked.activities
            ):
                continue

            alert = self.create_alert(
                rule_name="late_night_loitering",
                severity="high",
                title="Person loitering during late-night hours",
                description=(
                    f"A person remained in {tracked.current_zone} for "
                    f"approximately {duration:.1f} minutes during the "
                    "configured late-night monitoring window."
                ),
                timestamp=tracked.last_seen,
                zone=tracked.current_zone,
                object_id=tracked.object_id,
                frame_ids=tracked.frame_ids
            )

            if alert:
                generated.append(alert)

        return generated


    def check_suspicious_patterns(self, context: SessionContext):

        generated = []

        for tracked in context.objects:

            visited_zones = {
                event.zone for event in tracked.activities if event.zone
            }
            repeated_entries = (
                tracked.entry_count >= self.suspicious_entry_threshold
            )
            repeated_movement = (
                tracked.observation_count >= 3
                and len(visited_zones)
                >= self.suspicious_movement_zone_threshold
            )

            if not (repeated_entries or repeated_movement):
                continue

            pattern = (
                "repeated property entries"
                if repeated_entries
                else "movement across monitored zones"
            )
            alert = self.create_alert(
                rule_name="suspicious_repeated_activity",
                severity="medium",
                title="Suspicious repeated activity detected",
                description=(
                    f"{tracked.object_type.title()} {tracked.description} "
                    f"showed {pattern}."
                ),
                timestamp=tracked.last_seen,
                zone=tracked.current_zone,
                object_id=tracked.object_id,
                frame_ids=tracked.frame_ids
            )

            if alert:
                generated.append(alert)

        return generated


    def check_altitude(
        self,
        frame: FrameInput
    ):

        altitude = frame.telemetry.altitude_m

        if altitude <= self.maximum_altitude_m:
            return []

        alert = self.create_alert(
            rule_name="altitude_violation",
            severity="high",
            title="Drone altitude limit exceeded",
            description=(
                f"Drone altitude is {altitude} metres. "
                f"Configured maximum is "
                f"{self.maximum_altitude_m} metres."
            ),
            timestamp=frame.timestamp,
            zone=frame.telemetry.zone,
            frame_ids=[frame.frame_id],
            deduplication_key=(
                f"altitude_violation:{frame.frame_id}"
            )
        )

        return [alert] if alert else []


    def evaluate(
        self,
        frame: FrameInput,
        analysis: FrameAnalysis,
        context: SessionContext
    ):

        generated = []

        generated.extend(
            self.check_loitering(context)
        )

        generated.extend(
            self.check_midnight_loitering(context)
        )

        generated.extend(
            self.check_suspicious_patterns(context)
        )

        generated.extend(
            self.check_restricted_zone(
                frame,
                analysis
            )
        )

        generated.extend(
            self.check_altitude(frame)
        )

        return generated


    def get_all_alerts(self):

        return self.alerts
