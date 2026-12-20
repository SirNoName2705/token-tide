import os
import re
import tomllib
from datetime import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


AGY_GEMINI_MODELS = ("gemini-helium-low", "gemini-4-hydrogen-low")
LEGACY_AGY_PREFERENCES = ("*flash-low", "gpt-oss-*", "*sonnet*-low", "*-low", "*")
DEFAULT_AGY_PREFERENCES = (*AGY_GEMINI_MODELS, *LEGACY_AGY_PREFERENCES)


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Target(Settings):
    provider: Literal["all", "agy", "codex"] = "all"
    time: time
    desired_remaining: int = Field(ge=0, le=18000)
    hold_before: int = Field(ge=0, lt=86400)

    @field_validator("desired_remaining", "hold_before", mode="before")
    @classmethod
    def seconds(cls, value):
        match = re.fullmatch(r"(\d+)([hm]?)", str(value))
        if not match:
            raise ValueError("use a duration such as 1h or 30m")
        return int(match[1]) * (60 if match[2] == "m" else 3600)


class Paths(Settings):
    agy_bin: str = "agy"
    codex_bin: str = "codex"


class Preferences(Settings):
    agy: list[str] = list(DEFAULT_AGY_PREFERENCES)
    codex: list[str] = ["gpt-6-luna", "*-luna", "*-sol", "*"]

    @field_validator("agy")
    @classmethod
    def update_agy_defaults(cls, patterns):
        # HAOS installations and copied config files can contain the old defaults.
        if tuple(patterns) == LEGACY_AGY_PREFERENCES:
            return list(DEFAULT_AGY_PREFERENCES)
        return patterns


class Config(Settings):
    paths: Paths = Paths()
    preferences: Preferences = Preferences()
    targets: list[Target] = [
        Target(time="09:00", desired_remaining="1h", hold_before="3h")
    ]
    poll_interval_minutes: int = Field(default=15, gt=0)
    retrigger_5h_on_expiry: bool = True
    retrigger_weekly_immediately: bool = True


def xdg(variable, fallback):
    return Path(os.environ.get(variable) or Path.home() / fallback) / "ttide"


def read_config(path):
    with path.open("rb") as stream:
        return Config.model_validate(tomllib.load(stream))
