import json

import pytest

from backends.space_settings import SpaceSettings

ENTRY = {
    "connection": {"version": 1, "space": "menu-space", "kind": "card"},
    "title": "献立",
    "actions": [{"id": "next-menu", "label": "別の献立を見る"}],
}


def test_save_increments_revision_and_rejects_stale(tmp_path):
    store = SpaceSettings(tmp_path / "s.json")
    assert store.read() == {"revision": 0, "connections": [], "active": ""}
    saved, state = store.save({"revision": 0, "connections": [ENTRY], "active": "menu-space/card"})
    assert saved and state["revision"] == 1
    saved, latest = store.save({"revision": 0, "connections": [], "active": ""})
    assert not saved and latest == state


@pytest.mark.parametrize("data", [
    {"revision": 0, "connections": [], "active": "unknown/card"},
    {"revision": 0, "connections": [ENTRY, ENTRY], "active": ""},
    {"revision": 0, "connections": [{**ENTRY, "connection": {**ENTRY["connection"], "space": "Bad Slug"}}], "active": ""},
    {"revision": 0, "connections": [{**ENTRY, "actions": [{"id": "x", "label": "y"}] * 2}], "active": ""},
    {"revision": 0, "connections": [], "active": "", "extra": 1},
])
def test_rejects_invalid(tmp_path, data):
    with pytest.raises(ValueError):
        SpaceSettings(tmp_path / "s.json").save(data)


def test_corrupt_file_reads_as_empty(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{broken")
    assert SpaceSettings(path).read()["connections"] == []
    path.write_text(json.dumps({"revision": 3, "connections": [], "active": "gone/card"}))
    assert SpaceSettings(path).read()["revision"] == 0
