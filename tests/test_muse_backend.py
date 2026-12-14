import asyncio
import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from backends.muse import MuseSession


class MuseBackendTest(unittest.IsolatedAsyncioTestCase):
    async def test_socket_reply_and_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            socket = str(Path(directory) / "m.sock")
            replies = iter([{"ok": True, "reply": "こんにちは"}, {"ok": True, "partial": True, "reply": "途中"}, []])

            async def handle(reader, writer):
                request = json.loads(await reader.readline())
                self.assertEqual(request["message"], "質問")
                writer.write(json.dumps(next(replies), ensure_ascii=False).encode() + b"\n")
                await writer.drain()
                writer.close()
                await writer.wait_closed()

            server = await asyncio.start_unix_server(handle, path=socket)
            try:
                with patch.dict(os.environ, {"MUSEGADGET_SOCKET": socket}):
                    session = MuseSession(Path('.'), 23, None, None, lambda text: text)
                self.assertEqual(("こんにちは", "muse"), await session.ask("質問"))
                with self.assertRaises(RuntimeError):
                    await session.ask("質問")
                with self.assertRaises(RuntimeError):
                    await session.ask("質問")
            finally:
                server.close()
                await server.wait_closed()

    async def test_side_chat_session_id(self):
        with tempfile.TemporaryDirectory() as directory:
            socket = str(Path(directory) / "m.sock")
            seen = []

            async def handle(reader, writer):
                seen.append(json.loads(await reader.readline()))
                writer.write(json.dumps({"ok": True, "reply": "はい"}, ensure_ascii=False).encode() + b"\n")
                await writer.drain()
                writer.close()
                await writer.wait_closed()

            server = await asyncio.start_unix_server(handle, path=socket)
            try:
                with patch.dict(os.environ, {"MUSEGADGET_SOCKET": socket, "VOXMATE_MUSE_SESSION": "voxmate-echo"}):
                    side = MuseSession(Path('.'), 23, None, None, lambda text: text)
                with patch.dict(os.environ, {"MUSEGADGET_SOCKET": socket, "VOXMATE_MUSE_SESSION": ""}):
                    main = MuseSession(Path('.'), 23, None, None, lambda text: text)
                await side.ask("質問")
                await main.ask("質問")
                self.assertEqual(str(uuid.uuid5(uuid.NAMESPACE_URL, "voxmate:muse-session:voxmate-echo")), seen[0]["session_id"])
                self.assertEqual(seen[0]["session_id"], str(uuid.UUID(seen[0]["session_id"])))
                self.assertNotIn("session_id", seen[1])
            finally:
                server.close()
                await server.wait_closed()

    async def test_missing_socket(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"MUSEGADGET_SOCKET": str(Path(directory) / "missing")}):
                session = MuseSession(Path('.'), 23, None, None, lambda text: text)
            with self.assertRaisesRegex(RuntimeError, "接続"):
                await session.ask("質問")
