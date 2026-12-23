"""budget(records), from specs/specification.md 4.5 (C15, C21)."""

import pytest

from tribunal.budget import budget
from tribunal.model_client import CallRecord


def record(role_id="judge-a", attempt=1, prompt=10, completion=5, cost=0.25, **more):
    fields = dict(
        run_id="run-1",
        role_id=role_id,
        attempt=attempt,
        model="m",
        prompt_tokens=prompt,
        completion_tokens=completion,
        cost_usd=cost,
        latency_ms=100,
        outcome="ok",
        created_at="2026-12-23T10:00:00+00:00",
    )
    return CallRecord(**{**fields, **more})


def by_role(result):
    return {role.role_id: role for role in result.roles}


def test_c21_figures_are_grouped_and_summed_per_role():
    result = budget(
        [
            record("judge-a", prompt=10, completion=1, cost=0.25),
            record("jon-snow", prompt=100, completion=7, cost=1.0),
            record("judge-a", attempt=2, prompt=20, completion=2, cost=0.5),
        ]
    )
    roles = by_role(result)
    assert len(result.roles) == 2
    a, jon = roles["judge-a"], roles["jon-snow"]
    assert (a.calls, a.prompt_tokens, a.completion_tokens) == (2, 30, 3)
    assert a.cost_usd == pytest.approx(0.75)
    assert (jon.calls, jon.prompt_tokens, jon.completion_tokens) == (1, 100, 7)
    assert jon.cost_usd == pytest.approx(1.0)
    assert result.total_cost_usd == pytest.approx(1.75)


@pytest.mark.parametrize(
    ("argument", "figure"),
    [
        ("prompt", "prompt_tokens"),
        ("completion", "completion_tokens"),
        ("cost", "cost_usd"),
    ],
)
def test_c15_c21_one_unreported_figure_makes_that_sum_unknown(argument, figure):
    result = budget([record(), record(attempt=2, **{argument: None}), record("jon-snow")])
    roles = by_role(result)
    assert getattr(roles["judge-a"], figure) is None
    for other in {"prompt_tokens", "completion_tokens", "cost_usd"} - {figure}:
        assert getattr(roles["judge-a"], other) is not None
    assert getattr(roles["jon-snow"], figure) is not None
    assert roles["judge-a"].calls == 2


def test_c21_total_is_unknown_not_partial_when_any_cost_is_unknown():
    result = budget([record("judge-a", cost=0.5), record("judge-b", cost=None)])
    assert result.total_cost_usd is None
    assert by_role(result)["judge-a"].cost_usd == pytest.approx(0.5)


def test_c15_a_reported_zero_is_a_known_figure():
    result = budget([record(prompt=0, completion=0, cost=0.0)])
    role = result.roles[0]
    assert (role.prompt_tokens, role.completion_tokens, role.cost_usd) == (0, 0, 0)
    assert result.total_cost_usd == 0


def test_c21_no_records_means_no_roles_and_no_cost():
    result = budget([])
    assert list(result.roles) == []
    assert result.total_cost_usd == 0


def test_c21_failed_attempts_are_counted():
    result = budget(
        [
            record(outcome="malformed", cost=0.25),
            record(attempt=2, outcome="timeout", cost=0.25),
        ]
    )
    assert result.roles[0].calls == 2
    assert result.roles[0].prompt_tokens == 20
    assert result.total_cost_usd == pytest.approx(0.5)


def test_c21_each_role_names_the_models_its_calls_used_once_in_order():
    """Written by the main agent from C21 and interface 4.5 (v1.1, 23 December)."""
    from datetime import UTC, datetime

    from tribunal.budget import budget
    from tribunal.model_client import CallRecord

    def call(role, model, attempt=1):
        return CallRecord(
            run_id="r",
            role_id=role,
            attempt=attempt,
            model=model,
            prompt_tokens=1,
            completion_tokens=1,
            cost_usd=0.0,
            latency_ms=1,
            outcome="ok",
            created_at=datetime.now(UTC),
        )

    result = budget(
        [
            call("judge-a", "m/a"),
            call("judge-a", "m/b", 2),
            call("judge-a", "m/a", 3),
            call("jon-snow", "m/c"),
        ]
    )
    models = {r.role_id: r.models for r in result.roles}
    assert models == {"judge-a": ["m/a", "m/b"], "jon-snow": ["m/c"]}
