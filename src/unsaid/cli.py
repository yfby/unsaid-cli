"""Command-line interface: interactive by default, flags for one-shot use."""

from __future__ import annotations

import argparse
import sys
from enum import Enum
from typing import TypeVar

from .config import DEFAULT_MODEL, ConfigError
from .models import Relationship, RewriteRequest, Scenario, Tone
from .service import ServiceError, rewrite

EnumT = TypeVar("EnumT", bound=Enum)


def _input(prompt: str) -> str:
    """Prompt on stderr so stdout stays reserved for the final message."""
    print(prompt, end="", file=sys.stderr, flush=True)
    return input()


def _custom(label: str) -> str:
    """Ask what an explicitly chosen 'other' means."""
    while True:
        answer = _input(f"Describe {label} (what 'other' means): ").strip()
        if answer:
            return answer
        print(f"Please describe {label}.", file=sys.stderr)


def _select(
    label: str, enum_type: type[EnumT], default: EnumT
) -> tuple[EnumT, str]:
    """Return the choice and its custom text (empty unless 'other' was typed)."""
    options = ", ".join(member.value for member in enum_type)
    while True:
        answer = _input(f"{label} [{options}] ({default.value}): ").strip().lower()
        if not answer:
            return default, ""
        try:
            value = enum_type(answer)
        except ValueError:
            print(f"Please choose one of: {options}", file=sys.stderr)
            continue
        return value, _custom(label.lower()) if value.value == "other" else ""


def _read_draft() -> str:
    print(
        "Draft (paste it, then press Enter on an empty line; "
        "leave blank to write from scratch):",
        file=sys.stderr,
    )
    lines: list[str] = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if not line.strip():
            break
        lines.append(line)
    return "\n".join(lines).strip()


def _interactive_request(args: argparse.Namespace) -> RewriteRequest:
    print("Unsaid: describe what you want to say.\n", file=sys.stderr)
    scenario, scenario_other = _select(
        "Scenario", Scenario, args.scenario or Scenario.OTHER
    )
    relationship, relationship_other = _select(
        "Relationship", Relationship, args.relationship or Relationship.FRIEND
    )
    tone, tone_other = _select("Tone", Tone, args.tone or Tone.BALANCED)

    draft = _read_draft()
    if draft:
        intent = _input("Anything to add or change? (optional): ").strip()
    else:
        while True:
            intent = _input("What do you want to say? (situation and goal): ").strip()
            if intent:
                break
            print("Please describe what you want to say.", file=sys.stderr)

    return RewriteRequest(
        scenario=scenario,
        relationship=relationship,
        tone=tone,
        scenario_other=scenario_other,
        relationship_other=relationship_other,
        tone_other=tone_other,
        draft=draft,
        intent=intent,
    )


def _one_shot_request(args: argparse.Namespace) -> RewriteRequest:
    return RewriteRequest(
        scenario=args.scenario or Scenario.OTHER,
        relationship=args.relationship or Relationship.FRIEND,
        tone=args.tone or Tone.BALANCED,
        scenario_other=args.scenario_other or "",
        relationship_other=args.relationship_other or "",
        tone_other=args.tone_other or "",
        draft=args.draft or "",
        intent=args.intent or "",
    )


def _choices(enum_type: type[Enum]) -> list[str]:
    return [member.value for member in enum_type]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="unsaid",
        description="Rewrite a delicate message so it lands the way you mean it.",
    )
    parser.add_argument("--draft", help="Message you want to polish (one-shot mode)")
    parser.add_argument(
        "--intent", help="What you actually want to say (one-shot mode)"
    )
    parser.add_argument(
        "--scenario",
        type=Scenario,
        choices=_choices(Scenario),
        help="boundary, decline, disappointment, or other",
    )
    parser.add_argument(
        "--relationship",
        type=Relationship,
        choices=_choices(Relationship),
        help="friend, colleague, family, acquaintance, or other",
    )
    parser.add_argument(
        "--tone",
        type=Tone,
        choices=_choices(Tone),
        help="gentle, balanced, direct, or other",
    )
    parser.add_argument("--scenario-other", help="Description when --scenario other")
    parser.add_argument(
        "--relationship-other", help="Description when --relationship other"
    )
    parser.add_argument("--tone-other", help="Description when --tone other")
    parser.add_argument(
        "--model",
        help=f"Gemini model to use (default: {DEFAULT_MODEL})",
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        request = (
            _one_shot_request(args)
            if args.draft is not None or args.intent is not None
            else _interactive_request(args)
        )
        message = rewrite(request, model=args.model)
    except (ConfigError, ServiceError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.", file=sys.stderr)
        return 130

    print(message)
    return 0
