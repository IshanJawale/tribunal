"""Case loading (spec 4.2): C3 and the 2 + 2 + 3 role rule."""

import json
import shutil

import pytest

from tribunal.case import Case, CaseError, case_for, load_case
from tribunal.contracts import ChargeSheet

CASE_ID = "TRB-JS-001"
ADVOCATES = {"jon-snow", "tyrion-lannister", "daenerys-targaryen", "grey-worm"}
JUDGES = {"judge-a", "judge-b", "judge-c"}
CORE_FILES = {"charge_sheet.json", "roles.json"}


@pytest.fixture
def cases(tmp_path, case_dir):
    """A private copy of the cases folder: <tmp>/cases/TRB-JS-001."""
    shutil.copytree(case_dir, tmp_path / "cases" / CASE_ID)
    return tmp_path / "cases"


def profile_files(folder):
    return [p for p in folder.rglob("*") if p.is_file() and p.name not in CORE_FILES]


def edit_roles(cases, change):
    path = cases / CASE_ID / "roles.json"
    roles = json.loads(path.read_text("utf-8"))
    path.write_text(json.dumps(change(roles)), "utf-8")


def sheet(sheet_dict):
    return ChargeSheet.model_validate(sheet_dict)


# ---- loading a good case -------------------------------------------------------


def test_load_case_returns_four_advocates_and_three_judges(case_dir):
    case = load_case(case_dir)
    assert isinstance(case, Case)
    assert isinstance(case.advocates, tuple) and isinstance(case.judges, tuple)
    assert {r.id for r in case.advocates} == ADVOCATES
    assert {r.id for r in case.judges} == JUDGES
    assert case.charge_sheet.case_id == CASE_ID


def test_load_case_roles_have_kind_side_and_a_profile(case_dir):
    case = load_case(case_dir)
    assert all(r.kind == "advocate" for r in case.advocates)
    assert all(r.kind == "judge" and r.side is None for r in case.judges)
    sides = sorted(r.side for r in case.advocates)
    assert sides == ["defence", "defence", "prosecution", "prosecution"]
    profiles = [r.profile for r in (*case.advocates, *case.judges)]
    assert all(isinstance(p, str) and p.strip() for p in profiles)
    assert len(set(profiles)) == 7


def test_case_for_pairs_the_submitted_sheet_with_the_case_profiles(cases, sheet_dict):
    sheet_dict["what_happened"] += " EDITED-BY-USER"
    case = case_for(sheet(sheet_dict), cases)
    assert "EDITED-BY-USER" in case.charge_sheet.what_happened
    assert {r.id for r in case.advocates} == ADVOCATES
    assert {r.id for r in case.judges} == JUDGES
    assert [r.profile for r in case.judges] == [
        r.profile for r in load_case(cases / CASE_ID).judges
    ]


# ---- C3: no profiles, no case --------------------------------------------------


def test_c3_unknown_case_id_is_rejected(cases, sheet_dict):
    sheet_dict["case_id"] = "TRB-XX-999"
    with pytest.raises(CaseError):
        case_for(sheet(sheet_dict), cases)


def test_c3_case_folder_without_profiles_is_rejected(cases, sheet_dict):
    for path in profile_files(cases / CASE_ID):
        path.unlink()
    with pytest.raises(CaseError):
        case_for(sheet(sheet_dict), cases)
    with pytest.raises(CaseError):
        load_case(cases / CASE_ID)


@pytest.mark.parametrize("role_id", sorted(ADVOCATES | JUDGES))
def test_c3_a_missing_profile_file_is_rejected(cases, sheet_dict, case_dir, role_id):
    role = next(
        r
        for r in (*load_case(case_dir).advocates, *load_case(case_dir).judges)
        if r.id == role_id
    )
    matches = [
        p
        for p in profile_files(cases / CASE_ID)
        if role.profile.strip() in p.read_text("utf-8")
    ]
    if len(matches) != 1:
        pytest.skip("cannot tell which file holds this profile")
    matches[0].unlink()
    with pytest.raises(CaseError):
        case_for(sheet(sheet_dict), cases)
    with pytest.raises(CaseError):
        load_case(cases / CASE_ID)


# ---- missing files -------------------------------------------------------------


def test_load_case_missing_folder_is_rejected(tmp_path):
    with pytest.raises(CaseError):
        load_case(tmp_path / "nope")


@pytest.mark.parametrize("name", sorted(CORE_FILES))
def test_missing_charge_sheet_or_roles_file_is_rejected(cases, name):
    (cases / CASE_ID / name).unlink()
    with pytest.raises(CaseError):
        load_case(cases / CASE_ID)


def test_missing_roles_file_is_rejected_by_case_for(cases, sheet_dict):
    (cases / CASE_ID / "roles.json").unlink()
    with pytest.raises(CaseError):
        case_for(sheet(sheet_dict), cases)


# ---- the 2 defence + 2 prosecution + 3 judges rule -----------------------------


def drop(role_id):
    return lambda roles: [r for r in roles if r["id"] != role_id]


def set_side(role_id, side):
    def change(roles):
        for r in roles:
            if r["id"] == role_id:
                r["side"] = side
        return roles

    return change


def add_judge(roles):
    return [*roles, {"id": "judge-d", "name": "Judge D", "kind": "judge", "side": None}]


BAD_ROLE_SETS = {
    "no-defence-2": drop("tyrion-lannister"),
    "no-prosecution-2": drop("grey-worm"),
    "no-judge-c": drop("judge-c"),
    "three-prosecution": set_side("jon-snow", "prosecution"),
    "three-defence": set_side("grey-worm", "defence"),
    "four-judges": add_judge,
}


@pytest.mark.parametrize("change", BAD_ROLE_SETS.values(), ids=BAD_ROLE_SETS.keys())
def test_wrong_role_mix_is_rejected_by_both_entry_points(cases, sheet_dict, change):
    edit_roles(cases, change)
    with pytest.raises(CaseError):
        load_case(cases / CASE_ID)
    with pytest.raises(CaseError):
        case_for(sheet(sheet_dict), cases)


@pytest.mark.parametrize("content", ["not json", "{}", "[]"])
@pytest.mark.parametrize("name", sorted(CORE_FILES))
def test_an_invalid_case_file_is_a_case_error(cases, name, content):
    (cases / CASE_ID / name).write_text(content, "utf-8")
    with pytest.raises(CaseError):
        load_case(cases / CASE_ID)
