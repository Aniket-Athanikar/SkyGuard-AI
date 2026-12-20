import os
import re
from datetime import datetime, timedelta

from pydantic import BaseModel


class HistoricalSearchCriteria(BaseModel):
    object_query: str | None = None
    zone: str | None = None
    activity: str | None = None
    alert_query: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None


KNOWN_ZONES = {
    "main_gate",
    "garage",
    "driveway",
    "restricted_area",
}


def normalize_zone(value: str | None) -> str | None:
    if not value:
        return None

    normalized = re.sub(r"[\s-]+", "_", value.lower().strip())

    return normalized if normalized in KNOWN_ZONES else None


def has_explicit_time_reference(text: str) -> bool:
    return bool(re.search(
        r"last night|today|yesterday|\d{4}-\d{2}-\d{2}|\bbetween\b|\bbefore\b|\bafter\b",
        text
    ))


def has_meaningful_search_intent(question: str) -> bool:
    """Require an event-search signal before accepting any extracted criteria."""

    text = question.lower()
    searchable_terms = (
        "person", "vehicle", "truck", "car", "ford", "blue", "white",
        "main gate", "main-gate", "main_gate", "garage", "driveway",
        "restricted area", "restricted_area", "alert", "suspicious",
        "enter", "leave", "park", "stand", "wait", "last night",
        "today", "yesterday",
    )

    return any(term in text for term in searchable_terms) or has_explicit_time_reference(text)


def ground_llm_criteria(question, llm_criteria, fallback):
    """Keep only LLM criteria that the user's actual question supports."""

    text = question.lower()
    grounded = HistoricalSearchCriteria.model_validate(llm_criteria)
    grounded.zone = normalize_zone(grounded.zone)

    if grounded.zone and grounded.zone.replace("_", " ") not in text:
        grounded.zone = None

    if grounded.activity:
        stem = grounded.activity.lower().rstrip("ing")
        if not stem or stem not in text:
            grounded.activity = None

    if grounded.object_query:
        tokens = re.findall(r"[a-z0-9]+", grounded.object_query.lower())
        tokens = [token for token in tokens if token in text]
        grounded.object_query = " ".join(tokens) or None

    if grounded.alert_query and not (
        "alert" in text or "suspicious" in text
    ):
        grounded.alert_query = None

    if not has_explicit_time_reference(text):
        grounded.start_time = None
        grounded.end_time = None

    # Deterministic parsing provides authoritative handling for known phrases.
    for field in ("object_query", "zone", "activity", "alert_query", "start_time", "end_time"):
        if getattr(fallback, field) is not None:
            setattr(grounded, field, getattr(fallback, field))

    return grounded


def fallback_parse_query(question, now=None):
    """Conservatively parse common historical-search phrases without inventing dates."""

    text = question.lower().strip()
    zone_text = re.sub(r"[_-]+", " ", text)
    criteria = HistoricalSearchCriteria()
    now = now or datetime.now()

    for zone in KNOWN_ZONES:
        if zone.replace("_", " ") in zone_text or zone in text:
            criteria.zone = normalize_zone(zone)
            break

    activities = ["entering", "leaving", "parking", "standing", "waiting"]
    for activity in activities:
        if activity[:-3] in text or activity in text:
            criteria.activity = activity
            break

    if "suspicious" in text or "alert" in text:
        criteria.alert_query = "suspicious"

    object_terms = []
    for term in ["person", "vehicle", "truck", "car", "ford", "blue", "white"]:
        if term in text:
            object_terms.append(term)
    if object_terms:
        criteria.object_query = " ".join(object_terms)

    if "last night" in text:
        previous_day = (now - timedelta(days=1)).date()
        criteria.start_time = datetime.combine(previous_day, datetime.min.time()).replace(hour=22)
        criteria.end_time = datetime.combine(now.date(), datetime.min.time()).replace(hour=6)

    return criteria


def parse_historical_query(question, now=None, llm=None):
    if not question.strip():
        return HistoricalSearchCriteria()

    if not has_meaningful_search_intent(question):
        return HistoricalSearchCriteria()

    fallback = fallback_parse_query(question, now=now)

    try:
        if llm is None:
            from langchain_openai import ChatOpenAI

            api_key = os.getenv("LLM_API_KEY")
            model_name = os.getenv("LLM_MODEL")
            if not api_key or not model_name:
                return fallback
            llm = ChatOpenAI(
                model=model_name,
                api_key=api_key,
                base_url=os.getenv("LLM_BASE_URL") or None,
                temperature=0
            ).with_structured_output(HistoricalSearchCriteria)

        result = llm.invoke(question)
        return ground_llm_criteria(question, result, fallback)
    except Exception:
        return fallback


def search_historical_events(database, question, session_id=None, now=None, llm=None):
    criteria = parse_historical_query(question, now=now, llm=llm)

    if not any(criteria.model_dump().values()):
        return criteria, []

    events = database.search_historical_events(
        object_query=criteria.object_query,
        zone=criteria.zone,
        activity=criteria.activity,
        start_time=criteria.start_time,
        end_time=criteria.end_time,
        session_id=session_id,
    )

    if criteria.alert_query:
        needle = criteria.alert_query.lower()
        events = [
            event for event in events
            if needle in (event.get("alert_title") or "").lower()
            or needle in (event.get("alert_description") or "").lower()
            or needle in (event.get("alert_rule_name") or "").lower()
        ]

    return criteria, events
