
from typing import Literal
from datetime import datetime
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator



class Telemetry(BaseModel):
    latitude: float
    longitude: float
    altitude_m: float = Field(ge=0)
    zone: str


class FrameInput(BaseModel):
    frame_id: int
    timestamp: datetime
    description: str
    telemetry: Telemetry


class ObjectObservation(BaseModel):
    object_type: Literal[
        "person",
        "vehicle",
        "animal",
        "other"
    ]

    description: str = Field(
        description="Description of the observed object"
    )

    color: str | None = None

    make_model: str | None = None

    location: str

    activity: str = Field(
        description="Observed activity, such as entering, "
                    "leaving, standing or parking"
    )

    confidence: float = Field(
        ge=0,
        le=1,
        description="Estimated interpretation confidence"
    )


class FrameAnalysis(BaseModel):
    frame_id: int

    summary: str

    observations: list[ObjectObservation]


class ObjectActivityEvent(BaseModel):
    timestamp: datetime
    frame_id: int
    zone: str
    activity: str


class TrackedObject(BaseModel):
    object_id: str

    object_type: str

    description: str

    color: str | None = None

    make_model: str | None = None

    current_zone: str

    first_seen: datetime

    last_seen: datetime

    observation_count: int = 1

    entry_count: int = 0

    exit_count: int = 0

    frame_ids: list[int] = Field(default_factory=list)

    activities: list[ObjectActivityEvent] = Field(default_factory=list)

    last_activity: str = ""

    @field_validator("activities", mode="before")
    @classmethod
    def convert_legacy_activities(cls, value):
        if not value:
            return []

        return [
            item if isinstance(item, dict) else {
                "timestamp": datetime.min,
                "frame_id": 0,
                "zone": "",
                "activity": item,
            }
            for item in value
        ]


class SessionContext(BaseModel):
    session_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    objects: list[TrackedObject] = Field(
        default_factory=list
    )

    processed_frame_ids: list[int] = Field(
        default_factory=list
    )


class SecurityAlert(BaseModel):

    alert_id: str

    rule_name: str

    severity: Literal[
        "low",
        "medium",
        "high",
        "critical"
    ]

    title: str

    description: str

    timestamp: datetime

    zone: str

    related_object_id: str | None = None

    related_frame_ids: list[int] = Field(
        default_factory=list
    )

    status: Literal[
        "active",
        "acknowledged",
        "resolved"
    ] = "active"
