import unittest
from unittest.mock import AsyncMock, Mock, patch

import server


class WakeStreamTests(unittest.IsolatedAsyncioTestCase):
    async def replay(self, frames):
        ws = AsyncMock()
        ws.receive.side_effect = [*frames, {"type": "websocket.disconnect"}]
        model = Mock()
        model.predict.return_value = {"wake": 0.99}
        with (
            patch.object(server, "_has_kws_model", return_value=True),
            patch.object(server, "_create_kws_model", return_value=model),
            patch.object(server, "KWS_VERIFY", True),
            patch.object(server, "_warm_wake_verifier"),
            patch.object(server, "_verify_wake_phrase", return_value=(True, "")) as verify,
        ):
            await server.ws_kws(ws)
        return verify, [call.args[0]["type"] for call in ws.send_json.await_args_list]

    async def test_silence_cannot_consume_next_wake(self):
        quiet = bytes(2560)
        speech = b"\x00\x04" * 1280
        tail = b"\x00\x03" * 1280
        verify, messages = await self.replay([
            {"type": "websocket.receive", "bytes": quiet + speech},
            {"type": "websocket.receive", "bytes": tail * 3},
        ])
        self.assertEqual(messages, ["candidate", "woke"])
        self.assertTrue(verify.call_args.args[0].endswith(tail * 3))

    async def test_reset_discards_unverified_candidate(self):
        awaitable = self.replay([
            {"type": "websocket.receive", "bytes": b"\x00\x04" * 1280},
            {"type": "websocket.receive", "text": '{"type":"reset"}'},
            {"type": "websocket.receive", "bytes": bytes(2560 * 4)},
        ])
        verify, messages = await awaitable
        verify.assert_not_called()
        self.assertNotIn("woke", messages)
