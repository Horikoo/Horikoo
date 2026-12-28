"""Run with: python -m unittest discover -s tests"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import manage_clients
from reelmaker import clients, music, render, story, youtube
from reelmaker.voice import Line


class ClientTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        patcher = mock.patch.object(clients, "CLIENTS_DIR", self.dir)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, client_id, **data):
        folder = self.dir / client_id
        folder.mkdir()
        (folder / "client.json").write_text(json.dumps({"name": "Test", **data}), encoding="utf-8")

    def test_defaults_are_safe(self):
        self.write("a-b")
        c = clients.load("a-b")
        self.assertFalse(c.enabled)
        self.assertEqual(c.privacy, "private")
        self.assertEqual(c.token_env, "YT_REFRESH_TOKEN_A_B")

    def test_never_uses_another_channels_token(self):
        self.write("cafe")
        env = {"YT_CLIENT_ID": "x", "YT_CLIENT_SECRET": "x", "YT_REFRESH_TOKEN": "owner"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertTrue(youtube.credentials_available())
            self.assertFalse(youtube.credentials_available(clients.load("cafe").token_env))

    def test_mistakes_are_reported_together(self):
        self.write("bad", language="ko", voice="ja-male", privacy="open", title_color="red", enabled="yes", colour="x")
        with self.assertRaises(clients.ClientError) as e:
            clients.load("bad")
        self.assertIn("enabled", str(e.exception))
        self.assertIn("colour", str(e.exception))
        self.write("bad2", voice="ja-male", privacy="open", title_color="red", tones=[], content_type="info")
        with self.assertRaises(clients.ClientError) as e:
            clients.load("bad2")
        for key in ("voice", "privacy", "title_color", "tones", "topics"):
            self.assertIn(key, str(e.exception))

    def test_unsafe_ids_are_rejected(self):
        for bad in ("../x", "A", "a_b", "a b", "", "_template"):
            with self.assertRaises(clients.ClientError):
                clients.load(bad)

    def test_matrix(self):
        self.write("on", enabled=True, days=["mon"])
        self.write("off", enabled=False)
        self.write("broken", enabled=True, privacy="nope")
        ids = lambda **k: [c["id"] for c in manage_clients.matrix(**k)]
        self.assertEqual(ids(today="mon"), ["on"])
        self.assertEqual(ids(today="tue"), [])
        self.assertEqual(ids(only="off"), ["off"])

    def test_prompts_include_client_wishes(self):
        self.write("tips", content_type="info", topics=["t"], facts=["FACT {x}"], avoid=["AVOID"], tones=["warm"])
        self.write("true", instructions="TONE")
        with mock.patch.object(story, "_ask_claude", return_value={}) as ask:
            story.generate_client_short(clients.load("tips"), ["OLD"], "TOPIC")
            system, prompt = ask.call_args.args[:2]
            self.assertIn("useful tip", system)
            for text in ("FACT {x}", "AVOID", "OLD", "TOPIC"):
                self.assertIn(text, prompt)
            story.generate_client_short(clients.load("true"), [], "TOPIC")
            system, prompt = ask.call_args.args[:2]
            self.assertIn("genuinely real", system)
            self.assertIn("TONE", prompt)

    def test_limit_tones(self):
        s = {"scenes": [{"tone": "rain"}, {"tone": "warm"}]}
        self.assertEqual([x["tone"] for x in story.limit_tones(s, ["warm"])["scenes"]], ["warm", "warm"])

    def test_original_channel_look_is_unchanged(self):
        out = self.dir / "s.ass"
        render.write_ass({"title": "T"}, [Line("hi", out, 1.0, -1)], [0.2], 3.0, out, "ko")
        text = out.read_text(encoding="utf-8")
        for style in ("Sub,NanumMyeongjo,76,&H00FFFFFF", "Hook,NanumMyeongjo,84,&H00E8F4FF",
                      "Title,NanumMyeongjo,60,&H00D9ECFF"):
            self.assertIn(style, text)
        self.assertNotIn(",Brand,,", text)


class MusicTests(unittest.TestCase):
    def test_every_short_length_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            for seconds in (12.5, 14.0, 15.1, 17.5, 19.2):
                self.assertTrue(music.compose(seconds, Path(tmp) / "m.wav", seed=1).exists())


class WrapTests(unittest.TestCase):
    def test_japanese_lines_are_balanced(self):
        self.assertEqual(render.wrap("ハチは毎日、渋谷駅へ通いました。", 15), r"ハチは毎日、渋谷\N駅へ通いました。")
        self.assertEqual(render.wrap("ああああ。いいい", 4), r"ああああ。\Nいいい")


class ShippedProfiles(unittest.TestCase):
    def test_shipped_profiles_are_valid(self):
        for client_id in clients.all_ids():
            clients.load(client_id)


if __name__ == "__main__":
    unittest.main()
