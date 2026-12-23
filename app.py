"""Entry point for Vercel and for local runs: `uv run --env-file .env uvicorn app:app`."""

import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from tribunal.web import connect_from_env, create_app  # noqa: E402

app = create_app(ROOT / "cases", connect_from_env)
