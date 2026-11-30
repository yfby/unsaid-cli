"""Data shapes for a Unsaid rewrite request and result."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Scenario(str, Enum):
    BOUNDARY = "boundary"
    DECLINE = "decline"
    DISAPPOINTMENT = "disappointment"
    OTHER = "other"


class Relationship(str, Enum):
    FRIEND = "friend"
    COLLEAGUE = "colleague"
    FAMILY = "family"
    ACQUAINTANCE = "acquaintance"
    OTHER = "other"


class Tone(str, Enum):
    GENTLE = "gentle"
    BALANCED = "balanced"
    DIRECT = "direct"
    OTHER = "other"


def _label(value: Enum, custom: str) -> str:
    """Use the typed-in value for 'other', keeping it on one prompt line."""
    cleaned = " ".join(custom.split())
    if value.value == "other" and cleaned:
        return cleaned
    return value.value


class RewriteRequest(BaseModel):
    """Everything the model needs to write one message."""

    scenario: Scenario = Scenario.OTHER
    relationship: Relationship = Relationship.FRIEND
    tone: Tone = Tone.BALANCED
    scenario_other: str = ""
    relationship_other: str = ""
    tone_other: str = ""
    draft: str = ""
    intent: str = ""

    @property
    def scenario_label(self) -> str:
        return _label(self.scenario, self.scenario_other)

    @property
    def relationship_label(self) -> str:
        return _label(self.relationship, self.relationship_other)

    @property
    def tone_label(self) -> str:
        return _label(self.tone, self.tone_other)

    @model_validator(mode="after")
    def has_something_to_say(self) -> RewriteRequest:
        if not self.draft.strip() and not self.intent.strip():
            raise ValueError("Provide a draft, an intent, or both.")
        return self


class RewriteResult(BaseModel):
    """Only the message is returned; no commentary leaks into the output."""

    rewritten_message: str = Field(
        description="The final message, ready to copy and send."
    )
