"""Model client and call log (spec 4.3): C14, C15, C16, C9 and every outcome."""

import asyncio
import json
import logging

import httpx
import pytest

from tribunal.contracts import AdvocateArgument, JudgeRuling
from tribunal.model_client import CallLog, ModelCallError, ModelClient

KEY = "test-key-do-not-leak"
USAGE = {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.00014}
MESSAGES = [{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"}]


def body(content, usage=USAGE, finish="stop"):
    out = {
        "choices": [
            {
                "finish_reason": finish,
                "message": {"role": "assistant", "content": content},
            }
        ]
    }
    if usage is not None:
        out["usage"] = usage
    return out


def reply(payload, status=200):
    return lambda request: httpx.Response(status, json=payload)


def raises(exc_type, text="boom"):
    def handler(request):
        raise exc_type(text, request=request)

    return handler


def call(tmp_path, handler, contract=JudgeRuling, **overrides):
    """One attempt through a real ModelClient on a mock transport -> (result, records)."""
    args = dict(
        run_id="run-1",
        role_id="judge-a",
        attempt=1,
        model="vendor/model-x",
        messages=MESSAGES,
        contract=contract,
    )
    args |= overrides

    async def go():
        log = CallLog(tmp_path / "calls.db")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = ModelClient(KEY, log, http=http, timeout_s=5)
            try:
                result = await client.call(**args)
            except ModelCallError as err:
                result = err
        return result, log.calls_for_run(args["run_id"])

    return asyncio.run(go())


def judge_json(judge_payload, **overrides):
    return json.dumps(judge_payload(**overrides))


# ---- success -------------------------------------------------------------------


@pytest.mark.parametrize("fence", [False, True])
def test_success_returns_contract_and_logs_ok(tmp_path, judge_payload, fence):
    text = judge_json(judge_payload)
    content = f"```json\n{text}\n```" if fence else text
    result, records = call(tmp_path, reply(body(content)))
    assert isinstance(result, JudgeRuling) and result.verdict == "JUSTIFIED"
    assert len(records) == 1 and records[0].outcome == "ok"


def test_request_carries_model_messages_and_key(tmp_path, judge_payload):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=body(judge_json(judge_payload)))

    call(tmp_path, handler)
    assert len(seen) == 1
    sent = json.loads(seen[0].content)
    assert sent["model"] == "vendor/model-x" and sent["messages"] == MESSAGES
    assert KEY in seen[0].headers["authorization"]


# ---- C14: every attempt is logged ----------------------------------------------


def test_c14_record_has_all_fields(tmp_path, judge_payload):
    _, (rec,) = call(tmp_path, reply(body(judge_json(judge_payload))), attempt=2)
    assert (rec.run_id, rec.role_id, rec.attempt) == ("run-1", "judge-a", 2)
    assert rec.model == "vendor/model-x"
    assert (rec.prompt_tokens, rec.completion_tokens) == (10, 5)
    assert rec.cost_usd == pytest.approx(0.00014)
    assert rec.latency_ms >= 0
    assert rec.outcome == "ok" and rec.created_at


def test_c14_failed_attempts_and_retry_are_all_logged_in_order(tmp_path, judge_payload):
    async def go():
        log = CallLog(tmp_path / "calls.db")
        good = body(judge_json(judge_payload))
        answers = iter(
            [
                httpx.Response(500, text="down"),
                httpx.Response(200, json=good),
                httpx.Response(200, json=good),
            ]
        )
        transport = httpx.MockTransport(lambda request: next(answers))
        async with httpx.AsyncClient(transport=transport) as http:
            client = ModelClient(KEY, log, http=http)
            kw = dict(
                run_id="r",
                role_id="judge-b",
                model="m",
                messages=MESSAGES,
                contract=JudgeRuling,
            )
            with pytest.raises(ModelCallError):
                await client.call(attempt=1, **kw)
            await client.call(attempt=2, **kw)
            await client.call(attempt=1, **{**kw, "run_id": "other"})
        return log

    log = asyncio.run(go())
    assert [(r.attempt, r.outcome) for r in log.calls_for_run("r")] == [
        (1, "http_error"),
        (2, "ok"),
    ]
    assert len(log.calls_for_run("other")) == 1
    reopened = CallLog(tmp_path / "calls.db")
    assert len(reopened.calls_for_run("r")) == 2


# ---- C15: unknown is not zero --------------------------------------------------


@pytest.mark.parametrize(
    ("usage", "tokens", "cost"),
    [
        (None, (None, None), None),
        ({}, (None, None), None),
        ({"completion_tokens": 5}, (None, 5), None),
        ({"prompt_tokens": 10, "completion_tokens": 5}, (10, 5), None),
        ({"prompt_tokens": 10, "completion_tokens": 5, "cost": None}, (10, 5), None),
        ({"prompt_tokens": 10, "completion_tokens": 5, "cost": 0}, (10, 5), 0),
    ],
)
def test_c15_unreported_usage_is_unknown_not_zero(
    tmp_path, judge_payload, usage, tokens, cost
):
    _, (rec,) = call(tmp_path, reply(body(judge_json(judge_payload), usage=usage)))
    assert (rec.prompt_tokens, rec.completion_tokens) == tokens
    if cost is None:
        assert rec.cost_usd is None
    else:
        assert rec.cost_usd == 0


@pytest.mark.parametrize("handler", [raises(httpx.ReadTimeout), reply({}, 500)])
def test_c15_nothing_reported_on_a_failed_call_is_unknown(tmp_path, handler):
    _, (rec,) = call(tmp_path, handler)
    assert (rec.prompt_tokens, rec.completion_tokens, rec.cost_usd) == (None, None, None)


# ---- 4.3: every ModelCallError outcome -----------------------------------------

ERR = {"error": {"code": 502, "message": "Provider returned error"}}
OUTCOMES = {
    "timeout-read": (raises(httpx.ReadTimeout), "timeout"),
    "timeout-connect": (raises(httpx.ConnectTimeout), "timeout"),
    "network-connect": (raises(httpx.ConnectError), "network_error"),
    "network-read": (raises(httpx.ReadError), "network_error"),
    "http-500": (reply({}, 500), "http_error"),
    "http-429": (reply({"error": {"message": "slow down"}}, 429), "http_error"),
    "http-401": (reply({"error": {"message": "no auth"}}, 401), "http_error"),
    "http-404": (reply({}, 404), "http_error"),
    "provider-200-error": (reply(ERR), "provider_error"),
    "provider-error-in-choice": (
        reply(
            {
                "choices": [
                    {
                        "finish_reason": "error",
                        "error": ERR["error"],
                        "message": {"role": "assistant", "content": ""},
                    }
                ]
            }
        ),
        "provider_error",
    ),
    "empty-string": (reply(body("")), "empty"),
    "empty-whitespace": (reply(body("  \n ")), "empty"),
}


@pytest.mark.parametrize(("handler", "outcome"), OUTCOMES.values(), ids=OUTCOMES.keys())
def test_each_failure_outcome_is_raised_and_logged_once(tmp_path, handler, outcome):
    err, records = call(tmp_path, handler)
    assert isinstance(err, ModelCallError)
    assert err.outcome == outcome and str(err).strip()
    assert [r.outcome for r in records] == [outcome]


def test_a_failed_attempt_is_not_retried_by_the_client(tmp_path):
    hits = []

    def handler(request):
        hits.append(request)
        return httpx.Response(500)

    call(tmp_path, handler)
    assert len(hits) == 1


# ---- C9 at the client: malformed, with the reported usage still logged ---------

MALFORMED = {
    "prose-around": lambda p: "My ruling: " + json.dumps(p()),
    "no-verdict": lambda p: json.dumps({k: v for k, v in p().items() if k != "verdict"}),
    "lowercase-verdict": lambda p: json.dumps(p(verdict="justified")),
    "counted-verdict": lambda p: json.dumps(p(verdict="JUSTIFIED (2 of 3)")),
    "one-reason": lambda p: json.dumps(p(reasons=["only"])),
    "extra-field": lambda p: json.dumps(p(majority="yes")),
    "array": lambda p: json.dumps([p()]),
    "truncated": lambda p: json.dumps(p())[:60],
    "reasoning-only": lambda p: "Careful reasoning about duty, with no verdict at all.",
}


@pytest.mark.parametrize("make", MALFORMED.values(), ids=MALFORMED.keys())
def test_c9_bad_judge_answers_are_malformed(tmp_path, judge_payload, make):
    err, (rec,) = call(tmp_path, reply(body(make(judge_payload), finish="length")))
    assert isinstance(err, ModelCallError) and err.outcome == "malformed"
    assert rec.outcome == "malformed" and rec.prompt_tokens == 10


@pytest.mark.parametrize(
    "overrides",
    [
        {"argument": ["a", "b"]},
        {"argument": ["a", "b", "c", "d"]},
        {"closing": " ".join(["w"] * 121)},
        {"doubt": "  "},
    ],
)
def test_c9_bad_advocate_answers_are_malformed(tmp_path, advocate_payload, overrides):
    content = json.dumps(advocate_payload(**overrides))
    err, records = call(tmp_path, reply(body(content)), contract=AdvocateArgument)
    assert err.outcome == "malformed" and records[0].outcome == "malformed"


def test_advocate_answer_is_validated_against_the_given_contract(
    tmp_path, advocate_payload
):
    ok, _ = call(tmp_path, reply(body(json.dumps(advocate_payload()))), AdvocateArgument)
    assert isinstance(ok, AdvocateArgument)
    wrong, _ = call(tmp_path, reply(body(json.dumps(advocate_payload()))), JudgeRuling)
    assert isinstance(wrong, ModelCallError) and wrong.outcome == "malformed"


# ---- C16: the key never leaks --------------------------------------------------

ECHO = {
    "http-body": reply({"error": {"message": f"Incorrect key {KEY}"}}, 401),
    "http-text": lambda request: httpx.Response(403, text=f"bad key: {KEY}"),
    "provider-200": reply({"error": {"code": 401, "message": f"key {KEY} rejected"}}),
    "provider-in-choice": reply(
        {
            "choices": [
                {
                    "finish_reason": "error",
                    "message": {"role": "assistant", "content": ""},
                    "error": {"message": f"key {KEY}"},
                }
            ]
        }
    ),
    "malformed-echo": reply(body(f"Your key is {KEY}")),
    "transport-error": raises(httpx.ConnectError, f"failed with {KEY}"),
}


@pytest.mark.parametrize("handler", ECHO.values(), ids=ECHO.keys())
def test_c16_key_is_in_no_error_and_no_log_file(tmp_path, caplog, handler):
    caplog.set_level(logging.DEBUG)
    err, _ = call(tmp_path, handler)
    assert isinstance(err, ModelCallError)
    assert KEY not in str(err) and KEY not in repr(err)
    assert KEY not in repr(err.args) and KEY not in caplog.text
    files = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert files and all(KEY.encode() not in p.read_bytes() for p in files)


def test_c16_key_is_not_logged_on_success(tmp_path, caplog, judge_payload):
    caplog.set_level(logging.DEBUG)
    call(tmp_path, reply(body(judge_json(judge_payload))))
    assert KEY not in caplog.text
    assert all(
        KEY.encode() not in p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()
    )
