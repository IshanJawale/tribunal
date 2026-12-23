"""What one run cost, read from the call log, which is the only home of that fact."""

from collections.abc import Iterable

from pydantic import BaseModel

from tribunal.model_client import CallRecord


class RoleBudget(BaseModel):
    role_id: str
    models: list[str]  # each model the role's calls used, once, in order of first use
    calls: int
    prompt_tokens: int | None  # None: at least one call did not report it
    completion_tokens: int | None
    cost_usd: float | None


class Budget(BaseModel):
    roles: list[RoleBudget]
    total_cost_usd: float | None


def budget(records: Iterable[CallRecord]) -> Budget:
    by_role: dict[str, list[CallRecord]] = {}
    for record in records:
        by_role.setdefault(record.role_id, []).append(record)
    roles = [
        RoleBudget(
            role_id=role_id,
            models=list(dict.fromkeys(c.model for c in calls)),
            calls=len(calls),
            prompt_tokens=_sum(c.prompt_tokens for c in calls),
            completion_tokens=_sum(c.completion_tokens for c in calls),
            cost_usd=_sum(c.cost_usd for c in calls),
        )
        for role_id, calls in by_role.items()
    ]
    return Budget(roles=roles, total_cost_usd=_sum(r.cost_usd for r in roles))


def _sum[N: (int, float)](values: Iterable[N | None]) -> N | None:
    """A sum with an unknown part is unknown, never a smaller known number (C21)."""
    values = list(values)
    return None if None in values else sum(values)
