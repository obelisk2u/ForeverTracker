"""A run is completed by its dungeon's final boss when the game sends no completion event, as it never
does for groups formed outside the dungeon finder (final_encounters.json)."""

import pytest

from app.reconciliation import consolidate
from app.services.moderation import rebuild_all
from tests.factories import RunSpec, batch, run_observation
from tests.helpers import ingest, runs

# Every boss of each dungeon in the order a group kills them; the last one finishes it.
DUNGEONS = [
    (2970, "The Drowned City", [3474, 3511, 3475, 3476, 3478, 3479]),
    (3039, "Krol'dok Stronghold", [3450, 3452, 3449, 3453, 3451]),
]


def left_after(map_id: int, name: str, bosses: list[int]) -> dict:
    encounters = [(boss, 300 + i * 300, True) for i, boss in enumerate(bosses)]
    return run_observation(
        RunSpec("r-1", observer="u1", map_id=map_id, name=name, state="left", verified=False, duration=3000, encounters=encounters)
    )


@pytest.mark.parametrize(("map_id", "name", "bosses"), DUNGEONS)
def test_leaving_after_the_final_boss_is_a_completed_run(db, settings, map_id, name, bosses):
    ingest(db, settings, batch("install-aaaa1111", [left_after(map_id, name, bosses)]))
    (run,) = runs(db)
    assert (run.outcome, run.completion_confidence) == ("completed", "probable")
    assert run.outcome_evidence == [{"kind": "final_encounter_killed", "encounter_id": bosses[-1]}]


@pytest.mark.parametrize(("map_id", "name", "bosses"), DUNGEONS)
def test_leaving_before_the_final_boss_is_not(db, settings, map_id, name, bosses):
    ingest(db, settings, batch("install-aaaa1111", [left_after(map_id, name, bosses[:-1])]))
    (run,) = runs(db)
    assert (run.outcome, run.completion_confidence) == ("left", "none")


def test_a_rebuild_completes_runs_stored_before_the_final_boss_was_known(db, settings, monkeypatch):
    map_id, name, bosses = DUNGEONS[0]
    with monkeypatch.context() as before:
        before.setattr(consolidate, "final_encounters", lambda _dungeon: frozenset())
        ingest(db, settings, batch("install-aaaa1111", [left_after(map_id, name, bosses)]))
    (run,) = runs(db)
    public_id = run.public_id
    assert run.outcome == "left"
    rebuild_all(db, settings)
    (run,) = runs(db)
    assert (run.public_id, run.outcome) == (public_id, "completed")
