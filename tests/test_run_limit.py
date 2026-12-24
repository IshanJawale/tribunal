"""C24: a limit on runs at once. Written by the main agent from the specification."""

import asyncio
import threading

from fastapi.testclient import TestClient

from tribunal.web import create_app

ROLES = [
    "jon-snow",
    "tyrion-lannister",
    "daenerys-targaryen",
    "grey-worm",
    "judge-a",
    "judge-b",
    "judge-c",
]


def test_c24_a_run_beyond_the_limit_is_refused_and_calls_no_model(
    cases_dir, sheet_dict, fake_client
):
    started, release = threading.Event(), threading.Event()
    held = fake_client()
    original = held.call

    async def wait_for_release(**kwargs):
        started.set()
        await asyncio.to_thread(release.wait, 10)
        return await original(**kwargs)

    held.call = wait_for_release
    connected = []

    def connect():
        client = held if not connected else fake_client()
        connected.append(client)
        return client

    models = dict.fromkeys(ROLES, "m")
    app = create_app(cases_dir, connect, {1: models, 2: models}, max_runs=1)
    url = "/api/runs?version=1"
    with TestClient(app) as http:
        first = threading.Thread(target=lambda: http.post(url, json=sheet_dict))
        first.start()
        assert started.wait(5)
        refused = http.post(url, json=sheet_dict)
        release.set()
        first.join(10)
        assert refused.status_code == 429 and refused.json()["error"]
        assert len(connected) == 1, "a refused run must not connect to any model"
        again = http.post(url, json=sheet_dict)
        assert again.status_code == 200 and '"finished"' in again.text
