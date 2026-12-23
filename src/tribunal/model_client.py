"""The only way to reach a model. Every attempt leaves one row in the call log."""

import asyncio
import sqlite3
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel

from tribunal.contracts import MalformedOutput, parse_output

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

Failure = Literal[
    "timeout", "network_error", "http_error", "provider_error", "empty", "malformed"
]


class ModelCallError(Exception):
    """One attempt failed. The message is safe to show: it never quotes the provider."""

    def __init__(self, outcome: Failure, message: str):
        super().__init__(message)
        self.outcome = outcome


class CallRecord(BaseModel):
    run_id: str
    role_id: str
    attempt: int
    model: str
    prompt_tokens: int | None  # None means the provider did not say
    completion_tokens: int | None
    cost_usd: float | None
    latency_ms: int
    outcome: Failure | Literal["ok"]
    created_at: datetime


class CallLog:
    def __init__(self, path: Path | str):
        self._path = path
        with closing(self._connect()) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS model_calls (
                    id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, role_id TEXT NOT NULL,
                    attempt INTEGER NOT NULL, model TEXT NOT NULL, prompt_tokens INTEGER,
                    completion_tokens INTEGER, cost_usd REAL, latency_ms INTEGER NOT NULL,
                    outcome TEXT NOT NULL, created_at TEXT NOT NULL)"""
            )

    def add(self, record: CallRecord) -> None:
        with closing(self._connect()) as db, db:
            db.execute(
                """INSERT INTO model_calls (run_id, role_id, attempt, model,
                    prompt_tokens, completion_tokens, cost_usd, latency_ms, outcome,
                    created_at)
                VALUES (:run_id, :role_id, :attempt, :model, :prompt_tokens,
                    :completion_tokens, :cost_usd, :latency_ms, :outcome, :created_at)""",
                record.model_dump(mode="json"),
            )

    def calls_for_run(self, run_id: str) -> list[CallRecord]:
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT * FROM model_calls WHERE run_id = ? ORDER BY id", (run_id,)
            ).fetchall()
        return [CallRecord.model_validate(dict(row)) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._path)
        db.row_factory = sqlite3.Row
        return db


class ModelClient:
    def __init__(
        self,
        api_key: str,
        log: CallLog,
        http: httpx.AsyncClient | None = None,
        timeout_s: float = 120,  # C22: a call's whole wait, keep-alive bytes included
    ):
        self._api_key = api_key
        self._log = log
        self._http = http or httpx.AsyncClient()
        self._timeout_s = timeout_s

    def calls_for_run(self, run_id: str) -> list[CallRecord]:
        return self._log.calls_for_run(run_id)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def call[T: BaseModel](
        self,
        *,
        run_id: str,
        role_id: str,
        attempt: int,
        model: str,
        messages: list[dict[str, str]],
        contract: type[T],
        timeout_s: float | None = None,
    ) -> T:
        """Make one attempt. Retrying is the workflow's decision."""
        limit = self._timeout_s if timeout_s is None else min(timeout_s, self._timeout_s)
        started = time.perf_counter()
        created_at = datetime.now(UTC)
        usage: dict = {}
        outcome = "network_error"
        try:
            body = await self._post(model, messages, limit)
            usage = _usage(body)
            answer = parse_output(_content(body), contract)
            outcome = "ok"
            return answer
        except ModelCallError as error:
            outcome = error.outcome
            raise
        except MalformedOutput as error:
            outcome = "malformed"
            raise ModelCallError(
                "malformed", f"The answer did not have the required form ({error})"
            ) from None
        finally:
            self._log.add(
                CallRecord(
                    run_id=run_id,
                    role_id=role_id,
                    attempt=attempt,
                    model=model,
                    prompt_tokens=_number(usage.get("prompt_tokens")),
                    completion_tokens=_number(usage.get("completion_tokens")),
                    cost_usd=_number(usage.get("cost")),
                    latency_ms=round((time.perf_counter() - started) * 1000),
                    outcome=outcome,
                    created_at=created_at,
                )
            )

    async def _post(
        self, model: str, messages: list[dict[str, str]], limit: float
    ) -> dict:
        # httpx limits each wait between bytes, and OpenRouter sends a keep-alive
        # byte every few seconds, so the whole call needs its own limit (C22).
        try:
            async with asyncio.timeout(limit):
                response = await self._http.post(
                    OPENROUTER_URL,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={"model": model, "messages": messages},
                    timeout=limit,
                )
        except (TimeoutError, httpx.TimeoutException):
            raise ModelCallError("timeout", "The model did not answer in time") from None
        except httpx.HTTPError:
            raise ModelCallError(
                "network_error", "The model provider could not be reached"
            ) from None
        if response.status_code != 200:
            raise ModelCallError(
                "http_error",
                f"The model provider refused the call (HTTP {response.status_code})",
            )
        try:
            body = response.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            raise ModelCallError(
                "provider_error", "The model provider sent an unreadable response"
            )
        return body


def _usage(body: dict) -> dict:
    usage = body.get("usage")
    return usage if isinstance(usage, dict) else {}


def _number(value: object) -> int | float | None:
    return value if type(value) in (int, float) else None


def _content(body: dict) -> str:
    """The answer's text. OpenRouter can report an error inside a 200 response."""
    try:
        choice = body["choices"][0]
        failed = body.get("error") or choice.get("error")
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError, AttributeError):
        failed, content = True, None
    if failed:
        raise ModelCallError(
            "provider_error", "The model provider reported an error instead of an answer"
        )
    if not isinstance(content, str) or not content.strip():
        raise ModelCallError("empty", "The model returned an empty answer")
    return content
