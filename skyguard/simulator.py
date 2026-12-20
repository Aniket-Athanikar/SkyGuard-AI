
import json
from pathlib import Path

from skyguard.schemas import FrameInput


PROJECT_ROOT = Path(__file__).resolve().parent.parent

SCENARIO_PATH = PROJECT_ROOT / "data" / "demo_scenario.json"


def load_demo_frames() -> list[FrameInput]:
    """
    Load simulated drone frames from the demo dataset.
    """

    with open(SCENARIO_PATH, "r", encoding="utf-8") as file:
        raw_frames = json.load(file)

    frames = [
        FrameInput.model_validate(frame)
        for frame in raw_frames
    ]

    return frames


def get_frame_count() -> int:
    """
    Return the total number of simulated frames.
    """

    return len(load_demo_frames())
