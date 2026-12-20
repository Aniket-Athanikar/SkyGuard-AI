
from datetime import datetime

from skyguard.database import SkyGuardDatabase
from skyguard.schemas import (
    Telemetry,
    FrameInput,
    ObjectObservation,
    FrameAnalysis,
    TrackedObject,
    SessionContext,
    SecurityAlert,
)

TEST_DATABASE_NAME = "skyguard_ai_test"
TEST_SESSION_ID = "database-operations-test"


def test_mysql_database_operations():

    # Always use the separate test database.
    db = SkyGuardDatabase(database_name=TEST_DATABASE_NAME)

    assert db.config["database"] == TEST_DATABASE_NAME

    frame_id = 100001
    object_id = f"{TEST_SESSION_ID}:test-object-100001"
    alert_id = f"{TEST_SESSION_ID}:test-alert-100001"

    # Clean up records from a previous test run.
    def cleanup():
        with db.connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """
                DELETE FROM frame_objects
                WHERE session_id = %s AND frame_id = %s
                """,
                (TEST_SESSION_ID, frame_id)
            )
            cursor.execute(
                "DELETE FROM alerts WHERE alert_id = %s",
                (alert_id,)
            )
            cursor.execute(
                "DELETE FROM frames WHERE session_id = %s AND frame_id = %s",
                (TEST_SESSION_ID, frame_id)
            )
            cursor.execute(
                "DELETE FROM tracked_objects WHERE object_id = %s",
                (object_id,)
            )

            cursor.close()

    cleanup()

    try:
        now = datetime.now().replace(microsecond=0)

        # 1. Create a tracked vehicle.
        tracked_object = TrackedObject(
            object_id=object_id,
            object_type="vehicle",
            description="white delivery van",
            color="white",
            make_model="Ford Transit",
            current_zone="main_gate",
            first_seen=now,
            last_seen=now,
            observation_count=1,
            frame_ids=[frame_id],
            activities=["entering"],
            last_activity="entering"
        )

        context = SessionContext(
            session_id=TEST_SESSION_ID,
            objects=[tracked_object],
            processed_frame_ids=[frame_id]
        )

        # 2. Create simulated drone telemetry.
        frame = FrameInput(
            frame_id=frame_id,
            timestamp=now,
            description="Drone camera view of the main gate",
            telemetry=Telemetry(
                latitude=18.5204,
                longitude=73.8567,
                altitude_m=20,
                zone="main_gate"
            )
        )

        # 3. Create AI frame analysis.
        analysis = FrameAnalysis(
            frame_id=frame_id,
            summary="A white delivery van is entering the main gate.",
            observations=[
                ObjectObservation(
                    object_type="vehicle",
                    description="white delivery van",
                    color="white",
                    make_model="Ford Transit",
                    location="main_gate",
                    activity="entering",
                    confidence=0.95
                )
            ]
        )

        # 4. Create a security alert.
        alert = SecurityAlert(
            alert_id=alert_id,
            rule_name="restricted_zone_entry",
            severity="high",
            title="Vehicle detected",
            description="Test security alert for database validation.",
            timestamp=now,
            zone="main_gate",
            related_object_id=object_id,
            related_frame_ids=[frame_id]
        )

        # 5. Save objects first because frame_objects
        # references tracked_objects through a foreign key.
        db.save_objects(context)

        # 6. Save frame and its detections.
        db.save_frame(frame, analysis, context)

        # 7. Save security alert.
        db.save_alerts([alert])

        # 8. Verify frame retrieval.
        saved_frame = db.get_frame(frame_id, session_id=TEST_SESSION_ID)

        assert saved_frame is not None
        assert saved_frame["zone"] == "main_gate"
        assert saved_frame["summary"] == analysis.summary

        # 9. Verify frame search by object.
        results = db.search_frames(
            object_query="Ford Transit"
        )

        assert any(
            row["frame_id"] == frame_id
            for row in results
        )

        # 10. Verify frame search by zone.
        zone_results = db.search_frames(
            zone="main_gate"
        )

        assert any(
            row["frame_id"] == frame_id
            for row in zone_results
        )

        # 11. Verify alert retrieval.
        saved_alerts = db.get_all_alerts()

        assert any(
            row["alert_id"] == alert_id
            for row in saved_alerts
        )

    finally:
        # Keep the test database clean.
        cleanup()


def test_frames_with_the_same_source_id_are_isolated_by_session():

    db = SkyGuardDatabase(database_name=TEST_DATABASE_NAME)
    frame_id = 100002
    session_ids = ["frame-session-one", "frame-session-two"]
    object_ids = [
        f"{session_ids[0]}:vehicle_001",
        f"{session_ids[1]}:vehicle_001",
    ]

    def cleanup():
        with db.connection() as conn:
            cursor = conn.cursor()

            try:
                for session_id in session_ids:
                    cursor.execute(
                        """
                        DELETE FROM frame_objects
                        WHERE session_id = %s AND frame_id = %s
                        """,
                        (session_id, frame_id)
                    )
                    cursor.execute(
                        """
                        DELETE FROM frames
                        WHERE session_id = %s AND frame_id = %s
                        """,
                        (session_id, frame_id)
                    )

                for object_id in object_ids:
                    cursor.execute(
                        "DELETE FROM tracked_objects WHERE object_id = %s",
                        (object_id,)
                    )
            finally:
                cursor.close()

    cleanup()

    try:
        now = datetime.now().replace(microsecond=0)

        for index, session_id in enumerate(session_ids, start=1):
            object_id = object_ids[index - 1]
            context = SessionContext(
                session_id=session_id,
                objects=[
                    TrackedObject(
                        object_id=object_id,
                        object_type="vehicle",
                        description=f"session {index} vehicle",
                        current_zone="main_gate",
                        first_seen=now,
                        last_seen=now,
                        frame_ids=[frame_id],
                        activities=["entering"],
                        last_activity="entering"
                    )
                ],
                processed_frame_ids=[frame_id]
            )
            frame = FrameInput(
                frame_id=frame_id,
                timestamp=now,
                description=f"Frame from session {index}",
                telemetry=Telemetry(
                    latitude=18.5204,
                    longitude=73.8567,
                    altitude_m=20,
                    zone="main_gate"
                )
            )
            analysis = FrameAnalysis(
                frame_id=frame_id,
                summary=f"Analysis for session {index}",
                observations=[
                    ObjectObservation(
                        object_type="vehicle",
                        description=f"session {index} vehicle",
                        location="main_gate",
                        activity="entering",
                        confidence=0.95
                    )
                ]
            )

            db.save_objects(context)
            db.save_frame(frame, analysis, context)

        saved_frames = [
            db.get_frame(frame_id, session_id=session_id)
            for session_id in session_ids
        ]

        assert [frame["description"] for frame in saved_frames] == [
            "Frame from session 1",
            "Frame from session 2",
        ]

        with db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT session_id, object_id
                FROM frame_objects
                WHERE frame_id = %s
                  AND session_id IN (%s, %s)
                ORDER BY session_id
            """, (frame_id, *session_ids))
            relationships = cursor.fetchall()
            cursor.close()

        assert relationships == [
            ("frame-session-one", "frame-session-one:vehicle_001"),
            ("frame-session-two", "frame-session-two:vehicle_001"),
        ]

        results = db.search_frames(zone="main_gate")

        assert {
            (row["session_id"], row["frame_id"])
            for row in results
        } >= {
            (session_ids[0], frame_id),
            (session_ids[1], frame_id),
        }

        object_results = db.search_frames(object_query="session 1 vehicle")
        assert {
            row["session_id"] for row in object_results
        } == {"frame-session-one"}

        zone_results = db.search_frames(zone="garage")
        assert not any(
            row["frame_id"] == frame_id
            for row in zone_results
        )

        time_results = db.search_frames(
            start_time=now,
            end_time=now
        )
        assert {
            (row["session_id"], row["frame_id"])
            for row in time_results
        } >= {
            (session_ids[0], frame_id),
            (session_ids[1], frame_id),
        }

        combined_results = db.search_frames(
            object_query="session 1 vehicle",
            zone="main_gate",
            start_time=now,
            end_time=now,
            session_id="frame-session-one"
        )
        assert [
            (row["session_id"], row["frame_id"])
            for row in combined_results
        ] == [("frame-session-one", frame_id)]

    finally:
        cleanup()


def test_alert_status_transitions_are_session_isolated():

    db = SkyGuardDatabase(database_name=TEST_DATABASE_NAME)
    session_ids = ["alert-session-one", "alert-session-two"]
    alert_ids = [f"{session_id}:ALERT-001" for session_id in session_ids]

    def cleanup():
        with db.connection() as conn:
            cursor = conn.cursor()
            try:
                for alert_id in alert_ids:
                    cursor.execute(
                        "DELETE FROM alerts WHERE alert_id = %s",
                        (alert_id,)
                    )
            finally:
                cursor.close()

    cleanup()

    try:
        now = datetime.now().replace(microsecond=0)
        alerts = [
            SecurityAlert(
                alert_id=alert_id,
                rule_name="test_rule",
                severity="high",
                title="Test alert",
                description="Alert lifecycle test.",
                timestamp=now,
                zone="main_gate"
            )
            for alert_id in alert_ids
        ]
        db.save_alerts(alerts)

        db.update_alert_status(
            alert_ids[0],
            "acknowledged",
            session_id=session_ids[0]
        )
        assert db.get_alerts(session_ids[0])[0]["status"] == "acknowledged"
        assert db.get_alerts(session_ids[1])[0]["status"] == "active"

        db.update_alert_status(
            alert_ids[0],
            "resolved",
            session_id=session_ids[0]
        )
        assert db.get_alerts(session_ids[0])[0]["status"] == "resolved"

        import pytest

        with pytest.raises(ValueError):
            db.update_alert_status(
                alert_ids[0],
                "acknowledged",
                session_id=session_ids[0]
            )

        with pytest.raises(ValueError):
            db.update_alert_status(
                alert_ids[1],
                "resolved",
                session_id=session_ids[0]
            )

        with pytest.raises(ValueError):
            db.update_alert_status(alert_ids[1], "active", session_ids[1])

    finally:
        cleanup()
