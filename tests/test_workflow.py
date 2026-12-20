"""Workflow (spec 4.4): C4, C5, C6, C10, C11, C12, C13 and the missing-model check."""

import asyncio
import json

import pytest

from tribunal.contracts import AdvocateArgument, JudgeRuling
from tribunal.workflow import advocate_messages, judge_messages, run_tribunal

ADVOCATES = ["jon-snow", "tyrion-lannister", "daenerys-targaryen", "grey-worm"]
JUDGES = ["judge-a", "judge-b", "judge-c"]
ALL_ROLES = ADVOCATES + JUDGES


def run(case, client, models=None, **kwargs):
    if models is None:
        models = {role_id: f"model-{role_id}" for role_id in ALL_ROLES}
    return asyncio.run(run_tribunal(case, client, models, **kwargs))


def text_of(messages) -> str:
    return json.dumps(messages)


def seats(result):
    return {s.role_id: s for s in (*result.advocates, *result.judges)}


def assert_absent(text, markers):
    leaked = [m for m in markers if m in text]
    assert not leaked, f"leaked: {leaked}"


PROFILES = [f"PROF-{r}-X" for r in ALL_ROLES]
ARGUMENTS = [f"ARG-{r}-X" for r in ADVOCATES]
RULINGS = [f"RULE-{r}-X" for r in JUDGES]
JUDGES_PROFILES = [f"PROF-{r}-X" for r in JUDGES]


# ---- happy path ----------------------------------------------------------------


def test_complete_run_has_seven_ok_seats(marked_case, fake_client):
    client = fake_client()
    result = run(marked_case, client)
    assert result.status == "complete"
    assert result.case_id == marked_case.charge_sheet.case_id
    assert [s.role_id for s in result.advocates] == [r.id for r in marked_case.advocates]
    assert [s.role_id for s in result.judges] == [r.id for r in marked_case.judges]
    for seat in seats(result).values():
        assert seat.status == "ok" and seat.failure is None and seat.output is not None
    role = marked_case.advocates[0]
    assert (result.advocates[0].name, result.advocates[0].side) == (role.name, role.side)
    assert result.judges[0].side is None


def test_calls_use_run_id_per_role_model_contract_and_start_at_attempt_1(
    marked_case, fake_client
):
    client = fake_client()
    result = run(marked_case, client, run_id="run-xyz")
    assert result.run_id == "run-xyz"
    assert sorted(c["role_id"] for c in client.calls) == sorted(ALL_ROLES)
    for c in client.calls:
        assert c["run_id"] == "run-xyz" and c["attempt"] == 1
        assert c["model"] == f"model-{c['role_id']}"
        assert c["contract"] is (
            AdvocateArgument if c["role_id"] in ADVOCATES else JudgeRuling
        )


def test_run_id_is_generated_when_not_given(marked_case, fake_client):
    first, second = run(marked_case, fake_client()), run(marked_case, fake_client())
    assert first.run_id and second.run_id and first.run_id != second.run_id


# ---- missing model -------------------------------------------------------------


@pytest.mark.parametrize("missing", [*ALL_ROLES, "all"])
def test_missing_model_raises_value_error_before_any_call(
    marked_case, fake_client, missing
):
    models = {r: "m" for r in ALL_ROLES if missing not in (r, "all")}
    client = fake_client()
    with pytest.raises(ValueError):
        run(marked_case, client, models)
    assert client.calls == []


# ---- C4 / C5: separation -------------------------------------------------------


def test_c4_each_advocate_gets_the_sheet_and_only_its_own_profile(
    marked_case, fake_client
):
    client = fake_client()
    run(marked_case, client)
    calls = [c for c in client.calls if c["role_id"] in ADVOCATES]
    assert len(calls) == 4
    for c in calls:
        text = text_of(c["messages"])
        assert "SHEET-MARK" in text and f"PROF-{c['role_id']}-X" in text
        assert_absent(text, [p for p in PROFILES if p != f"PROF-{c['role_id']}-X"])
        assert_absent(text, ARGUMENTS + RULINGS)


def test_c4_advocate_messages_function_directly(marked_case):
    role = marked_case.advocates[1]
    messages = advocate_messages(role, marked_case.charge_sheet)
    text = text_of(messages)
    assert messages and all({"role", "content"} <= set(m) for m in messages)
    assert "SHEET-MARK" in text and role.profile in text
    assert_absent(text, [p for p in PROFILES if p != role.profile])


def test_c5_each_judge_gets_sheet_all_arguments_and_only_its_own_profile(
    marked_case, fake_client
):
    client = fake_client()
    run(marked_case, client)
    calls = [c for c in client.calls if c["role_id"] in JUDGES]
    assert len(calls) == 3
    for c in calls:
        text = text_of(c["messages"])
        own = f"PROF-{c['role_id']}-X"
        assert "SHEET-MARK" in text and own in text
        assert all(a in text for a in ARGUMENTS)
        assert_absent(text, [p for p in PROFILES if p in JUDGES_PROFILES and p != own])
        assert_absent(text, RULINGS)


def test_c5_judge_messages_function_directly(marked_case, advocate_payload):
    pairs = [
        (r, AdvocateArgument.model_validate(advocate_payload(f"ARG-{r.id}-X")))
        for r in marked_case.advocates
    ]
    role = marked_case.judges[2]
    text = text_of(judge_messages(role, marked_case.charge_sheet, pairs))
    assert "SHEET-MARK" in text and role.profile in text
    assert all(a in text for a in ARGUMENTS)
    assert_absent(text, [p for p in JUDGES_PROFILES if p != role.profile])


def test_c4_c5_separation_holds_on_retries_too(marked_case, fake_client):
    client = fake_client(failures={r: 1 for r in ALL_ROLES}, outcome="timeout")
    result = run(marked_case, client)
    assert result.status == "complete" and len(client.calls) == 14
    for c in client.calls:
        text = text_of(c["messages"])
        others = [p for p in PROFILES if p != f"PROF-{c['role_id']}-X"]
        if c["role_id"] in ADVOCATES:
            assert_absent(text, others + ARGUMENTS + RULINGS)
        else:
            assert_absent(text, [p for p in others if p in JUDGES_PROFILES] + RULINGS)


# ---- C6: ordering --------------------------------------------------------------


def test_c6_judges_start_only_after_all_advocates_finish(marked_case, fake_client):
    delays = {"jon-snow": 0.08, "grey-worm": 0.02, "judge-a": 0.0, "judge-b": 0.0}
    client = fake_client(delays=delays)
    run(marked_case, client)
    ev = client.events
    last_advocate_end = max(
        i for i, (k, r) in enumerate(ev) if k == "end" and r in ADVOCATES
    )
    first_judge_start = min(
        i for i, (k, r) in enumerate(ev) if k == "start" and r in JUDGES
    )
    assert last_advocate_end < first_judge_start


def test_c6_a_retrying_advocate_still_finishes_before_any_judge_starts(
    marked_case, fake_client
):
    client = fake_client(
        failures={"tyrion-lannister": 1}, delays={"tyrion-lannister": 0.05}
    )
    run(marked_case, client)
    ev = client.events
    last_advocate_end = max(
        i for i, (k, r) in enumerate(ev) if k == "end" and r in ADVOCATES
    )
    first_judge_start = min(
        i for i, (k, r) in enumerate(ev) if k == "start" and r in JUDGES
    )
    assert last_advocate_end < first_judge_start


# ---- C10: retry once -----------------------------------------------------------


@pytest.mark.parametrize("outcome", ["timeout", "malformed"])
@pytest.mark.parametrize("role_id", ALL_ROLES)
def test_c10_one_failure_is_retried_and_the_seat_succeeds(
    marked_case, fake_client, role_id, outcome
):
    client = fake_client(failures={role_id: 1}, outcome=outcome)
    result = run(marked_case, client)
    assert client.attempts(role_id) == [1, 2]
    assert result.status == "complete"
    assert (
        seats(result)[role_id].status == "ok"
        and seats(result)[role_id].output is not None
    )


@pytest.mark.parametrize("role_id", ALL_ROLES)
def test_c10_second_failure_fails_the_seat_with_a_readable_reason(
    marked_case, fake_client, role_id
):
    client = fake_client(failures={role_id: 99})
    result = run(marked_case, client)
    assert client.attempts(role_id) == [1, 2]
    seat = seats(result)[role_id]
    assert seat.status == "failed" and seat.output is None
    assert isinstance(seat.failure, str) and seat.failure.strip()


# ---- C11: advocate failure -----------------------------------------------------


@pytest.mark.parametrize("role_id", ADVOCATES)
def test_c11_failed_advocate_fails_the_run_and_no_judge_is_called(
    marked_case, fake_client, role_id
):
    client = fake_client(failures={role_id: 99})
    result = run(marked_case, client)
    assert result.status == "failed"
    assert not {c["role_id"] for c in client.calls} & set(JUDGES)
    assert len(result.advocates) == 4 and len(result.judges) == 3
    assert seats(result)[role_id].status == "failed"
    assert all(s.status == "not_run" and s.output is None for s in result.judges)


# ---- C12: judge failure --------------------------------------------------------


@pytest.mark.parametrize(
    "failing",
    [
        ["judge-a"],
        ["judge-b"],
        ["judge-c"],
        ["judge-a", "judge-b"],
        ["judge-b", "judge-c"],
        ["judge-a", "judge-c"],
    ],
)
def test_c12_one_or_two_failed_judges_make_the_run_incomplete(
    marked_case, fake_client, failing
):
    client = fake_client(failures={r: 99 for r in failing})
    result = run(marked_case, client)
    assert result.status == "incomplete"
    assert all(s.status == "ok" for s in result.advocates)
    for seat in result.judges:
        if seat.role_id in failing:
            assert seat.status == "failed" and seat.output is None and seat.failure
        else:
            assert (
                seat.status == "ok"
                and f"RULE-{seat.role_id}-X" in seat.output.model_dump_json()
            )


def test_c12_all_three_judges_failing_fails_the_run_but_keeps_arguments(
    marked_case, fake_client
):
    client = fake_client(failures={r: 99 for r in JUDGES})
    result = run(marked_case, client)
    assert result.status == "failed"
    assert [s.status for s in result.judges] == ["failed"] * 3
    assert all(s.status == "ok" and s.output is not None for s in result.advocates)


# ---- C13: no combined verdict --------------------------------------------------

RUN_KEYS = {"run_id", "case_id", "status", "advocates", "judges"}
SEAT_KEYS = {"role_id", "name", "side", "status", "output", "failure"}
ADVOCATE_KEYS = {"position", "argument", "strongest_point_against", "doubt", "closing"}
JUDGE_KEYS = {"verdict", "main_principle", "reasons", "strongest_objection", "doubt"}
ALLOWED_KEYS = RUN_KEYS | SEAT_KEYS | ADVOCATE_KEYS | JUDGE_KEYS | {"point", "answer"}


def all_keys(node) -> set[str]:
    if isinstance(node, dict):
        return set(node) | {k for v in node.values() for k in all_keys(v)}
    if isinstance(node, list):
        return {k for v in node for k in all_keys(v)}
    return set()


@pytest.mark.parametrize(
    "failures",
    [
        {},
        {"judge-b": 99},
        {"judge-a": 99, "judge-b": 99, "judge-c": 99},
        {"grey-worm": 99},
    ],
)
def test_c13_run_result_holds_only_the_listed_fields(marked_case, fake_client, failures):
    result = run(marked_case, fake_client(failures=failures))
    dumped = json.loads(result.model_dump_json())
    assert set(dumped) == RUN_KEYS
    assert all_keys(dumped) <= ALLOWED_KEYS
    assert set(type(result).model_fields) == RUN_KEYS
    assert set(type(result.advocates[0]).model_fields) == SEAT_KEYS


def test_c13_complete_run_has_one_verdict_per_judge_and_nothing_else(
    marked_case, fake_client
):
    dumped = json.loads(run(marked_case, fake_client()).model_dump_json())
    assert all_keys(dumped) == ALLOWED_KEYS
    assert [j["output"]["verdict"] for j in dumped["judges"]] == [
        "JUSTIFIED",
        "NOT JUSTIFIED",
        "JUSTIFIED",
    ]
