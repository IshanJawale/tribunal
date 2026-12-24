"""The key and the models, from specs/specification.md 4.5 (C16, C23, C26)."""

import json

import pytest

from tribunal.config import NotConfigured, api_key_from_env, load_versions

ROLES = ["jon-snow", "grey-worm", "judge-a", "judge-b"]
SEVERAL = {role: f"maker/{role}" for role in ROLES}


@pytest.fixture
def load(tmp_path):
    def write_and_load(**changes):
        path = tmp_path / "models.json"
        data = {"version_1": "maker/one", "version_2": SEVERAL, **changes}
        path.write_text(json.dumps(data), encoding="utf-8")
        return load_versions(path, ROLES)

    return write_and_load


def test_c23_the_key_is_read_from_the_environment():
    assert api_key_from_env({"OPENROUTER_API_KEY": " key "}) == "key"


@pytest.mark.parametrize("env", [{}, {"OPENROUTER_API_KEY": "  "}])
def test_c23_a_missing_or_blank_key_is_named(env):
    with pytest.raises(NotConfigured, match="OPENROUTER_API_KEY"):
        api_key_from_env(env)


def test_c25_version_1_puts_one_model_in_every_seat(load):
    assert load()[1] == dict.fromkeys(ROLES, "maker/one")


def test_c25_version_2_gives_each_seat_its_own_model(load):
    assert load()[2] == SEVERAL


@pytest.mark.parametrize(
    "same", ["maker/judge-a", "maker/judge-a:free", "Maker/Judge-A "]
)
def test_c26_a_repeated_model_in_version_2_is_refused(load, same):
    with pytest.raises(ValueError, match="maker/judge-a"):
        load(version_2={**SEVERAL, "judge-b": same})


@pytest.mark.parametrize("blank", ["", "  ", None])
def test_c26_a_seat_without_a_model_is_refused(load, blank):
    with pytest.raises(ValueError, match="judge-b"):
        load(version_2={**SEVERAL, "judge-b": blank})
    with pytest.raises(ValueError, match="version_1"):
        load(version_1=blank)


def test_c26_a_missing_or_unknown_role_is_refused(load):
    with pytest.raises(ValueError, match="version_2"):
        load(version_2={r: m for r, m in SEVERAL.items() if r != "judge-b"})
    with pytest.raises(ValueError, match="version_2"):
        load(version_2={**SEVERAL, "judge-z": "maker/z"})
