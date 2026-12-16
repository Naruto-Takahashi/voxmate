"""Call a task action with the paired Muse Gadget SDK."""
import asyncio
import sys
import re
import os
os.environ.setdefault('MUSEGADGET_STATE_DIR', os.path.expanduser('~/.local/share/voxmate/muse'))
from musegadget import config, identity, muse_api, server_hosts, __version__
from musegadget.link_client import DeviceDescription, LinkSession
import json
import uuid


async def call_action(slug, action, args):
    pairing = config.load_json(config.PAIRING_FILE)
    ident = identity.load_or_create()
    node_id = ident.paired_node_id(pairing)
    if not node_id:
        raise RuntimeError("No paired gadget")
    vms, status = await asyncio.to_thread(
        muse_api.fetch_vms_with_status,
        pairing["access_token"],
        muse_api.api_root(pairing.get("api_url_v2", "")),
    )
    if status != 200 or len(vms) != 1:
        raise RuntimeError("Expected exactly one accessible Muse VM")
    vm = vms[0]
    owner = config.pairing_owner(pairing)
    session = LinkSession(
        noise_host=server_hosts.noise_host(pairing.get("noise_host")),
        vm_id=muse_api.vm_session_id(vm), vm_auth_token=vm["vm_auth_token"],
        app_id="hatch-web", register_device=False,
        device=DeviceDescription(node_id, "VoxMate", __version__, {}),
        run_command=lambda *args: {"ok": False},
        owner_guard=lambda: config.pairing_is(owner),
    )
    from musegadget.link_client import Header

    stop = asyncio.Event()
    connection = asyncio.create_task(session.run(stop))
    try:
        await session.wait_transport_ready(timeout=12)
        body = json.dumps({"action": action, "args": args, "actionCallId": str(uuid.uuid4())})
        response = await session.request(
            "POST", f"/spaces/v2/{slug}/actions", body.encode(),
            headers=session._http_headers([Header("Content-Type", "application/json")]),
            timeout=8,
        )
        if not response["ok"]:
            raise RuntimeError(f"Muse action returned HTTP {response['status']}")
        return response["response"]["data"]
    finally:
        stop.set()
        await connection


if __name__ == "__main__":
    slug, action = sys.argv[1:]
    if not re.fullmatch(r"[a-z0-9-]{1,80}", slug):
        raise SystemExit("Invalid Space slug")
    if action not in {"listTodos", "addTodo", "setTodoDone"}:
        raise SystemExit("Unsupported task action")
    print(json.dumps(asyncio.run(call_action(slug, action, json.load(sys.stdin))), ensure_ascii=False))
