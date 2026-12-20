
import os
import json
import mysql.connector

from dotenv import load_dotenv
from contextlib import contextmanager
from pathlib import Path


from skyguard.schemas import ( FrameInput, FrameAnalysis, SessionContext, SecurityAlert)


# Load environment variables from project root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


class SkyGuardDatabase:

    def __init__(self, database_name=None):

        self.config = {
            "host": os.getenv("MYSQL_HOST", "localhost"),
            "port": int(os.getenv("MYSQL_PORT", "3306")),
            "user": os.getenv("MYSQL_USER", "root"),
            "password": os.getenv("MYSQL_PASSWORD", ""),
            "database": database_name or os.getenv(
                "MYSQL_DATABASE",
                "skyguard_ai"
            )
        }

        self.initialize_database()


    @contextmanager
    def connection(self):

        conn = mysql.connector.connect(**self.config)

        try:
            yield conn
            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()


    def initialize_database(self):

        statements = [

            """
            CREATE TABLE IF NOT EXISTS frames (

                session_id VARCHAR(36) NOT NULL,

                frame_id INT NOT NULL,

                timestamp DATETIME NOT NULL,

                description TEXT,

                summary TEXT,

                zone VARCHAR(100),

                altitude_m FLOAT,

                latitude DOUBLE,

                longitude DOUBLE,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (session_id, frame_id),

                INDEX idx_frames_timestamp (timestamp),

                INDEX idx_frames_zone (zone),

                INDEX idx_frames_source_frame (frame_id)

            ) ENGINE=InnoDB
            """,

            """
            CREATE TABLE IF NOT EXISTS tracked_objects (

                object_id VARCHAR(100) PRIMARY KEY,

                object_type VARCHAR(50) NOT NULL,

                description TEXT,

                color VARCHAR(100),

                make_model VARCHAR(255),

                current_zone VARCHAR(100),

                first_seen DATETIME,

                last_seen DATETIME,

                observation_count INT DEFAULT 1,

                entry_count INT DEFAULT 0,

                exit_count INT DEFAULT 0,

                activities JSON,

                last_activity VARCHAR(255),

                INDEX idx_objects_type (object_type),

                INDEX idx_objects_model (make_model)

            ) ENGINE=InnoDB
            """,

            """
            CREATE TABLE IF NOT EXISTS frame_objects (

                id INT AUTO_INCREMENT PRIMARY KEY,

                frame_id INT NOT NULL,

                session_id VARCHAR(36) NOT NULL,

                object_id VARCHAR(100),

                object_type VARCHAR(50) NOT NULL,

                description TEXT,

                activity VARCHAR(255),

                confidence FLOAT,

                FOREIGN KEY (session_id, frame_id)
                    REFERENCES frames(session_id, frame_id),

                FOREIGN KEY (object_id)
                    REFERENCES tracked_objects(object_id),

                INDEX idx_frame_objects_session_frame (
                    session_id,
                    frame_id
                ),

                INDEX idx_frame_objects_object (object_id)

            ) ENGINE=InnoDB
            """,

            """
            CREATE TABLE IF NOT EXISTS alerts (

                alert_id VARCHAR(100) PRIMARY KEY,

                rule_name VARCHAR(100),

                severity VARCHAR(30),

                title VARCHAR(255),

                description TEXT,

                timestamp DATETIME,

                zone VARCHAR(100),

                related_object_id VARCHAR(100),

                related_frame_ids JSON,

                status VARCHAR(30),

                FOREIGN KEY (related_object_id)
                    REFERENCES tracked_objects(object_id),

                INDEX idx_alerts_severity (severity),

                INDEX idx_alerts_timestamp (timestamp)

            ) ENGINE=InnoDB
            """,

            """
            CREATE TABLE IF NOT EXISTS session_summaries (

                session_id VARCHAR(36) PRIMARY KEY,

                summary TEXT NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP

            ) ENGINE=InnoDB
            """
        ]

        with self.connection() as conn:

            cursor = conn.cursor()

            try:
                for statement in statements:
                    cursor.execute(statement)

                self._migrate_frame_session_schema(cursor)

            finally:
                cursor.close()


    def _migrate_frame_session_schema(self, cursor):
        """Upgrade legacy frame tables without discarding existing rows."""

        cursor.execute("""
            SELECT COUNT(*)
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'frames'
              AND COLUMN_NAME = 'session_id'
        """)

        if cursor.fetchone()[0]:
            return

        cursor.execute("""
            ALTER TABLE frames
            ADD COLUMN session_id VARCHAR(36) NOT NULL DEFAULT 'legacy'
            FIRST
        """)
        cursor.execute("""
            ALTER TABLE frame_objects
            ADD COLUMN session_id VARCHAR(36) NOT NULL DEFAULT 'legacy'
            AFTER frame_id
        """)
        cursor.execute("""
            SELECT CONSTRAINT_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'frame_objects'
              AND REFERENCED_TABLE_NAME = 'frames'
        """)

        for (constraint_name,) in cursor.fetchall():
            cursor.execute(
                f"ALTER TABLE frame_objects "
                f"DROP FOREIGN KEY `{constraint_name}`"
            )

        cursor.execute("""
            ALTER TABLE frames
            DROP PRIMARY KEY,
            ADD PRIMARY KEY (session_id, frame_id),
            ADD INDEX idx_frames_source_frame (frame_id)
        """)
        cursor.execute("""
            ALTER TABLE frame_objects
            ADD INDEX idx_frame_objects_session_frame (
                session_id,
                frame_id
            ),
            ADD CONSTRAINT fk_frame_objects_session_frame
                FOREIGN KEY (session_id, frame_id)
                REFERENCES frames(session_id, frame_id)
        """)


    def save_objects(self, context: SessionContext):

        with self.connection() as conn:

            cursor = conn.cursor()

            try:

                for obj in context.objects:

                    cursor.execute("""

                        INSERT INTO tracked_objects (

                            object_id,
                            object_type,
                            description,
                            color,
                            make_model,
                            current_zone,
                            first_seen,
                            last_seen,
                            observation_count,
                            entry_count,
                            exit_count,
                            activities,
                            last_activity

                        )

                        VALUES (
                            %s, %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s
                        )

                        ON DUPLICATE KEY UPDATE

                            description = VALUES(description),
                            color = VALUES(color),
                            make_model = VALUES(make_model),
                            current_zone = VALUES(current_zone),
                            last_seen = VALUES(last_seen),
                            observation_count = VALUES(observation_count),
                            entry_count = VALUES(entry_count),
                            exit_count = VALUES(exit_count),
                            activities = VALUES(activities),
                            last_activity = VALUES(last_activity)

                    """, (

                        obj.object_id,
                        obj.object_type,
                        obj.description,
                        obj.color,
                        obj.make_model,
                        obj.current_zone,
                        obj.first_seen.replace(tzinfo=None),
                        obj.last_seen.replace(tzinfo=None),
                        obj.observation_count,
                        obj.entry_count,
                        obj.exit_count,
                        json.dumps([
                            activity.model_dump(mode="json")
                            for activity in obj.activities
                        ]),
                        obj.last_activity

                    ))

            finally:
                cursor.close()


    def save_frame(
        self,
        frame: FrameInput,
        analysis: FrameAnalysis,
        context: SessionContext
    ):

        telemetry = frame.telemetry

        with self.connection() as conn:

            cursor = conn.cursor()

            try:

                cursor.execute("""

                    INSERT INTO frames (

                        session_id,
                        frame_id,
                        timestamp,
                        description,
                        summary,
                        zone,
                        altitude_m,
                        latitude,
                        longitude

                    )

                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)

                    ON DUPLICATE KEY UPDATE

                        timestamp = VALUES(timestamp),
                        description = VALUES(description),
                        summary = VALUES(summary),
                        zone = VALUES(zone),
                        altitude_m = VALUES(altitude_m),
                        latitude = VALUES(latitude),
                        longitude = VALUES(longitude)

                """, (

                    context.session_id,
                    frame.frame_id,
                    frame.timestamp.replace(tzinfo=None),
                    frame.description,
                    analysis.summary,
                    telemetry.zone,
                    telemetry.altitude_m,
                    telemetry.latitude,
                    telemetry.longitude

                ))
                # Remove previous detections only for this source frame
                # within the current monitoring session.
                cursor.execute(
                    """
                    DELETE FROM frame_objects
                    WHERE session_id = %s AND frame_id = %s
                    """,
                    (context.session_id, frame.frame_id)
                )
                for observation in analysis.observations:

                    candidates = [

                        obj for obj in context.objects

                        if (
                            frame.frame_id in obj.frame_ids
                            and obj.object_type == observation.object_type
                            and obj.description.lower()
                                == observation.description.lower()
                        )

                    ]

                    object_id = (
                        candidates[0].object_id
                        if len(candidates) == 1
                        else None
                    )

                    cursor.execute("""

                        INSERT INTO frame_objects (

                            session_id,
                            frame_id,
                            object_id,
                            object_type,
                            description,
                            activity,
                            confidence

                        )

                        VALUES (%s, %s, %s, %s, %s, %s, %s)

                    """, (

                        context.session_id,
                        frame.frame_id,
                        object_id,
                        observation.object_type,
                        observation.description,
                        observation.activity,
                        observation.confidence

                    ))

            finally:
                cursor.close()


    def save_alerts(self, alerts: list[SecurityAlert]):

        with self.connection() as conn:

            cursor = conn.cursor()

            try:

                for alert in alerts:

                    cursor.execute("""

                        INSERT INTO alerts (

                            alert_id,
                            rule_name,
                            severity,
                            title,
                            description,
                            timestamp,
                            zone,
                            related_object_id,
                            related_frame_ids,
                            status

                        )

                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s
                        )

                        ON DUPLICATE KEY UPDATE

                            severity = VALUES(severity),
                            description = VALUES(description),
                            status = VALUES(status)

                    """, (

                        alert.alert_id,
                        alert.rule_name,
                        alert.severity,
                        alert.title,
                        alert.description,
                        alert.timestamp.replace(tzinfo=None),
                        alert.zone,
                        alert.related_object_id,
                        json.dumps(alert.related_frame_ids),
                        alert.status

                    ))

            finally:
                cursor.close()


    def save_session_summary(self, session_id: str, summary: str):

        with self.connection() as conn:

            cursor = conn.cursor()

            try:
                cursor.execute("""
                    INSERT INTO session_summaries (session_id, summary)
                    VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE summary = VALUES(summary)
                """, (session_id, summary))

            finally:
                cursor.close()


    def search_frames(
        self,
        object_query=None,
        zone=None,
        start_time=None,
        end_time=None,
        session_id=None
    ):

        query = """

            SELECT DISTINCT

                f.*,

                GROUP_CONCAT(
                    DISTINCT COALESCE(
                        o.make_model,
                        o.description,
                        fo.description
                    )
                ) AS detected_objects

            FROM frames f

            LEFT JOIN frame_objects fo
                ON f.session_id = fo.session_id
                AND f.frame_id = fo.frame_id

            LEFT JOIN tracked_objects o
                ON fo.object_id = o.object_id

            WHERE 1 = 1

        """

        params = []

        if session_id:
            query += " AND f.session_id = %s"
            params.append(session_id)

        if object_query:

            query += """

                AND (
                    fo.description LIKE %s
                    OR o.make_model LIKE %s
                    OR o.description LIKE %s
                    OR o.object_type LIKE %s
                )

            """

            term = f"%{object_query}%"

            params.extend([term, term, term, term])

        if zone:

            query += " AND f.zone = %s"

            params.append(zone)

        if start_time:

            query += " AND f.timestamp >= %s"

            params.append(start_time)

        if end_time:

            query += " AND f.timestamp <= %s"

            params.append(end_time)

        query += """

            GROUP BY f.session_id, f.frame_id

            ORDER BY f.timestamp ASC

        """

        with self.connection() as conn:

            cursor = conn.cursor(dictionary=True)

            try:

                cursor.execute(query, params)

                return cursor.fetchall()

            finally:
                cursor.close()


    def search_historical_events(
        self,
        object_query=None,
        zone=None,
        activity=None,
        start_time=None,
        end_time=None,
        session_id=None
    ):
        """Return frame-level events, enriched with matching tracked objects/alerts."""

        query = """
            SELECT
                f.session_id, f.frame_id, f.timestamp, f.zone,
                f.description AS frame_description, f.summary,
                fo.object_id, fo.object_type, fo.description AS object_description,
                fo.activity, fo.confidence,
                o.color, o.make_model,
                a.alert_id, a.rule_name AS alert_rule_name,
                a.severity AS alert_severity, a.title AS alert_title,
                a.description AS alert_description, a.status AS alert_status
            FROM frames f
            LEFT JOIN frame_objects fo
                ON f.session_id = fo.session_id AND f.frame_id = fo.frame_id
            LEFT JOIN tracked_objects o ON fo.object_id = o.object_id
            LEFT JOIN alerts a ON a.related_object_id = fo.object_id
            WHERE 1 = 1
        """
        params = []

        if session_id:
            query += " AND f.session_id = %s"
            params.append(session_id)
        if object_query:
            for token in object_query.split():
                query += """ AND (
                    fo.description LIKE %s OR fo.object_type LIKE %s
                    OR o.color LIKE %s OR o.make_model LIKE %s
                    OR o.description LIKE %s
                )"""
                term = f"%{token}%"
                params.extend([term] * 5)
        if zone:
            query += " AND f.zone = %s"
            params.append(zone)
        if activity:
            query += " AND fo.activity LIKE %s"
            params.append(f"%{activity}%")
        if start_time:
            query += " AND f.timestamp >= %s"
            params.append(start_time)
        if end_time:
            query += " AND f.timestamp <= %s"
            params.append(end_time)

        query += " ORDER BY f.timestamp ASC, fo.id ASC"

        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params)
                return cursor.fetchall()
            finally:
                cursor.close()


    def get_frame(self, frame_id: int, session_id=None):

        with self.connection() as conn:

            cursor = conn.cursor(dictionary=True)

            try:

                if session_id:
                    cursor.execute("""

                        SELECT *
                        FROM frames
                        WHERE session_id = %s AND frame_id = %s

                    """, (session_id, frame_id))

                else:
                    cursor.execute("""

                        SELECT *
                        FROM frames
                        WHERE frame_id = %s
                        ORDER BY created_at DESC
                        LIMIT 1

                    """, (frame_id,))

                return cursor.fetchone()

            finally:
                cursor.close()


    def get_all_alerts(self):

        return self.get_alerts()


    def update_alert_status(self, alert_id, status, session_id=None):
        """Apply a permitted lifecycle transition without changing alert data."""

        allowed_current_statuses = {
            "acknowledged": ["active"],
            "resolved": ["active", "acknowledged"],
        }

        if status not in allowed_current_statuses:
            raise ValueError(f"Unsupported alert status: {status}")

        if not session_id:
            raise ValueError("A monitoring session is required to update an alert.")

        query = "UPDATE alerts SET status = %s WHERE alert_id = %s"
        params = [status, alert_id]

        query += " AND alert_id LIKE %s"
        params.append(f"{session_id}:%")

        placeholders = ", ".join(["%s"] * len(allowed_current_statuses[status]))
        query += f" AND status IN ({placeholders})"
        params.extend(allowed_current_statuses[status])

        with self.connection() as conn:
            cursor = conn.cursor()

            try:
                cursor.execute(query, params)

                if cursor.rowcount != 1:
                    raise ValueError(
                        "Alert was not found in this session or the "
                        "requested status transition is invalid."
                    )

            finally:
                cursor.close()


    def get_monitoring_sessions(self):

        with self.connection() as conn:

            cursor = conn.cursor()

            try:
                cursor.execute("""
                    SELECT DISTINCT session_id
                    FROM frames
                    ORDER BY session_id DESC
                """)

                return [row[0] for row in cursor.fetchall()]

            finally:
                cursor.close()


    def get_session_summary(self, session_id: str):

        with self.connection() as conn:

            cursor = conn.cursor(dictionary=True)

            try:
                cursor.execute("""
                    SELECT summary
                    FROM session_summaries
                    WHERE session_id = %s
                """, (session_id,))
                row = cursor.fetchone()
                return row["summary"] if row else None

            finally:
                cursor.close()


    def get_dashboard_counts(self, session_id=None):

        frame_query = "SELECT COUNT(*) FROM frames"
        frame_params = []

        if session_id:
            frame_query += " WHERE session_id = %s"
            frame_params.append(session_id)

        object_query = "SELECT COUNT(*) FROM tracked_objects"
        alert_query = "SELECT COUNT(*) FROM alerts"
        entity_params = []

        if session_id:
            object_query += " WHERE object_id LIKE %s"
            alert_query += " WHERE alert_id LIKE %s"
            entity_params.append(f"{session_id}:%")

        with self.connection() as conn:

            cursor = conn.cursor()

            try:
                cursor.execute(frame_query, frame_params)
                frame_count = cursor.fetchone()[0]
                cursor.execute(object_query, entity_params)
                object_count = cursor.fetchone()[0]
                cursor.execute(alert_query, entity_params)
                alert_count = cursor.fetchone()[0]

                return {
                    "frames": frame_count,
                    "objects": object_count,
                    "alerts": alert_count,
                }

            finally:
                cursor.close()


    def get_tracked_objects(self, session_id=None):

        query = "SELECT * FROM tracked_objects"
        params = []

        if session_id:
            query += " WHERE object_id LIKE %s"
            params.append(f"{session_id}:%")

        query += " ORDER BY last_seen DESC"

        with self.connection() as conn:

            cursor = conn.cursor(dictionary=True)

            try:
                cursor.execute(query, params)
                return cursor.fetchall()

            finally:
                cursor.close()


    def get_alerts(self, session_id=None, status=None):

        with self.connection() as conn:

            cursor = conn.cursor(dictionary=True)

            try:

                query = "SELECT * FROM alerts"
                params = []

                if session_id:
                    query += " WHERE alert_id LIKE %s"
                    params.append(f"{session_id}:%")

                if status:
                    query += " WHERE" if not params else " AND"
                    query += " status = %s"
                    params.append(status)

                query += " ORDER BY timestamp DESC"

                cursor.execute(query, params)

                return cursor.fetchall()

            finally:
                cursor.close()
