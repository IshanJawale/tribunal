"""The key comes from the environment, and the models from `models.json`."""

import json
from collections.abc import Iterable, Mapping
from pathlib import Path

Versions = Mapping[int, Mapping[str, str]]


class NotConfigured(RuntimeError):
    """The app cannot run. The message names what is missing and never a value."""


def api_key_from_env(env: Mapping[str, str]) -> str:
    if key := (env.get("OPENROUTER_API_KEY") or "").strip():
        return key
    raise NotConfigured("Missing setting: OPENROUTER_API_KEY")


def load_versions(path: Path, role_ids: Iterable[str]) -> Versions:
    """Version 1 has one model in every seat, version 2 a different one in each (C26)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    role_ids = list(role_ids)
    one, seven = data.get("version_1"), data.get("version_2")
    if not _is_name(one):
        raise ValueError(f"{path.name}: version_1 must name a model")
    if not isinstance(seven, dict) or set(seven) != set(role_ids):
        raise ValueError(f"{path.name}: version_2 must have exactly {role_ids}")
    if blank := [r for r in role_ids if not _is_name(seven[r])]:
        raise ValueError(f"{path.name}: version_2 has no model for {blank}")
    # "maker/model:free" is the same model as "maker/model".
    names = [seven[r].strip().split(":")[0].lower() for r in role_ids]
    if repeated := sorted({n for n in names if names.count(n) > 1}):
        raise ValueError(f"{path.name}: version_2 uses {repeated} more than once")
    return {
        1: dict.fromkeys(role_ids, one.strip()),
        2: {r: seven[r].strip() for r in role_ids},
    }


def _is_name(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())
