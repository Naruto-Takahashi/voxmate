import asyncio
import json
import os
import tempfile
import unittest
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

    async def test_missing_socket(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"MUSEGADGET_SOCKET": str(Path(directory) / "missing")}):
                session = MuseSession(Path('.'), 23, None, None, lambda text: text)
            with self.assertRaisesRegex(RuntimeError, "接続"):
                await session.ask("質問")
