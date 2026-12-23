"""Shared fixtures. Written from specs/specification.md only."""

import asyncio
import copy
import json
from pathlib import Path

import pytest

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"
CASE_DIR = CASES_DIR / "TRB-JS-001"
ADVOCATE_IDS = ("jon-snow", "tyrion-lannister", "daenerys-targaryen", "grey-worm")
JUDGE_IDS = ("judge-a", "judge-b", "judge-c")


@pytest.fixture
def case_dir() -> Path:
    return CASE_DIR


@pytest.fixture
def cases_dir() -> Path:
    return CASES_DIR


@pytest.fixture
def sheet_dict() -> dict:
    """A fresh, valid charge sheet (section 4.1) as a plain dict."""
    return copy.deepcopy(json.loads((CASE_DIR / "charge_sheet.json").read_text("utf-8")))


@pytest.fixture
def advocate_payload():
    """Factory for a valid AdvocateArgument payload; `tag` is put in every text."""

    def make(tag: str = "t", **overrides) -> dict:
        payload = {
            "position": f"{tag} position.",
            "argument": [f"{tag} point {i}" for i in (1, 2, 3)],
            "strongest_point_against": {
                "point": f"{tag} against",
                "answer": f"{tag} reply",
            },
            "doubt": f"{tag} doubt",
            "closing": f"{tag} closing",
        }
        return {**payload, **overrides}

    return make


@pytest.fixture
def judge_payload():
    """Factory for a valid JudgeRuling payload; `tag` is put in every text."""

    def make(tag: str = "t", verdict: str = "JUSTIFIED", **overrides) -> dict:
        payload = {
            "verdict": verdict,
            "main_principle": f"{tag} principle",
            "reasons": [f"{tag} reason 1", f"{tag} reason 2"],
            "strongest_objection": {
                "point": f"{tag} objection",
                "answer": f"{tag} reply",
            },
            "doubt": f"{tag} doubt",
        }
        return {**payload, **overrides}

    return make


@pytest.fixture
def marked_case():
    """The real case, but every profile and the sheet carry a unique ASCII marker."""
    from tribunal.case import Case, Role, load_case
    from tribunal.contracts import ChargeSheet

    case = load_case(CASE_DIR)

    def mark(role):
        return Role(
            id=role.id,
            name=role.name,
            kind=role.kind,
            side=role.side,
            profile=f"PROF-{role.id}-X",
        )

    data = case.charge_sheet.model_dump()
    data["what_happened"] += " SHEET-MARK"
    return Case(
        charge_sheet=ChargeSheet.model_validate(data),
        advocates=tuple(mark(r) for r in case.advocates),
        judges=tuple(mark(r) for r in case.judges),
    )


@pytest.fixture
def fake_client(advocate_payload, judge_payload):
    """Class of fake clients with the `call` signature of ModelClient (section 4.3).

    failures: role_id -> number of leading attempts that raise ModelCallError(outcome).
    delays: role_id -> seconds slept inside the call (to expose ordering).
    """
    from tribunal.model_client import ModelCallError

    verdicts = {
        "judge-a": "JUSTIFIED",
        "judge-b": "NOT JUSTIFIED",
        "judge-c": "JUSTIFIED",
    }

    class FakeClient:
        def __init__(self, failures=None, outcome="malformed", delays=None):
            self.failures = failures or {}
            self.outcome = outcome
            self.delays = delays or {}
            self.calls: list[dict] = []
            self.events: list[tuple[str, str]] = []

        def attempts(self, role_id):
            return [c["attempt"] for c in self.calls if c["role_id"] == role_id]

        async def call(
            self, *, run_id, role_id, attempt, model, messages, contract, timeout_s=None
        ):
            self.calls.append(
                dict(
                    run_id=run_id,
                    role_id=role_id,
                    attempt=attempt,
                    model=model,
                    messages=messages,
                    contract=contract,
                    timeout_s=timeout_s,
                )
            )
            self.events.append(("start", role_id))
            delay = self.delays.get(role_id, 0.01)
            if timeout_s is not None and delay > timeout_s:  # as the real client (C22)
                await asyncio.sleep(timeout_s)
                raise ModelCallError("timeout", "The model did not answer in time")
            await asyncio.sleep(delay)
            self.events.append(("end", role_id))
            if attempt <= self.failures.get(role_id, 0):
                raise ModelCallError(self.outcome, f"{role_id} failed on purpose")
            if role_id in verdicts:
                return contract.model_validate(
                    judge_payload(f"RULE-{role_id}-X", verdicts[role_id])
                )
            return contract.model_validate(advocate_payload(f"ARG-{role_id}-X"))

    return FakeClient
