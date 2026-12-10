"""A run is completed by its dungeon's final boss when the game sends no completion event, as it never
does for groups formed outside the dungeon finder (final_encounters.json). Where the final boss is not
known, killing every boss the game lists for the dungeon completes it."""

import json

import pytest

from app.reconciliation import consolidate
from app.reconciliation.final_encounters import CATALOG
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


# Alcaz Prison's bosses in the order a group killed them on 2026-12-09, and in the client's encounter
# order. The two disagree on which boss is last, so the dungeon lists every boss instead.
ALCAZ = (2994, "Alcaz Prison")
ALCAZ_AS_CLEARED = [3403, 3410, 3418, 3409, 3415]
ALCAZ_CLIENT_ORDER = [3403, 3410, 3418, 3415, 3409]


@pytest.mark.parametrize("bosses", [ALCAZ_AS_CLEARED, ALCAZ_CLIENT_ORDER], ids=["as-cleared", "client-order"])
def test_killing_every_boss_completes_a_dungeon_whose_final_boss_is_not_known(db, settings, bosses):
    ingest(db, settings, batch("install-aaaa1111", [left_after(*ALCAZ, bosses)]))
    (run,) = runs(db)
    assert (run.outcome, run.completion_confidence) == ("completed", "probable")
    assert run.outcome_evidence == [{"kind": "every_boss_killed"}]


@pytest.mark.parametrize("skipped", ALCAZ_AS_CLEARED)
def test_a_run_that_did_not_kill_every_boss_is_not(db, settings, skipped):
    bosses = [b for b in ALCAZ_AS_CLEARED if b != skipped]
    ingest(db, settings, batch("install-aaaa1111", [left_after(*ALCAZ, bosses)]))
    (run,) = runs(db)
    assert (run.outcome, run.completion_confidence) == ("left", "none")


def test_a_wipe_is_not_a_kill(db, settings):
    encounters = [(boss, 300 + i * 300, boss != ALCAZ_AS_CLEARED[-1]) for i, boss in enumerate(ALCAZ_AS_CLEARED)]
    observation = run_observation(
        RunSpec("r-1", observer="u1", map_id=ALCAZ[0], name=ALCAZ[1], state="left", verified=False, duration=3000, encounters=encounters)
    )
    ingest(db, settings, batch("install-aaaa1111", [observation]))
    (run,) = runs(db)
    assert run.outcome == "left"


def test_each_dungeon_has_a_final_boss_or_its_every_boss_list():
    dungeons = json.loads(CATALOG.read_text(encoding="utf-8"))["dungeons"]
    for map_id, d in dungeons.items():
        assert bool(d.get("final")) != bool(d.get("bosses")), (map_id, d["name"])
