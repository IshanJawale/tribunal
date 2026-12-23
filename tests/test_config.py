"""settings_from_env, from specs/specification.md 4.5 (C23, C16)."""

import pytest

from tribunal.config import NotConfigured, settings_from_env

KEY = "sk-secret-value-123"
# The specification does not name the key variable; set the likely names.
KEY_VARS = ("OPENROUTER_API_KEY", "TRIBUNAL_API_KEY")
ROLES = ("jon-snow", "grey-worm", "judge-a", "judge-b")


def env_with_key(**extra):
    return {**dict.fromkeys(KEY_VARS, KEY), **extra}


def role_var(role_id):
    return "TRIBUNAL_MODEL_" + role_id.upper().replace("-", "_")


def refusal(env):
    with pytest.raises(NotConfigured) as caught:
        settings_from_env(env, ROLES)
    message = str(caught.value)
    assert KEY not in message  # C16
    return message


def test_c23_one_model_setting_covers_every_role():
    settings = settings_from_env(env_with_key(TRIBUNAL_MODEL="base"), ROLES)
    assert settings.api_key == KEY
    assert settings.models == dict.fromkeys(ROLES, "base")


@pytest.mark.parametrize("role_id", ["judge-a", "jon-snow"])
def test_c23_a_role_setting_overrides_only_that_role(role_id):
    env = env_with_key(TRIBUNAL_MODEL="base", **{role_var(role_id): "special"})
    models = settings_from_env(env, ROLES).models
    assert models == {**dict.fromkeys(ROLES, "base"), role_id: "special"}


def test_c23_role_settings_alone_are_enough():
    env = env_with_key(**{role_var(r): f"m-{r}" for r in ROLES})
    assert settings_from_env(env, ROLES).models == {r: f"m-{r}" for r in ROLES}


@pytest.mark.parametrize("blank", [None, "", "   "])
def test_c23_a_missing_or_blank_key_is_named(blank):
    env = {"TRIBUNAL_MODEL": "base"}
    if blank is not None:
        env.update(dict.fromkeys(KEY_VARS, blank))
    assert "key" in refusal(env).lower()


@pytest.mark.parametrize("blank", [None, "", "   "])
def test_c23_a_missing_or_blank_model_for_one_role_is_named(blank):
    env = env_with_key(**{role_var(r): "m" for r in ROLES if r != "judge-b"})
    if blank is not None:
        env["TRIBUNAL_MODEL"] = blank
        env[role_var("judge-b")] = blank
    message = refusal(env)
    assert any(n in message for n in (role_var("judge-b"), "judge-b", "TRIBUNAL_MODEL"))


def test_c23_an_empty_environment_is_not_configured():
    refusal({})
