"""Import an existing Muse Gadget pairing (identity.json, pairing.json, sdk_token).

Pair first with something CoreBluetooth is not needed for (the official Linux SDK,
the muse-echo Android app, ESP32 firmware), then copy its state directory here.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

FILES = ("identity.json", "pairing.json", "sdk_token")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="identity.json / pairing.json / sdk_token を含むディレクトリ")
    parser.add_argument("--state-dir", type=Path, default=Path.home() / ".local/share/voxmate/muse")
    parser.add_argument("--force", action="store_true", help="既存のペアリング情報を上書きする")
    args = parser.parse_args()

    missing = [name for name in FILES if not (args.source / name).is_file()]
    if missing:
        parser.error(f"{args.source} に {', '.join(missing)} がありません。")
    for name in ("identity.json", "pairing.json"):
        try:
            json.loads((args.source / name).read_text())
        except ValueError:
            parser.error(f"{name} が JSON として読めません。")
    if not (args.source / "sdk_token").read_text().strip():
        parser.error("sdk_token が空です。")

    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(args.state_dir, 0o700)
    if (args.state_dir / "pairing.json").exists() and not args.force:
        parser.error(f"{args.state_dir} はペアリング済みです。上書きするなら --force を付けてください。")

    for name in FILES:
        target = args.state_dir / name
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as out, (args.source / name).open("rb") as src:
            shutil.copyfileobj(src, out)
    print(f"取り込みました: {args.state_dir}")
    print("注意: 同じペアリングを muse-echo など別の稼働中サービスと共有すると、更新が競合する可能性があります。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
