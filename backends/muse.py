import asyncio
import json
import os
from pathlib import Path
import uuid


def _session_uuid(name):
    try:
        return str(uuid.UUID(name))
    except ValueError:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "voxmate:muse-session:" + name))


class MuseSession:
    def __init__(self, workdir, default_speaker_id, build_preamble_fn,
                 describe_step_fn, clean_for_speech_fn):
        state_dir = Path(os.environ.get("MUSEGADGET_STATE_DIR", Path.home() / ".local/share/voxmate/muse"))
        self.socket = Path(os.environ.get("MUSEGADGET_SOCKET", state_dir / "service.sock"))
        self.clean_for_speech_fn = clean_for_speech_fn
        # 指定すると、メインチャットではなくこの名前のサイドチャットへ送る（未作成なら最初のメッセージで作られる）
        # Muse はサイドチャット ID に UUID を要求する。名前（例: voxmate-echo）なら、そこから決まった UUID を作る
        name = os.environ.get("VOXMATE_MUSE_SESSION", "").strip()
        self.session_id = _session_uuid(name) if name else ""
        self.conversation_id = "muse"
        self.model = "muse"
        self.proc = None
        self.lock = asyncio.Lock()

    async def start(self):
        pass

    async def stop(self):
        pass

    async def set_model(self, model):
        pass

    async def ask_events(self, user_text, speaker_id=None, reset=False):
        async with self.lock:
            try:
                reader, writer = await asyncio.open_unix_connection(str(self.socket))
                try:
                    message = {"message": user_text, "wait": 90}
                    if self.session_id:
                        message["session_id"] = self.session_id
                    writer.write(json.dumps(message, ensure_ascii=False).encode() + b"\n")
                    await writer.drain()
                    data = await asyncio.wait_for(reader.readline(), timeout=110)
                    reply = json.loads(data)
                finally:
                    writer.close()
                    await writer.wait_closed()
            except (OSError, asyncio.TimeoutError, ValueError) as exc:
                raise RuntimeError("Muse への接続に失敗しました。") from exc
            if not isinstance(reply, dict) or not reply.get("ok") or not isinstance(reply.get("reply"), str):
                raise RuntimeError("Muse から返答を受け取れませんでした。")
            if reply.get("partial"):
                raise RuntimeError("Muse の返答が時間内に完了しませんでした。")
            yield {"type": "text", "text": reply["reply"]}

    async def ask_deltas(self, user_text, speaker_id=None, reset=False):
        async for event in self.ask_events(user_text, speaker_id, reset):
            yield event["text"]

    async def ask(self, user_text, speaker_id=None, reset=False):
        parts = [part async for part in self.ask_deltas(user_text, speaker_id, reset)]
        return self.clean_for_speech_fn("".join(parts)), self.conversation_id
