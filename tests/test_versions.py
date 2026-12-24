"""The two versions the teacher asked for (C25, C26, C27)."""

import html
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_web import ADVOCATES, JUDGES, VERSIONS, stream

from tribunal.config import load_versions
from tribunal.web import create_app

ROOT = Path(__file__).parent.parent


@pytest.fixture
def run(cases_dir, fake_client, sheet_dict):
    def go(version):
        fake = fake_client()
        http = TestClient(create_app(cases_dir, lambda: fake, VERSIONS))
        return stream(http, sheet_dict, version), fake.calls

    return go


@pytest.mark.parametrize("version", [1, 2])
def test_c25_each_seat_calls_the_model_of_the_chosen_version(run, version):
    _, calls = run(version)
    assert {c["role_id"]: c["model"] for c in calls} == VERSIONS[version]


def test_c25_only_the_model_differs_between_versions(run):
    def without_model(calls):
        keys = ("role_id", "attempt", "messages", "contract")
        return sorted(([c[k] for k in keys] for c in calls), key=lambda c: c[0])

    (_, first), (_, second) = run(1), run(2)
    assert without_model(first) == without_model(second)


@pytest.mark.parametrize("query", ["", "?version=", "?version=3", "?version=two"])
def test_c25_a_missing_or_unknown_version_is_422_and_calls_nothing(
    cases_dir, fake_client, sheet_dict, query
):
    fake = fake_client()
    http = TestClient(create_app(cases_dir, lambda: fake, VERSIONS))
    response = http.post(f"/api/runs{query}", json=sheet_dict)
    assert response.status_code == 422 and "version" in response.json()["error"]
    assert fake.calls == []


@pytest.mark.parametrize("version", [1, 2])
def test_c27_a_run_states_its_version_and_every_model(run, version):
    started = run(version)[0][0]
    assert started["version"] == version
    assert {s["role_id"]: s["model"] for s in started["seats"]} == VERSIONS[version]


def test_c27_the_page_names_every_model_before_a_run(cases_dir):
    http = TestClient(create_app(cases_dir, lambda: None, VERSIONS))
    page = html.unescape(http.get("/").text)
    for model in {*VERSIONS[1].values(), *VERSIONS[2].values()}:
        assert f"<code>{model}</code>" in page
    assert page.count('name="version"') == 2


def test_c26_the_models_in_the_repository_follow_the_rule():
    versions = load_versions(ROOT / "models.json", ADVOCATES | JUDGES)
    assert len(set(versions[1].values())) == 1
    assert len(set(versions[2].values())) == 7
