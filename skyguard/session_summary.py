import os

from skyguard.schemas import FrameAnalysis, SecurityAlert, SessionContext


def fallback_session_summary(
    context: SessionContext,
    analyses: list[FrameAnalysis],
    alerts: list[SecurityAlert]
) -> str:
    """Produce a grounded summary when the configured AI provider is unavailable."""

    if not analyses:
        return "No frames were processed in this monitoring session."

    objects = ", ".join(
        f"{obj.object_type}: {obj.description}"
        for obj in context.objects
    ) or "no tracked objects"
    zones = ", ".join(sorted({obj.current_zone for obj in context.objects}))
    alert_text = ", ".join(
        f"{alert.severity}: {alert.title}" for alert in alerts
    ) or "no security alerts"

    return (
        f"Processed {len(analyses)} frames. Detected {objects}. "
        f"Notable zones: {zones or 'none'}. Security alerts: {alert_text}."
    )


def generate_session_summary(
    context: SessionContext,
    analyses: list[FrameAnalysis],
    alerts: list[SecurityAlert],
    summarizer=None
) -> str:
    """Generate one concise AI summary from completed session artifacts."""

    fallback = fallback_session_summary(context, analyses, alerts)

    if not analyses:
        return fallback

    try:
        if summarizer is None:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_openai import ChatOpenAI

            api_key = os.getenv("LLM_API_KEY")
            model_name = os.getenv("LLM_MODEL")

            if not api_key or not model_name:
                return fallback

            summarizer = ChatOpenAI(
                model=model_name,
                api_key=api_key,
                base_url=os.getenv("LLM_BASE_URL") or None,
                temperature=0
            )
            messages = [
                SystemMessage(content=(
                    "Summarize this completed drone security session concisely. "
                    "Cover activity, objects, movements, zones, and alerts. "
                    "Use only the supplied facts."
                )),
                HumanMessage(content=(
                    f"Frame summaries: {[analysis.summary for analysis in analyses]}\n"
                    f"Tracked objects: {[obj.model_dump(mode='json') for obj in context.objects]}\n"
                    f"Alerts: {[alert.model_dump(mode='json') for alert in alerts]}"
                ))
            ]
            result = summarizer.invoke(messages)
        else:
            result = summarizer.invoke({
                "analyses": analyses,
                "objects": context.objects,
                "alerts": alerts,
            })

        content = getattr(result, "content", result)

        if isinstance(content, str) and content.strip():
            return content.strip()
    except Exception:
        pass

    return fallback
