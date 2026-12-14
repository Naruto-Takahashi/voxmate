"""Pair VoxMate on macOS using the official SDK and a CoreBluetooth transport."""
import argparse
import base64
import getpass
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import threading
import time

from musegadget import config, identity, network, tls
from musegadget.ble_framing import CHUNK_STAGGER_S
from musegadget.ble_setup import SetupController
from musegadget.pair import _verify_and_save
from musegadget.pairing import PairingSession


class MacTransport:
    def __init__(self, executable, name):
        self.process = subprocess.Popen([str(executable), name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self._mtu = 23
        self._lock = threading.Lock()
        self.controller = None
        self.ready = False
        self.error = None

    def mtu(self):
        return self._mtu

    def command(self, action, **values):
        with self._lock:
            if self.process.poll() is None:
                try:
                    self.process.stdin.write(json.dumps({"action": action, **values}) + "\n")
                    self.process.stdin.flush()
                except BrokenPipeError:
                    pass

    def send_packets(self, packets):
        for packet in packets:
            self.command("send", data=base64.b64encode(packet).decode("ascii"))
            time.sleep(CHUNK_STAGGER_S)

    def disconnect(self, delay):
        timer = threading.Timer(delay, self.command, args=("disconnect",))
        timer.daemon = True
        timer.start()

    def read_events(self):
        for line in self.process.stdout:
            event = json.loads(line)
            kind = event.get("event")
            if kind == "ready":
                self.ready = True
                print(f"Muse アプリで {event['name']} を選んでください。", flush=True)
            elif kind == "error":
                self.error = event.get("message", "Bluetooth error")
                break
            elif kind == "subscribe":
                self._mtu = max(23, min(int(event.get("mtu", 23)), 163))
                print("スマートフォンが Bluetooth に接続しました。", flush=True)
            elif kind == "write":
                self.controller.on_write(base64.b64decode(event["data"], validate=True))
            elif kind == "notified":
                print("Bluetooth 応答を送信しました。", flush=True)
            elif kind == "disconnect":
                self.controller.on_disconnect()
                print("スマートフォンとの Bluetooth 接続が切れました。", flush=True)

    def close(self):
        self.command("stop")
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)


def build_helper():
    app = Path.home() / ".local/share/voxmate/muse-sdk/VoxMate Pairing.app"
    contents = app / "Contents"
    executable = contents / "MacOS/VoxMatePairing"
    executable.parent.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_name("muse_ble.swift")
    info = {"CFBundleIdentifier": "app.voxmate.musepairing", "CFBundleName": "VoxMate Pairing", "CFBundleExecutable": "VoxMatePairing", "CFBundlePackageType": "APPL", "NSBluetoothAlwaysUsageDescription": "VoxMate を Muse とペアリングするため Bluetooth を使用します。"}
    with (contents / "Info.plist").open("wb") as out:
        plistlib.dump(info, out)
    if not executable.exists() or executable.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["/usr/bin/swiftc", str(source), "-o", str(executable)], check=True)
        subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(app)], check=True, stdout=subprocess.DEVNULL)
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=Path.home() / ".local/share/voxmate/muse")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("このツールは macOS 用です。")
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(args.state_dir, 0o700)
    os.environ["MUSEGADGET_STATE_DIR"] = str(args.state_dir)
    if config.load_json(config.PAIRING_FILE):
        parser.error("この保存先はペアリング済みです。別の --state-dir を指定してください。")
    token = config.sdk_token() or getpass.getpass("Muse SDK トークン（入力は表示されません）: ").strip()
    os.environ["MUSEGADGET_SDK_TOKEN"] = token
    if not config.sdk_token():
        parser.error("SDK トークンが必要です。")
    tls.client_context()
    ident = identity.load_or_create()
    adapter_version = "0.1.0-macos"
    pairing = PairingSession(node_id=ident.setup_node_id, device_id=ident.device_id, mac=ident.mac, firmware_version=adapter_version, sdk_token=token)
    transport = MacTransport(build_helper(), ident.ble_name)
    completed = threading.Event()

    class Network:
        is_online = staticmethod(network.is_online)
        current_connection_entry = staticmethod(network.current_connection_entry)

    class ObservedSetup(SetupController):
        def handle_message(self, raw, decrypted=False):
            try:
                action = json.loads(raw).get("action")
                if action in {"get_device_info", "pairing_client_hello", "pairing_encrypted", "pairing_client_finished", "wifi_scan", "provision_v2"}:
                    print(f"ペアリング処理: {action}", flush=True)
            except (ValueError, AttributeError):
                pass
            return super().handle_message(raw, decrypted=decrypted)

    controller = ObservedSetup(pairing=pairing, identity=ident, version=adapter_version, transport=transport, network=Network(),
                                 provision=lambda credentials, commit: _verify_and_save(credentials, commit, ident.setup_node_id, token),
                                 on_complete=completed.set)
    transport.controller = controller
    controller.start()
    reader = threading.Thread(target=transport.read_events, daemon=True)
    reader.start()
    try:
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline and not completed.wait(0.2):
            if transport.error or transport.process.poll() is not None:
                break
        if not completed.is_set():
            print(f"ペアリング未完了: {transport.error or '時間切れ、または Bluetooth が停止しました'}", file=sys.stderr)
            return 1
        token_file = args.state_dir / "sdk_token"
        fd = os.open(token_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w") as out:
            out.write(token)
        time.sleep(1.5)
        print("ペアリングが完了しました。")
        return 0
    finally:
        controller.stop()
        transport.close()


if __name__ == "__main__":
    sys.exit(main())
