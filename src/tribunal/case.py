"""A case: one charge sheet and the seven written roles that examine it."""

from pathlib import Path
from typing import Literal

from pydantic import TypeAdapter, ValidationError

from tribunal.contracts import ChargeSheet, Contract, Text


class CaseError(ValueError):
    """The case cannot be run as it is written."""


class Role(Contract):
    id: Text
    name: Text
    kind: Literal["advocate", "judge"]
    side: Literal["defence", "prosecution"] | None
    profile: Text


class Case(Contract):
    charge_sheet: ChargeSheet
    advocates: tuple[Role, ...]
    judges: tuple[Role, ...]


def load_case(case_dir: Path) -> Case:
    sheet = _read(case_dir / "charge_sheet.json")
    try:
        return _with_roles(ChargeSheet.model_validate_json(sheet), case_dir)
    except ValidationError as error:
        raise CaseError(f"{case_dir.name} is not valid: {error}") from None


def case_for(sheet: ChargeSheet, cases_dir: Path) -> Case:
    """Pair a submitted sheet with the profiles written for its case ID."""
    case_dir = cases_dir / sheet.case_id
    if not case_dir.is_dir():
        raise CaseError(f"No advocates or judges are written for case {sheet.case_id}")
    try:
        return _with_roles(sheet, case_dir)
    except ValidationError as error:
        raise CaseError(f"{case_dir.name} is not valid: {error}") from None


def _with_roles(sheet: ChargeSheet, case_dir: Path) -> Case:
    entries = TypeAdapter(list[dict]).validate_json(_read(case_dir / "roles.json"))
    roles = [
        Role(**entry, profile=_read(case_dir / "profiles" / f"{entry.get('id')}.md"))
        for entry in entries
    ]
    bench = sorted(f"{role.kind}/{role.side}" for role in roles)
    if bench != ["advocate/defence"] * 2 + ["advocate/prosecution"] * 2 + [
        "judge/None"
    ] * 3:
        raise CaseError(
            f"{case_dir.name} needs 2 defence advocates, 2 prosecution advocates "
            "and 3 judges"
        )
    if len({role.id for role in roles}) != len(roles):
        raise CaseError(f"{case_dir.name} uses a role ID twice")
    return Case(
        charge_sheet=sheet,
        advocates=tuple(r for r in roles if r.kind == "advocate"),
        judges=tuple(r for r in roles if r.kind == "judge"),
    )


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        raise CaseError(f"{path.parent.name}/{path.name} is missing") from None
