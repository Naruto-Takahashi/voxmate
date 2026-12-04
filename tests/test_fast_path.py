import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from fast_path import try_fast_path


class FastPathTests(unittest.TestCase):
    def _run(
        self,
        text: str,
        speaker_id: int = 3,
        timers: list | None = None,
        devices: list | None = None,
    ):
        added = []
        active = list(timers or [])

        async def add_timer(
            seconds=None,
            at=None,
            label="タイマー",
            kind="alarm",
            silent=None,
            action=None,
        ):
            item = {
                "seconds": seconds,
                "at": at,
                "label": label,
                "kind": kind,
                "silent": silent,
                "action": action,
            }
            added.append(item)
            return item

        def list_timers():
            return active

        def cancel_timers(all_timers=True):
            n = len(active)
            if all_timers:
                active.clear()
            return n

        with tempfile.TemporaryDirectory() as td:
            wd = Path(td)
            if devices is not None:
                mem = wd / "memory"
                mem.mkdir(parents=True, exist_ok=True)
                (mem / "switchbot-devices.json").write_text(
                    json.dumps({"devices": devices, "remotes": []}),
                    encoding="utf-8",
                )
                scripts_dir = wd / "scripts"
                scripts_dir.mkdir(parents=True, exist_ok=True)
                sb_stub = scripts_dir / "sb"
                sb_stub.write_text('#!/usr/bin/env bash\necho \'{"statusCode": 100}\'\n', encoding="utf-8")
                sb_stub.chmod(0o755)
            reply = asyncio.run(
                try_fast_path(
                    text,
                    speaker_id,
                    wd,
                    wd,
                    {"add": add_timer, "list": list_timers, "cancel": cancel_timers},
                )
            )
            return reply, added, active

    def test_clock(self):
        reply, _, _ = self._run("今何時？", speaker_id=3)
        self.assertIsNotNone(reply)
        self.assertIn("時", reply)
        self.assertTrue(reply.endswith("のだ！"))

    def test_clock_ignores_calendar_question(self):
        reply, _, _ = self._run("今日の予定は何時から？")
        self.assertIsNone(reply)

    def test_relative_timer_and_reminder(self):
        reply, added, _ = self._run("3分後にカップ麺のタイマーかけて", speaker_id=8)
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["seconds"], 180)
        self.assertEqual(added[0]["label"], "カップ麺")
        self.assertEqual(added[0]["kind"], "alarm")
        self.assertTrue(reply.endswith("たよ！"))

        reply2, added2, _ = self._run("19時にゴミ出しリマインドして", speaker_id=2)
        self.assertEqual(len(added2), 1)
        self.assertEqual(added2[0]["at"], "19:00")
        self.assertEqual(added2[0]["kind"], "reminder")
        self.assertTrue(reply2.endswith("ましたわ！"))

        reply3, _, _ = self._run("5分後にタイマーかけて", speaker_id=23)
        self.assertTrue(reply3.endswith("ました！"))
        self.assertNotIn("したですよ", reply3)

    def test_timer_cancel(self):
        reply, _, active = self._run(
            "タイマー全部消して",
            timers=[{"id": "1", "label": "テスト", "remaining_sec": 60}],
        )
        self.assertEqual(len(active), 0)
        self.assertIn("1件キャンセル", reply)

    def test_complex_switchbot_falls_back_to_llm(self):
        reply, _, _ = self._run("エアコンを25度で暖房にして")
        self.assertIsNone(reply)

    def test_one_hour_not_misread_as_one_oclock(self):
        reply, added, _ = self._run("1時間半後にタイマーかけて", speaker_id=3)
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["seconds"], 5400)
        self.assertIsNone(added[0]["at"])
        self.assertIn("1時間30分後", reply)

    def test_timed_switchbot_desk_lamp(self):
        devs = [{"id": "3C84279FE40E", "name": "デスクランプ", "type": "Plug Mini (JP)"}]

        # 1時間経ったらデスクランプを消して（1時への誤マッチなし＋turnOff＋消音）
        reply, added, _ = self._run("1時間経ったらデスクランプを消してほしいです。タイマーセット。", devices=devs)
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["seconds"], 3600)
        self.assertIsNone(added[0]["at"])
        self.assertTrue(added[0]["silent"])
        self.assertEqual(added[0]["action"], {"type": "switchbot", "device": "3C84279FE40E", "command": "turnOff"})
        self.assertIn("1時間後にデスクランプを消す", reply)

        # 30分だけデスクランプをつけて（即時点灯＋30分後に消灯＋消音）
        reply2, added2, _ = self._run("30分だけデスクランプをつけて", devices=devs)
        self.assertEqual(len(added2), 1)
        self.assertEqual(added2[0]["seconds"], 1800)
        self.assertTrue(added2[0]["silent"])
        self.assertEqual(added2[0]["action"], {"type": "switchbot", "device": "3C84279FE40E", "command": "turnOff"})
        self.assertIn("デスクランプをつけて、30分後に消す", reply2)

        # 音も鳴らして指定時は silent=False
        _, added3, _ = self._run("15分後にデスクランプを消して。音も鳴らして", devices=devs)
        self.assertEqual(len(added3), 1)
        self.assertEqual(added3[0]["seconds"], 900)
        self.assertFalse(added3[0]["silent"])


if __name__ == "__main__":
    unittest.main()
