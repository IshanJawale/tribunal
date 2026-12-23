"""Settings come from the environment, so no key or model name lives in the code."""

from collections.abc import Iterable, Mapping

from pydantic import BaseModel


class NotConfigured(RuntimeError):
    """The app cannot run. The message names what is missing and never a value."""


class Settings(BaseModel):
    api_key: str
    models: dict[str, str]


def settings_from_env(env: Mapping[str, str], role_ids: Iterable[str]) -> Settings:
    def value(name: str) -> str:
        return (env.get(name) or "").strip()

    missing = [] if value("OPENROUTER_API_KEY") else ["OPENROUTER_API_KEY"]
    models, unset = {}, []
    role_ids = list(role_ids)
    for role_id in role_ids:
        own = f"TRIBUNAL_MODEL_{role_id.upper().replace('-', '_')}"
        if model := value(own) or value("TRIBUNAL_MODEL"):
            models[role_id] = model
        else:
            unset.append(own)
    if len(unset) == len(role_ids):
        missing.append("TRIBUNAL_MODEL")  # one setting covers every role
    elif unset:
        missing.append(f"TRIBUNAL_MODEL or {', '.join(unset)}")
    if missing:
        raise NotConfigured(f"Missing settings: {', '.join(missing)}")
    return Settings(api_key=value("OPENROUTER_API_KEY"), models=models)
