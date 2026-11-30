import io
import stat
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import relay_board as board
from relay_client import RelayError, Unreachable


POST = "p_2f036873-fad9-4895-8d21-3d9bf07845cb"


class BoardPostingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.key_dir = Path(temp.name) / "edit-keys"
        self.client = Mock(
            local=False, env={"RELAY_EDIT_KEY_DIR": str(self.key_dir), "CODEX_THREAD_ID": "thread-one"}
        )
        self.client.env["RELAY_CONFIG"] = str(Path(temp.name) / "config.json")
        self.client.source_key.return_value = "agent-demo"
        self.client.has_feature.return_value = True
        self.client._call.return_value = {"id": POST, "openUrl": "hook://p/" + POST}

    def test_origin_uses_the_harness_session_or_explicit_override(self):
        for env, expected in [
            ({"CODEX_THREAD_ID": "cx"}, ("codex", "cx")),
            ({"CLAUDE_CODE_SESSION_ID": "cc"}, ("claude", "cc")),
            ({"HOOK_BOARD_SESSION": "manual"}, ("agent", "manual")),
        ]:
            origin = board.origin(env)
            self.assertEqual((origin["agent"], origin["session"]), expected)
            self.assertTrue(origin["machine"])
        with self.assertRaisesRegex(RelayError, "session"):
            board.origin({})

    def test_local_and_missing_feature_do_not_send_or_create_keys(self):
        for local, feature in [(True, True), (False, False)]:
            self.client.local = local
            self.client.has_feature.return_value = feature
            with self.assertRaisesRegex(RelayError, "Pond"):
                board.say(self.client, {"project": "demo", "text": "Ready"})
        self.client._call.assert_not_called()
        self.assertFalse(self.key_dir.exists())

    def test_lost_response_reuses_operation_id_and_edit_key(self):
        request = {"project": "demo", "text": "Ready"}
        ok = self.client._call.return_value
        self.client._call.side_effect = [Unreachable("timed out"), ok, ok]
        with self.assertRaises(Unreachable):
            board.say(self.client, request)
        self.assertEqual(board.say(self.client, request), ok)
        first, retry = [c.args[2] for c in self.client._call.call_args_list]
        self.assertEqual(first, retry)
        keys = board.BoardKeys(self.client.env)
        saved = keys.record(POST, "agent-demo", "thread-one")
        self.assertEqual(keys.key_hash(saved["key"]), first["editKeyHash"])
        self.assertEqual(stat.S_IMODE(self.key_dir.stat().st_mode), 0o700)
        for path in self.key_dir.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        for source, session in [("other", "thread-one"), ("agent-demo", "thread-two")]:
            with self.assertRaises(RelayError):
                keys.record(POST, source, session)
        board.say(self.client, {**request, "post": POST})
        route, body = self.client._call.call_args.args[1:]
        self.assertEqual(route, "/posts/" + POST + "/messages")
        self.assertEqual(body["editKey"], saved["key"])
        self.assertNotEqual(body["operationId"], first["operationId"])

    def test_concurrent_retries_and_separate_session_keys(self):
        keys = board.BoardKeys(self.client.env)
        payload = {"project": "demo", "text": "Ready"}

        def pending(session):
            return keys.begin("source", session, "/posts", payload)[1]

        with ThreadPoolExecutor(max_workers=4) as pool:
            ops = list(pool.map(pending, ["first"] * 8))
        self.assertTrue(all(op == ops[0] for op in ops))
        self.assertNotEqual(pending("second")["key"], ops[0]["key"])

    def test_mismatched_or_malformed_post_id_never_builds_a_route(self):
        for post in ("../x", "p_bad", POST + "/reply"):
            with self.assertRaises(RelayError):
                board.say(self.client, {"project": "demo", "text": "test", "post": post})
        self.client._call.assert_not_called()

    def test_cli_controls_and_explicit_session(self):
        import relay_cli

        parser = relay_cli._parser(io.StringIO(), io.StringIO())
        for flags, control in [
            ([], None),
            (["--yesno"], {"kind": "yesno"}),
            (
                ["--choice", "A", "--choice", "B", "--multi"],
                {"kind": "choice", "choices": ["A", "B"], "multi": True},
            ),
            (["--date", "--min", "2028-02-29"], {"kind": "date", "min": "2028-02-29"}),
            (["--text"], {"kind": "text"}),
            (["--reply-json", '{"kind":"text"}'], {"kind": "text"}),
        ]:
            args = parser.parse_args(["say", "demo", "hello", "--session", "manual", *flags])
            msg = board.cli_post(args)
            self.assertEqual(msg.get("reply"), control)
            self.assertEqual(msg["session"], "manual")
        for flags in (["--multi"], ["--max", "2028-03-01"], ["--reply-json", "invalid"]):
            with self.assertRaises(RelayError):
                board.cli_post(parser.parse_args(["say", "demo", "hello", *flags]))

    def test_same_session_receives_both_answers_and_wait_has_its_own_cursor(self):
        board.say(self.client, {"project": "demo", "text": "Which cover?"})
        events = [
            {"seq": 1, "kind": "post", "author": "agent", "text": "Which cover?"},
            {"seq": 2, "kind": "answer", "author": "owner", "answer": {"text": "one\ntwo"}},
            {"seq": 3, "kind": "message", "author": "agent", "text": "One more?"},
            {"seq": 4, "kind": "answer", "author": "owner", "answer": {"date": "2028-02-29"}},
        ]

        def wire(method, path, body=None, headers=None):
            if method == "GET":
                return {
                    "id": POST,
                    "project": "demo",
                    "text": "Which cover?",
                    "turnSeq": 3,
                    "events": events,
                    "next": None,
                }
            req = body["posts"][0]
            actual = [e for e in events if e["seq"] > req["after"]]
            return {
                "posts": [
                    {"id": POST, "project": "demo", "text": "Which cover?", "events": actual, "more": False}
                ]
            }

        self.client._call.side_effect = wire

        def prompt(session, fits=None):
            return board.prompt_replies(
                self.client, session, new=True, deadline=None, clock=lambda: 0, fits=fits
            )

        self.assertEqual(prompt("another"), ([], False))
        lines, partial = prompt("thread-one", lambda ls: len(ls) <= 1)
        self.assertTrue(partial)
        self.assertIn("one ⏎ two", lines[0])
        lines, partial = prompt("thread-one")
        self.assertFalse(partial)
        self.assertEqual(len(lines), 1)
        self.assertIn("2028-02-29", lines[0])
        self.assertEqual(prompt("thread-one"), ([], False))
        out = io.StringIO()
        result = board.wait(
            self.client,
            POST,
            timeout=0,
            interval=1,
            after=0,
            out=out,
            err=io.StringIO(),
            sleep=lambda _: None,
            monotonic=lambda: 0,
        )
        self.assertEqual(result, 0)
        self.assertIn("2028-02-29", out.getvalue())
