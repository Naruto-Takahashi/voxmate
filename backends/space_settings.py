"""Shared connection settings for the local PC and display preview."""
import json
import re
import tempfile
import threading
from pathlib import Path


class SpaceSettings:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()

    def read(self):
        try:
            data = json.loads(self.path.read_text())
            validate(data)
            return data
        except (FileNotFoundError, ValueError):
            return {"revision": 0, "connections": [], "active": ""}

    def save(self, data):
        validate(data)
        with self.lock:
            old = self.read()
            if old["revision"] != data["revision"]:
                return False, old
            state = {**data, "revision": old["revision"] + 1}
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as output:
                temporary = Path(output.name)
                try:
                    output.write(json.dumps(state, ensure_ascii=False).encode())
                    output.flush()
                    temporary.replace(self.path)
                finally:
                    temporary.unlink(missing_ok=True)
            return True, state


def valid_text(value, limit):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= limit


def validate(data):
    if (not isinstance(data, dict) or set(data) != {"revision", "connections", "active"}
            or type(data["revision"]) is not int or data["revision"] < 0
            or not isinstance(data["connections"], list) or len(data["connections"]) > 15
            or not isinstance(data["active"], str)):
        raise ValueError("Invalid settings")
    ids = {""}
    for entry in data["connections"]:
        if not isinstance(entry, dict) or set(entry) != {"connection", "title", "actions"}:
            raise ValueError("Invalid entry")
        connection = entry["connection"]
        if (not isinstance(connection, dict) or set(connection) != {"version", "space", "kind"}
                or type(connection["version"]) is not int or connection["version"] != 1
                or not valid_text(connection["space"], 80)
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", connection["space"])
                or connection["kind"] not in ("card", "task-list") or not valid_text(entry["title"], 80)):
            raise ValueError("Invalid connection")
        key = f'{connection["space"]}/{connection["kind"]}'
        if key in ids:
            raise ValueError("Duplicate connection")
        ids.add(key)
        actions = entry["actions"]
        if not isinstance(actions, list) or len(actions) > 4:
            raise ValueError("Invalid operations")
        action_ids = set()
        for action in actions:
            if (not isinstance(action, dict) or set(action) != {"id", "label"}
                    or not valid_text(action["id"], 48) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", action["id"])
                    or action["id"] in action_ids or not valid_text(action["label"], 32)):
                raise ValueError("Invalid operation")
            action_ids.add(action["id"])
    if data["active"] not in ids:
        raise ValueError("Unknown active connection")
