"""The web app: one page, and one endpoint that streams a run seat by seat."""

import asyncio
import json
import logging
import os
import tempfile
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import suppress
from html import escape
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from tribunal.budget import budget
from tribunal.case import Case, CaseError, Role, case_for, load_case
from tribunal.config import NotConfigured, Versions, api_key_from_env
from tribunal.contracts import ChargeSheet
from tribunal.model_client import CallLog, ModelClient
from tribunal.workflow import Client, Seat, run_tribunal

DEFAULT_CASE = "TRB-JS-001"
MAX_SHEET_BYTES = 64_000
STATIC = Path(__file__).parent / "static"
log = logging.getLogger(__name__)

Connect = Callable[[], Client]


def create_app(
    cases_dir: Path, connect: Connect, versions: Versions, max_runs: int | None = None
) -> FastAPI:
    limit = max_runs or int(os.environ.get("TRIBUNAL_MAX_RUNS") or 2)
    running = 0
    app = FastAPI(title="The Tribunal", docs_url=None, redoc_url=None, openapi_url=None)
    default = load_case(cases_dir / DEFAULT_CASE)
    page = _page(default, versions)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return page

    @app.post("/api/runs")
    async def start_run(request: Request, version: str = ""):
        nonlocal running
        if version not in {str(v) for v in versions}:
            return _refuse(422, "Choose version 1 or version 2.")
        body = await request.body()
        if len(body) > MAX_SHEET_BYTES:
            return _refuse(422, "The charge sheet is too long.")
        try:
            case = case_for(ChargeSheet.model_validate_json(body), cases_dir)
        except ValidationError as error:
            return _refuse(422, _problems(error))
        except CaseError as error:
            return _refuse(422, str(error))
        if running >= limit:
            return _refuse(429, "The Tribunal is busy. Try again in a minute.")
        try:
            client = connect()
        except NotConfigured as error:
            return _refuse(503, f"The Tribunal is not configured. {error}")
        running += 1

        async def counted() -> AsyncIterator[str]:
            nonlocal running
            try:
                async for line in _stream(case, client, versions, int(version)):
                    yield line
            finally:
                running -= 1

        return StreamingResponse(counted(), media_type="application/x-ndjson")

    return app


def connect_from_env() -> ModelClient:
    """The real connection: the key from the environment, one log per server."""
    api_key = api_key_from_env(os.environ)
    path = os.environ.get("TRIBUNAL_LOG_PATH") or str(
        Path(tempfile.gettempdir()) / "tribunal-calls.sqlite3"
    )
    return ModelClient(api_key, CallLog(path))


async def _stream(
    case: Case, client: Client, versions: Versions, version: int
) -> AsyncIterator[str]:
    run_id = uuid4().hex
    models = versions[version]
    seats: asyncio.Queue[Seat] = asyncio.Queue()
    run = asyncio.create_task(
        run_tribunal(case, client, models, run_id=run_id, on_seat=seats.put)
    )
    try:
        yield _line(
            event="started",
            run_id=run_id,
            version=version,
            seats=[_describe(r, models) for r in (*case.advocates, *case.judges)],
        )
        while not run.done():
            waiter = asyncio.ensure_future(seats.get())
            await asyncio.wait({waiter, run}, return_when=asyncio.FIRST_COMPLETED)
            if waiter.done():
                yield _seat_line(waiter.result())
            else:
                waiter.cancel()
                with suppress(asyncio.CancelledError):
                    await waiter
        while not seats.empty():
            yield _seat_line(seats.get_nowait())
        result = run.result()
        records = client.calls_for_run(run_id) if hasattr(client, "calls_for_run") else []
        yield _line(
            event="finished",
            result=result.model_dump(mode="json"),
            budget=budget(records).model_dump(mode="json"),
        )
    except Exception:
        log.exception("Run %s stopped", run_id)
        yield _line(event="error", error="The run stopped before it could finish.")
    finally:
        run.cancel()
        if hasattr(client, "aclose"):
            await client.aclose()


def _seat_line(seat: Seat) -> str:
    return _line(event="seat", seat=seat.model_dump(mode="json"))


def _line(**event) -> str:
    return json.dumps(event, ensure_ascii=False) + "\n"


def _describe(role: Role, models: Mapping[str, str]) -> dict:
    return {
        "role_id": role.id,
        "name": role.name,
        "side": role.side,
        "kind": role.kind,
        "model": models[role.id],
    }


def _refuse(status: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


def _problems(error: ValidationError) -> str:
    problems = [
        f"{'.'.join(map(str, e['loc'])) or 'charge sheet'}: {e['msg']}"
        for e in error.errors(include_input=False, include_url=False)
    ]
    return "The charge sheet is not valid. " + "; ".join(problems[:5])


def _subtitle(role: Role) -> str:
    lines = [line for line in role.profile.splitlines() if line.strip()]
    return lines[1] if len(lines) > 1 else ""


def _emblem(role: Role) -> str:
    return f'<svg class="emblem"><use href="#emblem-{escape(role.id)}"/></svg>'


def _seat_slot(role: Role) -> str:
    return (
        f'<article class="seat {escape(role.kind)}" data-role="{escape(role.id)}" '
        f'data-status="waiting"><div class="sheet"><header>'
        f'<span aria-hidden="true">{_emblem(role)}</span>'
        f'<h3>{escape(role.name)}</h3>'
        f'<p class="subtitle">{escape(_subtitle(role))}</p>'
        '<p class="model"></p></header>'
        f'<div class="seal" aria-hidden="true"><i>{_emblem(role)}</i>'
        f'<i>{_emblem(role)}</i></div>'
        '<p class="state">Waiting</p>'
        '<div class="unroll"><div class="body"></div></div></div></article>'
    )


def _fire(role: Role) -> str:
    return (
        f'<li class="fire" data-fire="{escape(role.id)}" data-status="waiting">'
        f'<strong>{escape(role.name.split(" — ")[0])}</strong> '
        '<span class="lit">Waiting</span></li>'
    )


def _page(case: Case, versions: Versions) -> str:
    sheet = case.charge_sheet
    side = {
        s: [r for r in case.advocates if r.side == s] for s in ("defence", "prosecution")
    }
    facts = "".join(f"<li>{escape(f)}</li>" for f in sheet.agreed_facts)
    questions = "".join(f"<li>{escape(q)}</li>" for q in sheet.open_questions)
    rules = "".join(f"<li>{escape(r)}</li>" for r in sheet.evidence_rules)
    seven = "".join(
        f"<li>{escape(r.name)}: <code>{escape(versions[2][r.id])}</code></li>"
        for r in (*case.advocates, *case.judges)
    )
    sheet_json = escape(json.dumps(sheet.model_dump(), ensure_ascii=False, indent=2))
    return (STATIC / "page.html").read_text(encoding="utf-8").format(
        case_id=escape(sheet.case_id),
        defendant=escape(sheet.defendant),
        deceased=escape(sheet.deceased),
        what_happened=escape(sheet.what_happened),
        question=escape(sheet.question),
        source=escape(sheet.source),
        facts=facts,
        open_questions=questions,
        rules=rules,
        note=escape(sheet.note_to_judges),
        sheet_json=sheet_json,
        one_model=escape(versions[1][case.judges[0].id]),
        seven_models=seven,
        fires="".join(_fire(r) for r in (*case.advocates, *case.judges)),
        judges="".join(_seat_slot(r) for r in case.judges),
        defence="".join(_seat_slot(r) for r in side["defence"]),
        prosecution="".join(_seat_slot(r) for r in side["prosecution"]),
    )
