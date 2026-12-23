"""Seat progress and call timeout, from specs/specification.md 4.3 and 4.4."""

import asyncio
import inspect

from tribunal.case import load_case
from tribunal.model_client import ModelClient
from tribunal.workflow import Seat, run_tribunal

ADVOCATES = {"jon-snow", "tyrion-lannister", "daenerys-targaryen", "grey-worm"}
JUDGES = {"judge-a", "judge-b", "judge-c"}


def run(case_dir, client):
    """Run the case; return (result, seats delivered before the run returned)."""
    seats = []

    async def on_seat(seat):
        await asyncio.sleep(0)  # only completes if the callback is awaited
        seats.append(seat)
        client.events.append(("seat", seat.role_id))

    async def main():
        models = dict.fromkeys(ADVOCATES | JUDGES, "m")
        result = await run_tribunal(load_case(case_dir), client, models, on_seat=on_seat)
        return result, list(seats)

    return asyncio.run(main())


def test_c19_each_final_seat_is_delivered_once(case_dir, fake_client):
    result, seats = run(case_dir, fake_client())
    assert len(seats) == 7
    assert all(isinstance(seat, Seat) for seat in seats)
    delivered = {seat.role_id: seat for seat in seats}
    assert delivered == {s.role_id: s for s in result.advocates + result.judges}
    assert {seat.role_id for seat in seats[:4]} == ADVOCATES
    assert {seat.status for seat in seats} == {"ok"}


def test_c19_a_seat_appears_as_soon_as_it_is_final(case_dir, fake_client):
    client = fake_client(delays={"grey-worm": 0.3, "judge-c": 0.3})
    run(case_dir, client)
    at = client.events.index
    assert at(("seat", "jon-snow")) < at(("end", "grey-worm"))
    assert at(("seat", "judge-a")) < at(("end", "judge-c"))


def test_c11_c19_judges_arrive_as_not_run_when_an_advocate_fails(case_dir, fake_client):
    result, seats = run(case_dir, fake_client(failures={"jon-snow": 99}))
    assert len(seats) == 7
    assert result.status == "failed"
    by_id = {seat.role_id: seat for seat in seats}
    assert by_id["jon-snow"].status == "failed"
    assert by_id["jon-snow"].failure
    assert {by_id[j].status for j in JUDGES} == {"not_run"}
    assert {seat.role_id for seat in seats[:4]} == ADVOCATES


def test_c12_c19_a_failed_judge_seat_is_delivered(case_dir, fake_client):
    result, seats = run(case_dir, fake_client(failures={"judge-b": 99}))
    assert len(seats) == 7
    assert result.status == "incomplete"
    assert {s.role_id: s.status for s in seats}["judge-b"] == "failed"


def test_c22_a_call_waits_at_most_120_seconds_by_default():
    assert inspect.signature(ModelClient).parameters["timeout_s"].default == 120
