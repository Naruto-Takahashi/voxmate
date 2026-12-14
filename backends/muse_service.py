"""Run the official Gadget service with chat access and no device commands."""
import os
from pathlib import Path

from musegadget import config, identity
from musegadget.executor import Account, Executor, error
from musegadget.service import run_service


class ChatOnlyExecutor(Executor):
    def specs(self, **kwargs):
        return {}

    def run(self, command, params, timeout_ms=None):
        return error("Device commands are disabled.")


if __name__ == "__main__":
    state_dir = Path(os.environ.get("MUSEGADGET_STATE_DIR", Path.home() / ".local/share/voxmate/muse"))
    state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.environ.setdefault("MUSEGADGET_STATE_DIR", str(state_dir))
    os.environ.setdefault("MUSEGADGET_SOCKET", str(state_dir / "service.sock"))
    run_service(identity.load_or_create(), ChatOnlyExecutor(Account.current()), config.sdk_token())
