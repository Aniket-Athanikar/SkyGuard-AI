from datetime import datetime

from skyguard.historical_search import (
    HistoricalSearchCriteria,
    fallback_parse_query,
    parse_historical_query,
    search_historical_events,
)


class Database:
    def __init__(self, events):
        self.events = events
        self.calls = []

    def search_historical_events(self, **criteria):
        self.calls.append(criteria)
        return self.events


def test_natural_language_parser_extracts_object_zone_activity_and_time():
    criteria = fallback_parse_query(
        "Show me when a blue vehicle entered the main gate last night.",
        now=datetime(2026, 12, 19, 9, 0)
    )
    assert criteria.zone == "main_gate"
    assert "blue" in criteria.object_query
    assert criteria.activity == "entering"
    assert criteria.start_time == datetime(2026, 12, 18, 22, 0)
    assert criteria.end_time == datetime(2026, 12, 19, 6, 0)


def test_object_color_and_session_isolation_are_passed_to_database():
    database = Database([{"session_id": "one", "frame_id": 1}])
    _, events = search_historical_events(
        database,
        "Find a blue vehicle",
        session_id="one"
    )
    assert events == [{"session_id": "one", "frame_id": 1}]
    assert database.calls[0]["session_id"] == "one"
    assert "blue" in database.calls[0]["object_query"]


def test_zone_and_time_criteria_are_passed_to_database():
    database = Database([])
    search_historical_events(
        database,
        "Find person detections near the main gate last night.",
        now=datetime(2026, 12, 19, 9, 0)
    )
    assert database.calls[0]["zone"] == "main_gate"
    assert database.calls[0]["start_time"] == datetime(2026, 12, 18, 22, 0)
    assert database.calls[0]["end_time"] == datetime(2026, 12, 19, 6, 0)


def test_zone_normalization_accepts_spaces_and_hyphens():
    assert fallback_parse_query("main gate").zone == "main_gate"
    assert fallback_parse_query("main-gate").zone == "main_gate"


def test_alert_search_filters_retrieved_events_without_inventing_results():
    database = Database([
        {"alert_title": "Suspicious repeated activity", "alert_description": ""},
        {"alert_title": "Altitude violation", "alert_description": ""},
    ])
    _, events = search_historical_events(database, "Find suspicious vehicle alerts")
    assert [event["alert_title"] for event in events] == ["Suspicious repeated activity"]


def test_invalid_or_incomplete_queries_do_not_search():
    database = Database([])
    criteria, events = search_historical_events(database, "Tell me everything")
    assert criteria == HistoricalSearchCriteria()
    assert events == []
    assert not database.calls


def test_generic_query_is_rejected_when_an_llm_echoes_it_as_an_object_query():
    class EchoingLLM:
        def invoke(self, question):
            return HistoricalSearchCriteria(object_query="tell me everything")

    database = Database([])
    criteria, events = search_historical_events(
        database,
        "Tell me everything",
        llm=EchoingLLM()
    )

    assert criteria == HistoricalSearchCriteria()
    assert events == []
    assert not database.calls


def test_ungrounded_llm_criteria_are_not_used():
    class InventingLLM:
        def invoke(self, question):
            return HistoricalSearchCriteria(
                object_query="blue Ford",
                zone="garage",
                activity="entering",
                start_time=datetime(2026, 1, 1),
                end_time=datetime(2026, 1, 2)
            )

    criteria = parse_historical_query("Tell me everything", llm=InventingLLM())

    assert criteria == HistoricalSearchCriteria()


def test_no_matching_records_are_returned_as_empty():
    database = Database([])
    _, events = search_historical_events(database, "Find person near garage")
    assert events == []
