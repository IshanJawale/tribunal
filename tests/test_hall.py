"""The throne hall (C28 to C30): decoration that must not carry or hide a result."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tribunal.config import load_versions
from tribunal.web import create_app

ROOT = Path(__file__).parent.parent
STATIC = ROOT / "src" / "tribunal" / "static"
HALL = (STATIC / "hall.js").read_text(encoding="utf-8")
STYLE = (STATIC / "style.css").read_text(encoding="utf-8")
SCRIPT = (STATIC / "app.js").read_text(encoding="utf-8")
SEATS = (
    "jon-snow", "tyrion-lannister", "daenerys-targaryen", "grey-worm",
    "judge-a", "judge-b", "judge-c",
)


@pytest.fixture(scope="module")
def client() -> TestClient:
    versions = load_versions(ROOT / "models.json", SEATS)
    return TestClient(create_app(ROOT / "cases", lambda: None, versions))


@pytest.fixture(scope="module")
def page(client: TestClient) -> str:
    return client.get("/").text


def test_c28_the_page_script_does_not_depend_on_the_scene() -> None:
    assert "import" not in re.sub(r"//.*", "", SCRIPT)
    assert "hall.js" not in SCRIPT


def test_c28_the_scene_is_hidden_from_assistive_technology(page: str) -> None:
    assert '<canvas id="hall" aria-hidden="true">' in page


def test_c28_every_seat_has_a_fire_and_a_scroll(page: str) -> None:
    for seat in SEATS:
        assert page.count(f'data-fire="{seat}"') == 1
        assert page.count(f'data-role="{seat}"') == 1
        assert f'id="emblem-{seat}"' in page


def test_c28_the_app_serves_the_files_the_page_names(client: TestClient, page: str):
    names = set(re.findall(r'(?:src|href)="(/static/[^"]+)"', page))
    names |= {f"/static/{name}" for name in re.findall(r"url\((fonts/[^)]+)\)", STYLE)}
    names.add("/static/vendor/three.min.js")
    for name in names:
        assert client.get(name).status_code == 200, name


def test_the_page_asks_no_other_site_for_anything(page: str) -> None:
    assert not re.search(r'(?:src|href)="(?:https?:)?//', page)
    assert "url(http" not in STYLE


def test_c29_the_scene_is_told_only_the_seat_and_its_state() -> None:
    sent = re.findall(r'CustomEvent\("tribunal:seat", \{ detail: \{([^}]*)\}', SCRIPT)
    assert [part.strip() for part in sent] == ["role: roleId, status"]


def test_c29_the_scene_never_reads_a_verdict_or_the_run() -> None:
    code = re.sub(r"//.*", "", HALL)
    assert not re.search(r"verdict|justified|fetch\(|/api/", code, re.IGNORECASE)


def test_c29_no_style_depends_on_a_verdict_or_singles_out_a_judge() -> None:
    assert not re.search(r"justified|judge-[abc]|data-verdict", STYLE)


def test_c30_reduced_motion_stops_the_scene_and_the_page() -> None:
    assert "prefers-reduced-motion: reduce" in HALL
    assert "const calm = () => STILL.matches ||" in HALL
    assert "if (calm()) still();" in HALL
    still = STYLE.split("prefers-reduced-motion: reduce) {")[1]
    assert "animation: none !important; transition: none !important" in still


def test_c30_the_scene_stops_when_the_page_is_hidden() -> None:
    assert 'addEventListener("visibilitychange", play)' in HALL
    assert "!document.hidden" in HALL
