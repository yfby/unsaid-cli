import pytest
from pydantic import ValidationError

from unsaid.models import Relationship, RewriteRequest, Scenario, Tone


def test_requires_a_draft_or_an_intent() -> None:
    with pytest.raises(ValidationError):
        RewriteRequest()


def test_accepts_a_draft_only() -> None:
    request = RewriteRequest(draft="No thanks.")
    assert request.draft == "No thanks."
    assert request.intent == ""


def test_accepts_an_intent_only() -> None:
    request = RewriteRequest(intent="decline the invitation")
    assert request.intent == "decline the invitation"


def test_whitespace_does_not_count_as_content() -> None:
    with pytest.raises(ValidationError):
        RewriteRequest(draft="   \n", intent="  ")


def test_other_selections_use_typed_descriptions() -> None:
    request = RewriteRequest(
        scenario=Scenario.OTHER,
        scenario_other="  asking my landlord\n to fix the heating  ",
        relationship=Relationship.OTHER,
        relationship_other="landlord",
        tone=Tone.OTHER,
        tone_other="warm but firm",
        intent="ask for a repair",
    )

    assert request.scenario_label == "asking my landlord to fix the heating"
    assert request.relationship_label == "landlord"
    assert request.tone_label == "warm but firm"


def test_other_without_description_falls_back_to_the_enum_value() -> None:
    request = RewriteRequest(scenario=Scenario.OTHER, intent="anything")

    assert request.scenario_label == "other"
