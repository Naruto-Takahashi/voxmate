"""Use the paired Gadget connection to access the Muse ToDo Space."""
import asyncio
import hashlib
import json
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


class MuseTasks:
    def __init__(self, base_dir):
        self.script = base_dir / "tools/muse_todo_action.py"
        self.python = Path(os.environ.get(
            "VOXMATE_MUSE_SDK_PYTHON",
            "~/.local/share/voxmate/muse-sdk/venv/bin/python",
        )).expanduser()
        self.lock = asyncio.Lock()
        self.cached = None
        self.expires = 0.0

    async def call(self, slug, action, args):
        process = await asyncio.create_subprocess_exec(
            str(self.python), str(self.script), slug, action,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            output, _ = await asyncio.wait_for(process.communicate(json.dumps(args).encode()), 25)
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()
        if process.returncode:
            raise RuntimeError(f"Muse action {action} failed")
        return json.loads(output)

    async def snapshot(self, slug, *, fresh=False):
        if not fresh and self.cached and self.cached[0] == slug and time.monotonic() < self.expires:
            return self.cached[1]
        data = await self.call(slug, "listTodos", {})
        tasks = [
            {
                "id": row["id"], "time": row.get("scheduledTime") or row.get("dueTime") or "",
                "title": row["title"], "done": row["status"] == "done",
            }
            for row in data["todos"]
        ]
        digest = hashlib.sha256(json.dumps(tasks, sort_keys=True).encode()).hexdigest()
        state = {"revision": int(digest[:12], 16), "tasks": tasks, "source": "muse"}
        self.cached = slug, state
        self.expires = time.monotonic() + 6
        return state

    async def add(self, slug, title, slot):
        today = datetime.now(ZoneInfo("Asia/Tokyo")).date().isoformat()
        await self.call(slug, "addTodo", {
            "title": title, "dueDate": today,
            "scheduledDate": today, "scheduledTime": slot,
        })

    async def set_done(self, slug, task_id, done):
        result = await self.call(slug, "setTodoDone", {"id": task_id, "done": done})
        if not result["ok"]:
            raise RuntimeError("Muse task was not found")
