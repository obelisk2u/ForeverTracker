"""pytest entry point for the Lua addon tests."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from harness import REPO, lua_test_files, new_runtime, run_test_file  # noqa: E402


@pytest.mark.parametrize("lua_file", lua_test_files(), ids=lambda p: p.stem)
def test_lua_suite(lua_file):
    results = run_test_file(lua_file)
    assert results, f"{lua_file.name} defined no tests"
    failures = [f"{r['name']}\n{r['err']}" for r in results if not r["ok"]]
    assert not failures, "\n\n".join(failures)


def test_final_bosses_match_the_website():
    """The records window and the website must agree on which boss kill finishes a dungeon."""
    lua = new_runtime()
    lua.execute("Mock.loadAddon(nil)")
    table = lua.eval("Mock.ft.FINAL_ENCOUNTERS")
    in_addon = {int(map_id): {int(e) for e in finals.keys()} for map_id, finals in table.items()}
    catalog = json.loads((REPO / "backend" / "app" / "reconciliation" / "final_encounters.json").read_text(encoding="utf-8"))
    on_website = {int(map_id): {int(e) for e in d["final"]} for map_id, d in catalog["dungeons"].items() if d.get("final")}
    assert in_addon == on_website


def test_every_boss_lists_match_the_website():
    """Where the final boss is not known, the records window and the website must both need the same bosses."""
    lua = new_runtime()
    lua.execute("Mock.loadAddon(nil)")
    table = lua.eval("Mock.ft.EVERY_BOSS")
    in_addon = {int(map_id): {int(e) for e in bosses.keys()} for map_id, bosses in table.items()}
    catalog = json.loads((REPO / "backend" / "app" / "reconciliation" / "final_encounters.json").read_text(encoding="utf-8"))
    on_website = {int(map_id): {int(e) for e in d["bosses"]} for map_id, d in catalog["dungeons"].items() if d.get("bosses")}
    assert in_addon == on_website
    assert 2994 in on_website, "Alcaz Prison is completed by killing every boss"


def test_wings_match_the_website():
    """The records window and the website must split a dungeon's wings by the same bosses."""
    lua = new_runtime()
    lua.execute("Mock.loadAddon(nil)")
    table = lua.eval("Mock.ft.WINGS")
    in_addon = {
        int(map_id): {w["key"]: (w["name"], {int(e) for e in w["bosses"].keys()}) for w in wings.values()}
        for map_id, wings in table.items()
    }
    catalog = json.loads((REPO / "backend" / "app" / "reconciliation" / "final_encounters.json").read_text(encoding="utf-8"))
    on_website = {
        int(map_id): {key: (w["name"], {int(e) for e in w["encounters"]}) for key, w in d["wings"].items()}
        for map_id, d in catalog["dungeons"].items()
        if d.get("wings")
    }
    assert in_addon == on_website
    assert on_website, "the catalog lists wings"
