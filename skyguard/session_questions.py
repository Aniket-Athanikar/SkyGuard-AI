import json
import os


def build_session_evidence(database, session_id):
    """Retrieve only persisted records belonging to one monitoring session."""

    return {
        "session_id": session_id,
        "summary": database.get_session_summary(session_id),
        "frames": database.search_frames(session_id=session_id),
        "objects": database.get_tracked_objects(session_id),
        "alerts": database.get_alerts(session_id),
    }


def fallback_answer(question, evidence):
    """Answer common questions from evidence when the AI provider is unavailable."""

    lowered = question.lower()
    objects = evidence["objects"]
    alerts = evidence["alerts"]
    frames = evidence["frames"]

    if not frames:
        return "No persisted monitoring data is available for this session."

    if "suspicious" in lowered or "alert" in lowered:
        if not alerts:
            return "No security alerts were generated for this session."
        return "Security alerts: " + "; ".join(
            f"{alert['severity']}: {alert['title']}"
            for alert in alerts
        ) + "."

    if "object" in lowered or "detect" in lowered:
        if not objects:
            return "No tracked objects are available for this session."
        return "Detected objects: " + "; ".join(
            f"{obj['object_type']} — {obj['description']}"
            for obj in objects
        ) + "."

    if "vehicle" in lowered and "enter" in lowered:
        vehicles = [obj for obj in objects if obj["object_type"] == "vehicle"]
        entries = sum(obj["entry_count"] for obj in vehicles)
        return f"Vehicles recorded {entries} property entries in this session."

    if "zone" in lowered:
        zone_counts = {}
        for frame in frames:
            zone_counts[frame["zone"]] = zone_counts.get(frame["zone"], 0) + 1
        busiest_zone = max(zone_counts, key=zone_counts.get)
        return (
            f"{busiest_zone} had the most activity with "
            f"{zone_counts[busiest_zone]} frames."
        )

    if "night" in lowered:
        night_frames = [
            frame for frame in frames
            if frame["timestamp"].hour >= 22 or frame["timestamp"].hour < 6
        ]
        if not night_frames:
            return "No overnight frames were recorded for this session."
        return f"{len(night_frames)} overnight frames were recorded in this session."

    if evidence["summary"]:
        return evidence["summary"]

    return "The available session data does not contain enough information to answer that question."


def answer_session_question(question, evidence, llm=None):
    """Generate a grounded answer and fall back safely when AI is unavailable."""

    if not question.strip():
        return "Please enter a question about the selected monitoring session."

    fallback = fallback_answer(question, evidence)

    if not evidence["frames"]:
        return fallback

    try:
        if llm is None:
            from langchain_core.messages import HumanMessage, SystemMessage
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
            )
            result = llm.invoke([
                SystemMessage(content=(
                    "Answer only from the provided monitoring-session evidence. "
                    "If the evidence does not answer the question, say so clearly."
                )),
                HumanMessage(content=(
                    f"Question: {question}\n"
                    f"Evidence: {json.dumps(evidence, default=str)}"
                ))
            ])
        else:
            result = llm.invoke({"question": question, "evidence": evidence})

        content = getattr(result, "content", result)

        if isinstance(content, str) and content.strip():
            return content.strip()
    except Exception:
        pass

    return fallback
