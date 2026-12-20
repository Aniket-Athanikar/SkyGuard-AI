from contextlib import contextmanager

import pytest

from skyguard.database import SkyGuardDatabase


class FakeCursor:

    def __init__(self, alerts):
        self.alerts = alerts
        self.rowcount = 0

    def execute(self, query, params):
        new_status, alert_id, session_pattern, *allowed_statuses = params
        alert = self.alerts.get(alert_id)

        if (
            alert
            and alert_id.startswith(session_pattern[:-1])
            and alert["status"] in allowed_statuses
        ):
            alert["status"] = new_status
            self.rowcount = 1
        else:
            self.rowcount = 0

    def close(self):
        pass


class FakeConnection:

    def __init__(self, alerts):
        self.alerts = alerts

    def cursor(self):
        return FakeCursor(self.alerts)


def lifecycle_database(alerts):
    database = SkyGuardDatabase.__new__(SkyGuardDatabase)

    @contextmanager
    def connection():
        yield FakeConnection(alerts)

    database.connection = connection
    return database


def test_acknowledges_an_active_alert():

    alerts = {"session-one:ALERT-001": {"status": "active"}}
    database = lifecycle_database(alerts)

    database.update_alert_status(
        "session-one:ALERT-001",
        "acknowledged",
        session_id="session-one"
    )

    assert alerts["session-one:ALERT-001"]["status"] == "acknowledged"


def test_resolves_active_or_acknowledged_alerts():

    alerts = {
        "session-one:ALERT-001": {"status": "active"},
        "session-one:ALERT-002": {"status": "acknowledged"},
    }
    database = lifecycle_database(alerts)

    database.update_alert_status(
        "session-one:ALERT-001", "resolved", session_id="session-one"
    )
    database.update_alert_status(
        "session-one:ALERT-002", "resolved", session_id="session-one"
    )

    assert {alert["status"] for alert in alerts.values()} == {"resolved"}


def test_rejects_invalid_transitions_and_other_sessions():

    alerts = {
        "session-one:ALERT-001": {"status": "acknowledged"},
        "session-two:ALERT-001": {"status": "active"},
    }
    database = lifecycle_database(alerts)

    with pytest.raises(ValueError):
        database.update_alert_status(
            "session-one:ALERT-001", "acknowledged", session_id="session-one"
        )

    with pytest.raises(ValueError):
        database.update_alert_status(
            "session-two:ALERT-001", "resolved", session_id="session-one"
        )

    assert alerts["session-one:ALERT-001"]["status"] == "acknowledged"
    assert alerts["session-two:ALERT-001"]["status"] == "active"
