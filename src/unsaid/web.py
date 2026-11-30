"""Flask web interface for Unsaid: the same rewrite flow, in a browser."""

from __future__ import annotations

import os
from enum import Enum
from typing import TypeVar

from flask import Flask, render_template, request
from pydantic import ValidationError

from .config import ConfigError, has_api_key
from .models import Relationship, RewriteRequest, Scenario, Tone
from .service import ServiceError, rewrite

EnumT = TypeVar("EnumT", bound=Enum)
_FORM_FIELDS = (
    "scenario",
    "scenario_other",
    "relationship",
    "relationship_other",
    "tone",
    "tone_other",
    "draft",
    "intent",
)


def _choices(enum_type: type[EnumT]) -> list[str]:
    return [member.value for member in enum_type]


def _render(
    *,
    configured: bool,
    values: dict[str, str] | None = None,
    key_supplied: bool = False,
    error: str = "",
    result: str = "",
    status: int = 200,
):
    """Render the page, keeping the user's input but never echoing the key."""
    return (
        render_template(
            "index.html",
            values=values or {},
            scenarios=_choices(Scenario),
            relationships=_choices(Relationship),
            tones=_choices(Tone),
            default_scenario=Scenario.OTHER.value,
            default_relationship=Relationship.FRIEND.value,
            default_tone=Tone.BALANCED.value,
            configured=configured,
            key_supplied=key_supplied,
            error=error,
            result=result,
        ),
        status,
    )


def create_app() -> Flask:
    """Build the Flask app (also handy for tests and WSGI servers)."""
    app = Flask(__name__)

    @app.get("/")
    def index():
        return _render(configured=has_api_key())

    @app.post("/rewrite")
    def rewrite_message():
        values = {name: request.form.get(name, "") for name in _FORM_FIELDS}
        configured = has_api_key()
        # Only ask for a key when none is configured; ignore stray form values
        # when the key already comes from .env or the shell.
        explicit_key = "" if configured else request.form.get("api_key", "").strip()
        key_supplied = bool(explicit_key)

        # Check the key before calling Gemini, so a missing key gives a clear,
        # local error instead of an opaque API failure.
        if not configured and not key_supplied:
            return _render(
                configured=False,
                values=values,
                error="No Gemini API key found. Add GEMINI_API_KEY to .env "
                "(see .env.example), or paste a key in the form below.",
                status=400,
            )

        try:
            rewrite_request = RewriteRequest(
                scenario=Scenario(values["scenario"] or Scenario.OTHER.value),
                relationship=Relationship(
                    values["relationship"] or Relationship.FRIEND.value
                ),
                tone=Tone(values["tone"] or Tone.BALANCED.value),
                scenario_other=values["scenario_other"],
                relationship_other=values["relationship_other"],
                tone_other=values["tone_other"],
                draft=values["draft"],
                intent=values["intent"],
            )
        except ValidationError as exc:
            errors = exc.errors()
            message = (
                errors[0]["msg"] if errors else "Please check your input and try again."
            )
            return _render(
                configured=configured,
                values=values,
                key_supplied=key_supplied,
                error=message,
                status=400,
            )
        except ValueError:
            return _render(
                configured=configured,
                values=values,
                key_supplied=key_supplied,
                error="Please choose a valid scenario, relationship, and tone.",
                status=400,
            )

        try:
            result = rewrite(rewrite_request, api_key=explicit_key or None)
        except ConfigError as exc:
            return _render(
                configured=configured,
                values=values,
                key_supplied=key_supplied,
                error=str(exc),
                status=400,
            )
        except ServiceError as exc:
            return _render(
                configured=configured,
                values=values,
                key_supplied=key_supplied,
                error=str(exc),
                status=502,
            )

        return _render(
            configured=configured,
            values=values,
            key_supplied=key_supplied,
            result=result,
        )

    return app


def main() -> None:
    """Run the development server: uv run unsaid-web."""
    create_app().run(
        host=os.environ.get("FLASK_HOST", "127.0.0.1"),
        port=int(os.environ.get("FLASK_PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
