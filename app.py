"""Entry point for Vercel and for local runs: `uv run --env-file .env uvicorn app:app`."""

import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from tribunal.case import load_case  # noqa: E402
from tribunal.config import load_versions  # noqa: E402
from tribunal.web import DEFAULT_CASE, connect_from_env, create_app  # noqa: E402

case = load_case(ROOT / "cases" / DEFAULT_CASE)
versions = load_versions(
    ROOT / "models.json", [role.id for role in (*case.advocates, *case.judges)]
)
app = create_app(ROOT / "cases", connect_from_env, versions)
