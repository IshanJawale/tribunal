"""The web app, from specs/specification.md 4.6 (C13, C17-C20, C23, C25, C27)."""

import html
import json
import re

import pytest
from fastapi.testclient import TestClient

from tribunal.config import NotConfigured
from tribunal.web import create_app

ADVOCATES = {"jon-snow", "tyrion-lannister", "daenerys-targaryen", "grey-worm"}
JUDGES = {"judge-a", "judge-b", "judge-c"}
VERSIONS = {
    1: dict.fromkeys(ADVOCATES | JUDGES, "maker/only"),
    2: {role_id: f"maker/{role_id}" for role_id in ADVOCATES | JUDGES},
}
XSS = "<script>alert(1)</script>"


class EmptyLog:
    """The specification does not say where the app reads a run's call records."""

    def calls_for_run(self, run_id):
        return []


@pytest.fixture
def make_app(cases_dir, fake_client):
    """Return (TestClient, fake) for a fake client built with the given options."""

    def make(cls=None, **options):
        fake = (cls or fake_client)(**options)
        fake.log = EmptyLog()
        return TestClient(create_app(cases_dir, lambda: fake, VERSIONS)), fake

    return make


def stream(client, sheet, version=1):
    response = client.post(f"/api/runs?version={version}", json=sheet)
    assert response.status_code == 200
    return [json.loads(line) for line in response.text.splitlines() if line.strip()]


def keys_in(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from keys_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from keys_in(item)


def test_c19_the_page_holds_the_default_charge_sheet(make_app, sheet_dict):
    client, _ = make_app()
    page = client.get("/")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert sheet_dict["question"] in html.unescape(page.text)


def test_c19_stream_is_started_then_seven_seats_then_finished(make_app, sheet_dict):
    client, _ = make_app()
    events = stream(client, sheet_dict)
    assert [e["event"] for e in events] == ["started", *["seat"] * 7, "finished"]

    started, finished = events[0], events[-1]
    assert started["run_id"]
    assert len(started["seats"]) == 7
    seats = {s["role_id"]: s for s in started["seats"]}
    assert set(seats) == ADVOCATES | JUDGES
    for role_id, seat in seats.items():
        assert {"role_id", "name", "side", "kind"} <= set(seat)
        assert seat["kind"] == ("judge" if role_id in JUDGES else "advocate")
        sides = (None,) if role_id in JUDGES else ("defence", "prosecution")
        assert seat["side"] in sides

    arrived = [e["seat"] for e in events[1:-1]]
    assert {s["role_id"] for s in arrived} == ADVOCATES | JUDGES
    assert {s["role_id"] for s in arrived[:4]} == ADVOCATES
    assert all(s["status"] == "ok" and s["output"] for s in arrived)

    result = finished["result"]
    assert result["run_id"] == started["run_id"]
    assert result["status"] == "complete"
    assert len(result["judges"]) == 3
    assert {"roles", "total_cost_usd"} <= set(finished["budget"])


def test_c11_c19_a_failed_advocate_leaves_judges_not_run(make_app, sheet_dict):
    client, fake = make_app(failures={"jon-snow": 99})
    events = stream(client, sheet_dict)
    seats = {e["seat"]["role_id"]: e["seat"] for e in events if e["event"] == "seat"}
    assert len(seats) == 7
    assert {s["status"] for s in seats.values()} <= {"ok", "failed", "not_run"}
    assert seats["jon-snow"]["status"] == "failed"
    assert seats["jon-snow"]["failure"]
    assert {seats[j]["status"] for j in JUDGES} == {"not_run"}
    assert events[-1]["result"]["status"] == "failed"
    assert not JUDGES & {c["role_id"] for c in fake.calls}


def assert_refused(response, status, fake):
    assert response.status_code == status
    assert response.json()["error"]
    assert fake.calls == []


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.pop("question"),
        lambda s: s.update(question="   "),
        lambda s: s.update(case_id="TRB-ZZ-999"),
    ],
    ids=["missing-field", "blank-field", "case-without-profiles"],
)
def test_c18_an_invalid_sheet_is_422_and_calls_nothing(make_app, sheet_dict, change):
    client, fake = make_app()
    change(sheet_dict)
    assert_refused(client.post("/api/runs?version=1", json=sheet_dict), 422, fake)


def test_c18_a_body_that_is_not_json_is_422(make_app):
    client, fake = make_app()
    response = client.post(
        "/api/runs?version=1",
        content=b"not json",
        headers={"content-type": "application/json"},
    )
    assert_refused(response, 422, fake)


def test_c23_not_configured_is_503_and_no_run_starts(cases_dir, sheet_dict):
    def connect():
        raise NotConfigured("no key set")

    response = TestClient(create_app(cases_dir, connect, VERSIONS)).post(
        "/api/runs?version=1", json=sheet_dict
    )
    assert response.status_code == 503
    assert response.json()["error"]


def test_c13_c20_no_streamed_key_counts_or_combines(make_app, sheet_dict):
    client, _ = make_app()
    banned = (
        "majority",
        "consensus",
        "overall",
        "2 of 3",
        "tally",
        "score",
        "combined",
        "count",
        "average",
    )
    keys = {key.lower() for key in keys_in(stream(client, sheet_dict))}
    assert not [key for key in keys if any(word in key for word in banned)]


def test_c17_model_text_is_streamed_as_a_plain_string(
    make_app, fake_client, sheet_dict, advocate_payload, judge_payload
):
    class Hostile(fake_client):
        async def call(self, *, role_id, contract, **rest):
            make = judge_payload if role_id in JUDGES else advocate_payload
            return contract.model_validate(make(XSS))

    client, _ = make_app(Hostile)
    result = stream(client, sheet_dict)[-1]["result"]
    assert result["judges"][0]["output"]["main_principle"] == f"{XSS} principle"
    assert result["advocates"][0]["output"]["position"] == f"{XSS} position."


def test_c17_the_page_never_writes_markup_from_strings(make_app):
    client, _ = make_app()
    page = client.get("/").text
    sources = [page]
    for src in re.findall(r"<script\b[^>]*?\bsrc\s*=\s*[\"']?([^\"'\s>]+)", page, re.I):
        if not src.startswith(("http:", "https:", "//")):
            response = client.get(src)
            assert response.status_code == 200
            sources.append(response.text)
    for source in sources:
        for sink in ("innerHTML", "insertAdjacentHTML", "outerHTML"):
            assert sink not in source


def test_c19_a_run_that_breaks_ends_with_an_error_event(
    make_app, fake_client, sheet_dict
):
    class Broken(fake_client):
        async def call(self, **kwargs):
            raise RuntimeError("broken on purpose")

    client, _ = make_app(Broken)
    events = stream(client, sheet_dict)
    assert events[-1]["event"] == "error"
    assert events[-1]["error"]
    assert "finished" not in [e["event"] for e in events]
