from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import server
from backends.space_settings import SpaceSettings

HOST = "voxmate.test"
SAME = {"Origin": f"https://{HOST}", "Host": HOST}
CARD = {"version": 1, "space": "menu-space", "kind": "card"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "space_settings", SpaceSettings(tmp_path / "space.json"))
    return TestClient(server.app, base_url=f"https://{HOST}")


def test_rejects_cross_origin_writes(client):
    body = {"revision": 0, "connections": [], "active": ""}
    assert client.post("/api/space-settings", json=body, headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/space-card", json=CARD, headers={"Origin": "https://evil.example"}).status_code == 403


def test_saves_settings_with_revision(client):
    body = {"revision": 0, "connections": [{"connection": CARD, "title": "献立", "actions": []}], "active": "menu-space/card"}
    first = client.post("/api/space-settings", json=body, headers=SAME)
    assert first.status_code == 200 and first.json()["revision"] == 1
    assert client.post("/api/space-settings", json=body, headers=SAME).status_code == 409
    assert client.get("/api/space-settings").json()["active"] == "menu-space/card"


def test_unapproved_action_never_reaches_muse(client, monkeypatch):
    spawn = AsyncMock()
    monkeypatch.setattr(server, "run_space_card", spawn)
    run = {**CARD, "action": "next-menu", "label": "別の献立", "requestId": "6f1c1f9e-2b1a-4e55-9e9b-0d5c3c1d2e3f"}
    assert client.post("/api/space-card/run", json=run, headers=SAME).status_code == 403
    spawn.assert_not_awaited()


def test_card_read_maps_errors(client, monkeypatch):
    monkeypatch.setattr(server, "run_space_card", AsyncMock(return_value=(3, b"")))
    response = client.post("/api/space-card", json=CARD, headers=SAME)
    assert response.status_code == 422 and "連携仕様" in response.json()["detail"]
    monkeypatch.setattr(server, "run_space_card", AsyncMock(return_value=(0, b'{"title":"t","items":[],"actions":[]}')))
    assert client.post("/api/space-card", json=CARD, headers=SAME).json()["title"] == "t"
