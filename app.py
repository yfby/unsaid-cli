"""Vercel entrypoint for the Unsaid Flask app."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the src-layout package is importable when deployed without installing.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from unsaid.web import create_app  # noqa: E402

app = create_app()
