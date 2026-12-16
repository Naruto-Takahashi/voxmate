"""Probe bidirectional Muse file transport using isolated synthetic records."""
import asyncio
import os
os.environ.setdefault('MUSEGADGET_STATE_DIR', os.path.expanduser('~/.local/share/voxmate/muse'))
from musegadget import config, identity, muse_api, server_hosts, __version__
from musegadget.link_client import DeviceDescription, LinkSession
import argparse
import json
import uuid


async def probe(run, phase, wait_seconds):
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
        root = f"gadget-data/voxmate-test-{run}"
        if phase in {"send", "action"}:
            operations = [
                {"op_id": "vo-1", "action": "add", "id": "echo-1", "title": "Synthetic Echo task"},
                {"op_id": "vo-2", "action": "done", "id": "muse-1"},
            ]
        if phase == "action":
            request = {
                "action": "syncVoxmateTest",
                "args": {"input": operations + operations},
                "actionCallId": str(uuid.uuid4()),
            }
            reply = await session.request(
                "POST", f"/spaces/v2/voxmate-test-{run[:6]}/actions",
                json.dumps(request).encode(),
                headers=session._http_headers([Header("Content-Type", "application/json")]),
                timeout=12,
            )
        elif phase == "send":
            boundary = uuid.uuid4().hex
            parts = [
                f'Content-Disposition: form-data; name="path"\r\n\r\n{root}/input.json',
                'Content-Disposition: form-data; name="overwrite"\r\n\r\nfalse',
                'Content-Disposition: form-data; name="file"; filename="input.json"\r\n'
                'Content-Type: application/json\r\n\r\n' + json.dumps(operations + operations),
            ]
            body = "".join(f"--{boundary}\r\n{part}\r\n" for part in parts)
            body += f"--{boundary}--\r\n"
            reply = await session.request(
                "POST", "/fs/upload", body.encode(),
                headers=session._http_headers([Header("Content-Type", f"multipart/form-data; boundary={boundary}")]),
                timeout=8,
            )
        else:
            deadline = asyncio.get_running_loop().time() + wait_seconds
            while True:
                reply = await session.request(
                    "GET", f"/fs/raw/{root}/output.json",
                    headers=session._http_headers(), timeout=8,
                )
                if reply["status"] != 404 or asyncio.get_running_loop().time() >= deadline:
                    break
                await asyncio.sleep(2)
        if not reply["ok"]:
            raise RuntimeError(f"Muse API returned HTTP {reply['status']}")
        if phase in {"check", "action"}:
            result = reply["response"]
            if phase == "action":
                result = result["data"]
            rows = result["tasks"]
            if len(rows) != 3 or {row["id"]: row["done"] for row in rows} != {
                "echo-1": False, "muse-1": True, "muse-2": False
            } or set(result["applied"]) != {"vo-1", "vo-2"} or len(result["applied"]) != 2:
                raise RuntimeError("Unexpected tasks or acknowledgments")
        print(f"{phase}: HTTP {reply['status']}")
    finally:
        stop.set()
        await connection


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test the private Muse file transport with synthetic tasks")
    parser.add_argument("phase", choices=["send", "check", "action"])
    parser.add_argument("run", type=uuid.UUID)
    parser.add_argument("--wait-seconds", type=int, choices=range(121), metavar="0–120", default=0)
    args = parser.parse_args()
    asyncio.run(probe(args.run.hex, args.phase, args.wait_seconds))
