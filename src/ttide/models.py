from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field


class Bucket(BaseModel):
    id: str
    window: Literal["5h", "weekly"]
    remaining_fraction: float = Field(ge=0, le=1)
    reset_time: AwareDatetime | None = None


class Group(BaseModel):
    name: str
    model: str | None
    buckets: list[Bucket] = Field(min_length=1)


class Credit(BaseModel):
    title: str
    expiresAt: AwareDatetime
    status: str


class Credits(BaseModel):
    availableCount: int
    credits: list[Credit]


class Snapshot(BaseModel):
    groups: list[Group]
    credits: Credits | None = None


class Observation(BaseModel):
    reset: int
    remaining: float
    triggered_until: int = 0


class State(BaseModel):
    observations: dict[str, Observation] = {}


class Decision(BaseModel):
    action: str
    next_check: datetime | None = None


class PlannedWindow(BaseModel):
    start: AwareDatetime
    end: AwareDatetime


class Report(BaseModel):
    planned_windows: dict[str, PlannedWindow] = {}
    providers: dict[str, Snapshot] = {}
    decisions: dict[str, Decision] = {}
    errors: dict[str, str] = {}
    warnings: list[str] = []
