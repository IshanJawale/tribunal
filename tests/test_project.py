"""The gate needs at least one test before there is code to test."""

import json
from pathlib import Path

CASE = Path(__file__).parent.parent / "cases" / "TRB-JS-001"


def test_every_role_of_the_case_has_a_profile():
    roles = json.loads((CASE / "roles.json").read_text(encoding="utf-8"))
    assert len(roles) == 7
    for role in roles:
        assert (CASE / "profiles" / f"{role['id']}.md").stat().st_size > 0
