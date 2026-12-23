"""C22: a run and each call are limited in total time (spec v1.1, 23 December).

Written by the main agent from C22 and interfaces 4.3 and 4.4, after real runs showed
that a provider can hold a connection open with keep-alive bytes.
"""

import asyncio
import time

import httpx

from tribunal import workflow
from tribunal.case import load_case
from tribunal.contracts import AdvocateArgument
from tribunal.model_client import CallLog, ModelCallError, ModelClient
from tribunal.workflow import run_tribunal

ROLES = [
    "jon-snow",
    "tyrion-lannister",
    "daenerys-targaryen",
    "grey-worm",
    "judge-a",
    "judge-b",
    "judge-c",
]
ADVOCATES = ROLES[:4]
ROUNDING = 1e-6  # (start + 270) - start can come out a hair above 270


async def keep_alive_forever():
    while True:
        await asyncio.sleep(0.05)
        yield b" "


def slow_call(tmp_path, client_limit, call_limit=None):
    """One call to a provider that answers 200 and then only sends keep-alive bytes."""

    async def go():
        log = CallLog(tmp_path / "calls.db")
        transport = httpx.MockTransport(
            lambda request: httpx.Response(200, content=keep_alive_forever())
        )
        async with httpx.AsyncClient(transport=transport) as http:
            client = ModelClient("k", log, http=http, timeout_s=client_limit)
            started = time.monotonic()
            try:
                await client.call(
                    run_id="r",
                    role_id="jon-snow",
                    attempt=1,
                    model="m",
                    messages=[{"role": "user", "content": "x"}],
                    contract=AdvocateArgument,
                    timeout_s=call_limit,
                )
            except ModelCallError as error:
                return error, time.monotonic() - started, log.calls_for_run("r")
        raise AssertionError("a call with no answer must not succeed")

    # A broken limit must fail the test, not hang it.
    return asyncio.run(asyncio.wait_for(go(), 5))


def test_c22_the_client_waits_120_seconds_in_all_by_default():
    import inspect

    assert inspect.signature(ModelClient).parameters["timeout_s"].default == 120


def test_c22_keep_alive_bytes_do_not_extend_the_wait(tmp_path):
    error, waited, (record,) = slow_call(tmp_path, client_limit=0.3)
    assert error.outcome == "timeout" and record.outcome == "timeout"
    assert waited < 1.5


def test_c22_a_call_never_waits_longer_than_the_run_has_left(tmp_path):
    error, waited, _ = slow_call(tmp_path, client_limit=30, call_limit=0.3)
    assert error.outcome == "timeout" and waited < 1.5


def test_c22_the_run_cannot_lift_the_client_s_own_limit(tmp_path):
    error, waited, _ = slow_call(tmp_path, client_limit=0.3, call_limit=30)
    assert error.outcome == "timeout" and waited < 1.5


def run(cases_dir, client, **kwargs):
    case = load_case(cases_dir / "TRB-JS-001")
    models = dict.fromkeys(ROLES, "m")
    return asyncio.run(run_tribunal(case, client, models, **kwargs))


def test_c22_each_call_gets_the_time_the_run_has_left(cases_dir, fake_client):
    client = fake_client()
    result = run(cases_dir, client, time_limit_s=270)
    assert result.status == "complete"
    limits = {c["role_id"]: c["timeout_s"] for c in client.calls}
    assert all(0 < limit <= 270 + ROUNDING for limit in limits.values())
    assert max(limits[j] for j in ROLES[4:]) <= (
        min(limits[a] for a in ADVOCATES) + ROUNDING
    )


def test_c22_the_default_run_has_270_seconds(cases_dir, fake_client):
    client = fake_client()
    run(cases_dir, client)
    assert all(260 < c["timeout_s"] <= 270 + ROUNDING for c in client.calls)


def test_c22_no_attempt_starts_with_less_than_10_seconds_left(cases_dir, fake_client):
    client = fake_client()
    result = run(cases_dir, client, time_limit_s=9)
    assert client.calls == []
    assert result.status == "failed"
    assert all(s.status == "failed" and "time" in s.failure for s in result.advocates)
    assert all(s.status == "not_run" for s in result.judges)


def test_c22_judges_left_without_time_fail_and_say_so(
    cases_dir, fake_client, monkeypatch
):
    monkeypatch.setattr(workflow, "MIN_ATTEMPT_S", 0.2)
    client = fake_client(delays=dict.fromkeys(ADVOCATES, 0.4))
    result = run(cases_dir, client, time_limit_s=0.5)
    assert all(s.status == "ok" for s in result.advocates)
    assert all(s.status == "failed" and "time" in s.failure for s in result.judges)
    assert all(s.output is None for s in result.judges)
    assert not any(c["role_id"].startswith("judge") for c in client.calls)
