"""Read a VoxMate card (voxmateCard) or run one of its actions (voxmateRun) through the paired Gadget SDK."""
import asyncio
import json
import re
import uuid
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from muse_todo_action import call_action


def validate_card(data, *, require_done=False):
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Unsupported list version")
    title = data.get("title")
    items = data.get("items")
    if not isinstance(title, str) or not title.strip() or len(title) > 80:
        raise ValueError("Invalid list title")
    if not isinstance(items, list) or len(items) > 200:
        raise ValueError("Invalid item count")

    result = []
    ids = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid item")
        key, label = item.get("id"), item.get("title")
        if not isinstance(key, str) or not key.strip() or len(key) > 80 or key in ids:
            raise ValueError("Invalid or duplicate ID")
        if not isinstance(label, str) or not label.strip() or len(label) > 120:
            raise ValueError("Invalid item title")
        row = {"id": key, "title": label}
        if require_done or "done" in item:
            if type(item.get("done")) is not bool:
                raise ValueError("Invalid completion state")
            row["done"] = item["done"]
        for field, limit in (("detail", 80), ("value", 32)):
            if field in item:
                value = item[field]
                if not isinstance(value, str) or len(value) > limit:
                    raise ValueError(f"Invalid {field}")
                row[field] = value
        ids.add(key)
        result.append(row)
    actions = data.get("actions", [])
    if not isinstance(actions, list) or len(actions) > 4:
        raise ValueError("Invalid action list")
    buttons = []
    action_ids = set()
    for action in actions:
        if not isinstance(action, dict):
            raise ValueError("Invalid action")
        action_id, label = action.get("id"), action.get("label")
        if not isinstance(action_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", action_id):
            raise ValueError("Invalid action ID")
        if action_id in action_ids or not isinstance(label, str) or not label.strip() or len(label) > 32:
            raise ValueError("Invalid action label or duplicate action")
        action_ids.add(action_id)
        buttons.append({"id": action_id, "label": label})
    return {"title": title, "items": result, "actions": buttons}


READ_ACTIONS = {"task-list": "voxmateList", "card": "voxmateCard"}
async def read_card(slug, kind):
    return validate_card(await call_action(slug, READ_ACTIONS[kind], {}), require_done=kind == "task-list")


async def run_card_action(slug, kind, action_id, request_id, label):
    card = await read_card(slug, kind)
    if {"id": action_id, "label": label} not in card["actions"]:
        raise PermissionError("Action is not declared on the current card")
    reply = await call_action(slug, "voxmateRun", {"actionId": action_id, "requestId": request_id})
    if not isinstance(reply, dict) or reply.get("ok") is not True:
        raise RuntimeError("Space has not confirmed the action")
    return await read_card(slug, kind)


if __name__ == "__main__":
    slug, kind, *operation = sys.argv[1:]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", slug) or kind not in READ_ACTIONS:
        raise SystemExit("Invalid Space connection")
    try:
        if operation:
            action, request, label = operation
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", action):
                raise ValueError("Invalid action ID")
            result = asyncio.run(run_card_action(slug, kind, action, str(uuid.UUID(request)), label))
        else:
            result = asyncio.run(read_card(slug, kind))
    except PermissionError:
        raise SystemExit(4) from None
    except ValueError:
        raise SystemExit(3) from None
    except (RuntimeError, OSError, TimeoutError, KeyError):
        raise SystemExit(2) from None
    print(json.dumps(result, ensure_ascii=False))
