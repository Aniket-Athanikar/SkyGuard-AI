
import os

from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from skyguard.schemas import FrameInput, FrameAnalysis


# Load environment variables
load_dotenv()


def build_analyzer():
    """
    Initialize the configured language model.
    """

    api_key = os.getenv("LLM_API_KEY")
    base_url = os.getenv("LLM_BASE_URL")
    model_name = os.getenv("LLM_MODEL")

    if not api_key:
        raise ValueError("LLM_API_KEY is missing from .env")

    if not model_name:
        raise ValueError("LLM_MODEL is missing from .env")

    llm = ChatOpenAI(
        model=model_name,
        api_key=api_key,
        base_url=base_url or None,
        temperature=0
    )

    return llm.with_structured_output(FrameAnalysis)


def analyze_frame(
    frame: FrameInput,
    analyzer=None
) -> FrameAnalysis:
    """
    Analyze a simulated drone frame using an LLM.
    """

    if analyzer is None:
        analyzer = build_analyzer()

    system_prompt = """
    You are a drone security frame analysis assistant.

    Your task is to analyze the supplied frame description
    and extract objects and their observable activities.

    Rules:

    1. Identify people, vehicles, animals and other objects.
    2. Extract color and vehicle make/model only when stated
       or clearly supported by the input.
    3. Identify the location and activity.
    4. Do not invent missing information.
    5. If an attribute is unknown, use null where allowed.
    6. Do not classify someone as suspicious merely because
       they are present.
    7. Return a summary of the frame.
    8. Return an empty observations list if no relevant
       objects are identified.
    9. Confidence represents interpretation confidence
       based on the supplied description, not a measured
       computer-vision detection score.

    Return the result using the requested structured schema.
    """

    human_prompt = f"""
    Frame ID: {frame.frame_id}

    Timestamp: {frame.timestamp}

    Frame Description: {frame.description}

    Drone Location:
    Latitude: {frame.telemetry.latitude}
    Longitude: {frame.telemetry.longitude}
    Altitude: {frame.telemetry.altitude_m} metres
    Zone: {frame.telemetry.zone}
    """

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt)
    ]

    try:
        result = analyzer.invoke(messages)

        # Ensure the result belongs to the requested frame.
        result = result.model_copy(
            update={"frame_id": frame.frame_id}
        )

        return result

    except Exception as exc:
        raise RuntimeError(
            f"Frame {frame.frame_id} analysis failed: {exc}"
        ) from exc
