import asyncio
from unittest.mock import AsyncMock

import server


def test_muse_task_update_uses_stable_id_and_preserves_other_rows(monkeypatch):
    bridge = server.muse_tasks
    slug = "test-space"
    initial = {"revision": 123, "source": "muse", "tasks": [
        {"id": 10, "title": "same", "time": "", "done": False},
        {"id": 11, "title": "same", "time": "", "done": False},
    ]}
    updated = {"revision": 456, "source": "muse", "tasks": [
        initial["tasks"][0], {**initial["tasks"][1], "done": True},
    ]}
    monkeypatch.setattr(bridge, "snapshot", AsyncMock(side_effect=[initial, updated, updated]))
    set_done = AsyncMock()
    monkeypatch.setattr(bridge, "set_done", set_done)
    request = server.HomeTaskUpdate(revision=123, tasks=updated["tasks"])

    async def exercise():
        assert await server.update_muse_tasks(slug, request) == updated
        assert (await server.update_muse_tasks(slug, request)).status_code == 409

    asyncio.run(exercise())
    set_done.assert_awaited_once_with(slug, 11, True)
