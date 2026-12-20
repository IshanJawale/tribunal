"""The real case, client and log together. Only the network is replaced."""

import asyncio
import json

import httpx

from tribunal.case import load_case
from tribunal.model_client import CallLog, ModelClient
from tribunal.workflow import run_tribunal


def test_one_bad_judge_answer_is_retried_then_shown_as_a_failure(
    tmp_path, case_dir, advocate_payload, judge_payload
):
    """C9, C10, C12 and C14 through every layer."""

    def provider(request):
        model = json.loads(request.content)["model"]
        if model == "judge-b":
            answer = "Careful reasoning that never reaches a verdict."
        else:
            make = judge_payload if model.startswith("judge") else advocate_payload
            answer = json.dumps(make())
        usage = {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.001}
        return httpx.Response(
            200, json={"choices": [{"message": {"content": answer}}], "usage": usage}
        )

    async def go():
        case = load_case(case_dir)
        log = CallLog(tmp_path / "calls.db")
        models = {role.id: role.id for role in (*case.advocates, *case.judges)}
        async with httpx.AsyncClient(transport=httpx.MockTransport(provider)) as http:
            result = await run_tribunal(case, ModelClient("key", log, http), models)
        return result, log.calls_for_run(result.run_id)

    result, calls = asyncio.run(go())
    assert result.status == "incomplete"
    assert [judge.status for judge in result.judges] == ["ok", "failed", "ok"]
    assert result.judges[1].output is None
    assert len(calls) == 8
    assert [c.outcome for c in calls if c.role_id == "judge-b"] == ["malformed"] * 2
