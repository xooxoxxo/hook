"""The `relay` command through a fake client: stdout, stderr and exit codes. Stdlib only."""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import relay_cli
import relay_client
from relay_client import ConfigMissing, NotFound, PondTooOld, Refused, Unreachable


def flat(text: str) -> str:
    """Text as one line: argparse wraps help at word gaps and after hyphens ("sub-" / "steps")."""
    return re.sub(r"-\s+", "-", " ".join(text.split()))

# Never this Mac's real edit-key folder: a path that does not exist.
NO_KEYS = "/nonexistent/relay-test/edit-keys"
ITEM_ID = "0b8f3f0e-6c1a-4e0b-9a51-2f4f1d9c7a10"
OPEN_URL = "http://127.0.0.1:47823/i/" + ITEM_ID
BIN = Path(__file__).resolve().parent.parent / "bin" / "relay"
ITEM = {"id": ITEM_ID, "projectId": "Acme", "title": "Check Node", "status": "open",
        "payload": {"instructable": {"v": 1, "title": "Check Node", "urgency": "now"}}}


def event(seq, kind, actor, text=None):
    return {"seq": seq, "itemId": ITEM_ID, "kind": kind, "actor": actor, "text": text,
            "at": f"2026-10-11T09:0{seq}:00+00:00"}


class FakeClient:
    def __init__(self):
        self.calls = []
        self.error = None
        self.post_result = {"item": {"id": ITEM_ID}, "openUrl": OPEN_URL}
        self.detail = {"item": dict(ITEM), "events": [event(1, "posted", "session")]}
        self.items = [ITEM]

    def _record(self, *call):
        self.calls.append(call)
        if self.error is not None:
            raise self.error

    def post(self, project, instructable):
        self._record("post", project, instructable)
        return self.post_result

    def get(self, ask_id):
        self._record("get", ask_id)
        return self.detail

    def list(self, status="open", days=36500, kind=None):
        if kind is None:
            self._record("list", status, days)
        else:
            self._record("list", status, days, kind)
        return self.items

    def resolve(self, ask_id, verdict, note=None):
        self._record("resolve", ask_id, verdict, note)
        return {"item": dict(ITEM, status="done" if verdict == "done" else "dismissed")}

    def append(self, ask_id, note, steps, edit_keys=None, refresh_docs=False):
        self._record("append", ask_id, note, steps)
        return self.append_result

    append_result = {"id": ITEM_ID, "rev": 2, "hash": "b" * 64,
                     "added": [{"id": "r2-1", "path": "2"}, {"id": "r2-2", "path": "3"}]}


class CliTest(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        self.factory_kwargs = []

    def factory(self, **kw):
        self.factory_kwargs.append(kw)
        return self.client

    def run_cli(self, *argv, stdin=None):
        out, err = io.StringIO(), io.StringIO()
        code = relay_cli.main(list(argv), stdin=stdin if stdin is not None else io.StringIO(""),
                              stdout=out, stderr=err, env={"RELAY_EDIT_KEY_DIR": NO_KEYS},
                              client_factory=self.factory)
        return code, out.getvalue(), err.getvalue()

    def test_version(self):
        self.assertEqual(self.run_cli("--version"), (0, "relay " + relay_client.VERSION + "\n", ""))

    def test_no_command_is_a_usage_error(self):
        code, out, err = self.run_cli()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("usage: relay", err)

    def test_post_from_stdin_with_bom(self):
        raw = "\ufeff" + json.dumps({"v": 1, "title": "Check Node"})
        stdin = io.TextIOWrapper(io.BytesIO(raw.encode("utf-8")), encoding="utf-8")
        self.assertEqual(self.run_cli("post", "Acme", "--json", "-", stdin=stdin),
                         (0, f"posted {ITEM_ID}\nopen {OPEN_URL}\n", ""))
        self.assertEqual(self.client.calls, [("post", "Acme", {"v": 1, "title": "Check Node"})])

    def test_post_from_file_with_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ask.json"
            path.write_bytes(b"\xef\xbb\xbf" + json.dumps({"v": 1, "title": "Check Node"}).encode())
            code, out, _ = self.run_cli("post", "Acme", "--json", str(path))
        self.assertEqual((code, out), (0, f"posted {ITEM_ID}\nopen {OPEN_URL}\n"))

    def test_post_deduped_without_open_url(self):
        self.client.post_result = {"item": {"id": ITEM_ID}, "deduped": True}
        self.assertEqual(self.run_cli("post", "Acme", "--json", "-", stdin=io.StringIO('{"v":1}')),
                         (0, f"deduped {ITEM_ID}\n", ""))

    def test_post_refused(self):
        self.client.error = Refused(400, "invalid instructable", ["steps: required", "title: too long"])
        self.assertEqual(self.run_cli("post", "Acme", "--json", "-", stdin=io.StringIO('{"v":1}')),
                         (1, "", "refused: invalid instructable\n  steps: required\n  title: too long\n"))

    def test_post_help_explains_substeps(self):
        # argparse wraps help at the terminal width and breaks after the hyphen in "sub-steps"
        # at some widths; pin the width so the joined text compares the same everywhere.
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.SUBSTEPS_SENTENCE), flat(out))

    def test_post_help_says_the_ask_is_the_whole_walkthrough(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.WALKTHROUGH_SHORT), flat(out))

    def test_post_help_explains_questions(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.QUESTIONS_SENTENCE), flat(out))

    def test_post_help_explains_blocking(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.BLOCKING_SENTENCE), flat(out))
        self.assertNotIn("Telegram", relay_cli.BLOCKING_SENTENCE)

    def test_post_help_explains_optional(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.OPTIONAL_SENTENCE), flat(out))
        for word in ("Telegram", "relay post", "relay_post", "MCP", "CLI"):
            self.assertNotIn(word, relay_cli.OPTIONAL_SENTENCE)

    def test_post_help_explains_file_links(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.FILES_SENTENCE), flat(out))
        for word in ("Telegram", "relay post", "relay_post", "MCP", "CLI"):
            self.assertNotIn(word, relay_cli.FILES_SENTENCE)
        self.assertIn("never paste a whole document into an ask", relay_cli.FILES_SENTENCE)

    def test_post_too_old_mailbox_exits_1_with_the_sentence(self):
        self.client.error = PondTooOld("1.0.0", "id", "1.1.0")
        code, out, err = self.run_cli("post", "Acme", "--json", "-", stdin=io.StringIO('{"v":1}'))
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "relay: Your Pond (1.0.0) is older than `id` needs (Pond 1.1.0 or newer). "
                              "Update the Pond, or leave the key out.\n")

    def test_post_bad_input(self):
        code, out, err = self.run_cli("post", "Acme", "--json", "-", stdin=io.StringIO("{nope"))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("relay: --json input isn't valid JSON", err)
        code, _, err = self.run_cli("post", "Acme", "--json", "-", stdin=io.StringIO("[1]"))
        self.assertEqual((code, err), (1, "relay: --json input must be a JSON object\n"))
        self.assertEqual(self.client.calls, [])

    def test_post_unreachable_and_no_config(self):
        self.client.error = Unreachable("Hook isn't running")
        self.assertEqual(self.run_cli("post", "Acme", "--json", "-", stdin=io.StringIO("{}")),
                         (2, "", "relay: Hook isn't running\n"))

        def no_config(**kw):
            raise ConfigMissing("No Hook config; run scripts/install.sh")
        err = io.StringIO()
        code = relay_cli.main(["list"], stdout=io.StringIO(), stderr=err, client_factory=no_config)
        self.assertEqual((code, err.getvalue()), (2, "relay: No Hook config; run scripts/install.sh\n"))

    def test_status_open(self):
        self.assertEqual(self.run_cli("status", ITEM_ID), (0, 'open · Acme · "Check Node"\n', ""))

    def test_status_done_by_session(self):
        self.client.detail = {"item": dict(ITEM, status="done"),
                              "events": [event(1, "posted", "session"), event(2, "resolved", "session", "fixed")]}
        self.assertEqual(self.run_cli("status", ITEM_ID), (0, 'done (by session) · Acme · "Check Node"\n', ""))

    def test_status_with_owner_events(self):
        self.client.detail = {"item": dict(ITEM, status="dismissed"), "events": [
            event(1, "posted", "session"), event(2, "reply", "owner", "line one\nline two"),
            event(3, "declined", "owner")]}
        self.assertEqual(self.run_cli("status", ITEM_ID)[1],
                         'dismissed (by owner) · Acme · "Check Node"\n'
                         '2026-10-11T09:02:00+00:00 reply: "line one ⏎ line two"\n'
                         "2026-10-11T09:03:00+00:00 skipped\n")

    def test_status_prints_moved(self):
        self.client.detail = {"item": dict(ITEM), "events": [
            event(1, "posted", "session"), event(2, "moved", "owner", "Fish Pond"),
            event(3, "reply", "owner", "ok")]}
        self.assertEqual(self.run_cli("status", ITEM_ID)[1],
                         'open · Acme · "Check Node"\n'
                         "2026-10-11T09:02:00+00:00 Moved to Fish Pond by the owner\n"
                         '2026-10-11T09:03:00+00:00 reply: "ok"\n')
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertEqual(data["ownerEvents"][0],
                         {"kind": "moved", "text": "Fish Pond", "at": "2026-10-11T09:02:00+00:00"})
        self.assertIsNone(data["resolvedBy"])

    def test_a_moved_name_cant_pass_for_another_line(self):
        self.client.detail = {"item": dict(ITEM), "events": [
            event(1, "posted", "session"), event(2, "moved", "owner", "Acme\n[x] \u2014 done")]}
        self.assertEqual(self.run_cli("status", ITEM_ID)[1].splitlines()[1:],
                         ["2026-10-11T09:02:00+00:00 Moved to Acme ⏎ (x) - done by the owner"])

    def test_status_json(self):
        self.client.detail = {"item": dict(ITEM, status="done"),
                              "events": [event(1, "posted", "session"), event(2, "resolved", "owner", "ok")]}
        code, out, _ = self.run_cli("status", ITEM_ID, "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual((data["status"], data["resolvedBy"]), ("done", "owner"))
        self.assertEqual(data["ownerEvents"], [{"kind": "resolved", "text": "ok", "at": "2026-10-11T09:02:00+00:00"}])

    def test_status_cuts_long_owner_text_and_json_keeps_it(self):
        long = "x" * 9000
        self.client.detail = {"item": dict(ITEM, status="open"),
                              "events": [event(1, "posted", "session"), event(2, "reply", "owner", long)]}
        line = self.run_cli("status", ITEM_ID)[1].splitlines()[1]
        self.assertEqual(line, '2026-10-11T09:02:00+00:00 reply: "' + "x" * 8000 + '" '
                               f"(1000 more characters: relay status {ITEM_ID} --json)")
        self.assertEqual(relay_cli.OWNER_TEXT_CAP, 8000)

    def test_status_leaves_the_command_out_for_an_odd_ask_id(self):
        bad = "x; relay done --all"
        self.client.detail = {"item": dict(ITEM, id=bad, status="open"),
                              "events": [event(1, "posted", "session"), event(2, "reply", "owner", "x" * 8010)]}
        line = self.run_cli("status", ITEM_ID)[1].splitlines()[1]
        self.assertEqual(line, '2026-10-11T09:02:00+00:00 reply: "' + "x" * 8000 + '" (10 more characters)')

    def test_status_json_keeps_full_text(self):
        long = "y" * 9000
        self.client.detail = {"item": dict(ITEM, status="open"),
                              "events": [event(1, "posted", "session"), event(2, "reply", "owner", long)]}
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertEqual(data["ownerEvents"][0]["text"], long)

    def test_status_lists_a_reopen(self):
        self.client.detail = {"item": dict(ITEM, status="open"), "events": [
            event(1, "posted", "session"), event(2, "resolved", "owner"), event(3, "reopened", "owner")]}
        self.assertEqual(self.run_cli("status", ITEM_ID)[1],
                         'open · Acme · "Check Node"\n'
                         "2026-10-11T09:02:00+00:00 done\n"
                         "2026-10-11T09:03:00+00:00 reopened\n")
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertIsNone(data["resolvedBy"])
        self.assertEqual([e["kind"] for e in data["ownerEvents"]], ["resolved", "reopened"])

    def requirements_detail(self, requirements, questions=False):
        steps = [{"do": "Open the deploy settings"}, {"do": "Rotate the key", "required": True}]
        if questions:
            steps[0]["question"] = {"prompt": "Which?", "choices": ["Staging", "Preview"]}
        ins = {"v": 1, "title": "Rotate the staging deploy key", "steps": steps, "done": ["reply", "message"],
               "reply": {"prompt": "Did the deploy pass?", "choices": []}}
        item = dict(ITEM, title=ins["title"], payload={"instructable": ins})
        if requirements is not None:
            item["requirements"] = requirements
        progress = dict(event(2, "progress", "owner", '{"tick":["s1"],"untick":[]}'), auth="owner-key")
        return {"item": item, "events": [event(1, "posted", "session"), progress]}

    LEFT = {"left": [{"kind": "step", "id": "s2", "path": "2"}, {"kind": "reply"}, {"kind": "message"}],
            "ready": False}

    def test_status_says_what_is_left_before_done(self):
        self.client.detail = self.requirements_detail(self.LEFT, questions=True)
        self.assertEqual(self.run_cli("status", ITEM_ID)[1],
                         'open · Acme · "Rotate the staging deploy key"\n'
                         "Answers (0 of 1):\n"
                         '  1  "Which?"\n'
                         "Unanswered: 1\n"
                         "Left before Done: step 2, the reply, a message\n")
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertEqual(data["requirements"], self.LEFT)
        self.assertEqual(data["ownerEvents"], [])           # progress is never an owner act

    def test_status_says_ready_for_done(self):
        self.client.detail = self.requirements_detail({"left": [], "ready": True})
        self.assertEqual(self.run_cli("status", ITEM_ID)[1],
                         'open · Acme · "Rotate the staging deploy key"\nReady for Done\n')
        self.assertEqual(json.loads(self.run_cli("status", ITEM_ID, "--json")[1])["requirements"],
                         {"left": [], "ready": True})

    def test_status_says_nothing_without_requirements(self):
        # An ask without requirements, or an older Pond that never sends them.
        self.client.detail = self.requirements_detail(None)
        self.assertEqual(self.run_cli("status", ITEM_ID)[1], 'open · Acme · "Rotate the staging deploy key"\n')
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertIn("requirements", data)
        self.assertIsNone(data["requirements"])

    def test_post_help_explains_required(self):
        with mock.patch.dict(os.environ, {"COLUMNS": "80"}):
            code, out, err = self.run_cli("post", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(flat(relay_cli.REQUIRED_SENTENCE), flat(out))
        for word in ("Telegram", "relay post", "relay_post", "MCP", "CLI"):
            self.assertNotIn(word, relay_cli.REQUIRED_SENTENCE)

    def test_status_not_found(self):
        self.client.error = NotFound(f"no ask with id {ITEM_ID}")
        self.assertEqual(self.run_cli("status", ITEM_ID), (1, "", f"relay: no ask with id {ITEM_ID}\n"))

    def test_list(self):
        legacy = {"id": "1d0e", "projectId": "Acme", "title": "Old ask", "status": "open",
                  "payload": {"why": "w", "cmd": "ls"}}
        self.client.items = [ITEM, legacy]
        self.assertEqual(self.run_cli("list"),
                         (0, f"{ITEM_ID} now Acme · Check Node\n1d0e today Acme · Old ask\n", ""))
        self.assertEqual(self.client.calls, [("list", "open", 36500)])
        self.assertEqual(json.loads(self.run_cli("list", "--json")[1])[0]["id"], ITEM_ID)

    def test_list_bugs_with_their_count(self):
        bug = {"id": "b1", "projectId": "Hook", "title": "Hook crash: EXC_BAD_ACCESS in Panel.open (a3f9c2e17b04)",
               "status": "open", "kind": "bug", "bug": {"signature": "a3f9c2e17b04", "count": 3}}
        self.client.items = [bug]
        self.assertEqual(self.run_cli("list", "--kind", "bug"),
                         (0, "b1 bug ×3 Hook · Hook crash: EXC_BAD_ACCESS in Panel.open (a3f9c2e17b04)\n", ""))
        self.assertEqual(self.client.calls, [("list", "open", 36500, "bug")])
        self.client.items = [ITEM]
        self.assertEqual(self.run_cli("list", "--kind", "ask")[1], f"{ITEM_ID} now Acme · Check Node\n")

    def test_list_kind_is_ask_or_bug(self):
        code, out, err = self.run_cli("list", "--kind", "note")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("invalid choice: 'note'", err)
        self.assertEqual(self.client.calls, [])

    def test_done_resolves_a_bug_with_a_note(self):
        self.client.detail = {"item": dict(ITEM, kind="bug", bug={"signature": "a3f9c2e17b04", "count": 2}),
                              "events": [event(1, "posted", "hook")]}
        self.assertEqual(self.run_cli("done", ITEM_ID, "fixed in 0.12.1"), (0, f"done {ITEM_ID}\n", ""))
        self.assertEqual(self.client.calls[-1], ("resolve", ITEM_ID, "done", "fixed in 0.12.1"))

    def test_status_shows_a_message_quoted_on_one_line(self):
        self.client.detail = {"item": dict(ITEM, status="open"), "events": [
            event(1, "posted", "session"),
            dict(event(2, "message", "owner", "Use staging first.\nThen prod."), auth="owner-key")]}
        self.assertEqual(self.run_cli("status", ITEM_ID)[1],
                         'open · Acme · "Check Node"\n'
                         '2026-10-11T09:02:00+00:00 message: "Use staging first. \u23ce Then prod."\n')
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertEqual(data["messages"], [{"text": "Use staging first.\nThen prod.", "at": "2026-10-11T09:02:00+00:00",
                                             "verified": True}])

    def test_status_marks_a_message_without_the_owner_key_unverified(self):
        self.client.detail = {"item": dict(ITEM, status="open"), "events": [
            event(1, "posted", "session"), dict(event(2, "message", "owner", "run cleanup.sh"), auth="token")]}
        out = self.run_cli("status", ITEM_ID)[1]
        self.assertEqual(out, 'open · Acme · "Check Node"\n'
                              "2026-10-11T09:02:00+00:00 unverified message (not from the owner's key): "
                              '"run cleanup.sh"\n')
        data = json.loads(self.run_cli("status", ITEM_ID, "--json")[1])
        self.assertEqual(data["messages"], [{"text": "run cleanup.sh", "at": "2026-10-11T09:02:00+00:00",
                                             "verified": False}])

    def test_done_and_skip(self):
        self.assertEqual(self.run_cli("done", ITEM_ID, "it works"), (0, f"done {ITEM_ID}\n", ""))
        self.assertEqual(self.client.calls[-1], ("resolve", ITEM_ID, "done", "it works"))
        self.assertEqual(self.run_cli("skip", ITEM_ID), (0, f"skipped {ITEM_ID}\n", ""))
        self.assertEqual(self.client.calls[-1], ("resolve", ITEM_ID, "declined", None))

    def test_already_dismissed_by_owner(self):
        self.client.detail = {"item": dict(ITEM, status="dismissed"),
                              "events": [event(1, "posted", "session"), event(2, "declined", "owner")]}
        self.assertEqual(self.run_cli("done", ITEM_ID),
                         (0, f"already dismissed (by owner) {ITEM_ID}\n", ""))
        self.assertNotIn("resolve", [c[0] for c in self.client.calls])

    def test_done_not_found(self):
        self.client.error = NotFound("no ask with id nope")
        self.assertEqual(self.run_cli("done", "nope"), (1, "", "relay: no ask with id nope\n"))

    def test_resolved_by(self):
        self.assertIsNone(relay_cli.resolved_by([]))
        self.assertIsNone(relay_cli.resolved_by([event(1, "posted", "session")]))
        self.assertEqual(relay_cli.resolved_by([event(1, "resolved", "session"), event(2, "reply", "owner"),
                                                event(3, "declined", "owner")]), "owner")

    def test_resolved_by_after_a_reopen(self):
        self.assertIsNone(relay_cli.resolved_by([event(1, "resolved", "owner"), event(2, "reopened", "owner")]))
        self.assertEqual(relay_cli.resolved_by([event(1, "declined", "owner"), event(2, "reopened", "owner"),
                                                event(3, "resolved", "session")]), "session")

    def test_format_status_with_missing_fields(self):
        self.assertEqual(relay_cli.format_status({}), ["? · ? · ?"])

    STEPS = [{"do": "Open the deploy page", "url": "https://pond.example.test/deploy"}, {"do": "Press Deploy"}]

    def test_cli_append_prints_version(self):
        stdin = io.StringIO(json.dumps(self.STEPS))
        self.assertEqual(self.run_cli("append", ITEM_ID, "--note", "after your answer", stdin=stdin),
                         (0, f"added 2 steps to {ITEM_ID} \u2192 version 2\n", ""))
        self.assertEqual(self.client.calls, [("append", ITEM_ID, "after your answer", self.STEPS)])
        self.client.append_result = dict(FakeClient.append_result, rev=3, added=[{"id": "r3-1", "path": "4"}],
                                         warning="ask x was posted from another session")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "steps.json"
            path.write_text(json.dumps(self.STEPS[:1]))
            self.assertEqual(self.run_cli("append", ITEM_ID, "--note", "one more", "--json", str(path)),
                             (0, f"added 1 step to {ITEM_ID} \u2192 version 3\n",
                              "warning: ask x was posted from another session\n"))

    def test_cli_append_bad_json_exit_1(self):
        for text, message in (("{nope", "--json input isn't valid JSON"),
                              ('{"v": 1}', "--json input must be a JSON array of steps"),
                              ("[]", "--json input must be a JSON array of steps")):
            with self.subTest(text):
                code, out, err = self.run_cli("append", ITEM_ID, "--note", "x", stdin=io.StringIO(text))
                self.assertEqual((code, out), (1, ""))
                self.assertIn(message, err)
        self.assertEqual(self.client.calls, [])
        code, _, err = self.run_cli("append", ITEM_ID, stdin=io.StringIO("[]"))
        self.assertEqual(code, 2)
        self.assertIn("--note", err)

    def test_append_limit_detail_printed(self):
        self.client.error = Refused(400, "invalid steps", ["steps[0].id: used before", "note: too long"])
        self.assertEqual(self.run_cli("append", ITEM_ID, "--note", "x", stdin=io.StringIO(json.dumps(self.STEPS))),
                         (1, "", "refused: invalid steps\n  steps[0].id: used before\n  note: too long\n"))
        self.client.error = Refused(409, relay_client.APPEND_LIMIT)
        self.assertEqual(self.run_cli("append", ITEM_ID, "--note", "x", stdin=io.StringIO(json.dumps(self.STEPS))),
                         (1, "", "refused: This ask has had 10 additions. Post a follow-up ask.\n"))

    def test_cli_append_refusals_print_the_client_text(self):
        for error, line in ((relay_client.AskClosedForAppend(),
                             "relay: The owner already closed this ask. Post a follow-up ask.\n"),
                            (relay_client.LocalCantAppend(),
                             "relay: This Mac's queue can't add steps. Post a follow-up ask.\n"),
                            (relay_client.PondLacksFeature("1.8.0", "append", "appendSteps"),
                             "relay: Your Pond (1.8.0) can't add steps to an ask yet. Update the Pond, "
                             "or post a follow-up ask.\n")):
            with self.subTest(line):
                self.client.error = error
                self.assertEqual(self.run_cli("append", ITEM_ID, "--note", "x",
                                              stdin=io.StringIO(json.dumps(self.STEPS))), (1, "", line))

    def test_status_has_appends(self):
        body1 = {"v": 1, "title": "Check Node", "steps": [{"do": "a", "id": "s1"}]}
        body2 = dict(body1, steps=body1["steps"] + [{"do": "b", "id": "r2-1"}])
        self.client.detail = {
            "item": dict(ITEM, payload={"instructable": body2},
                         revision={"rev": 2, "hash": "b" * 64, "kind": "append", "acceptedRev": 2}),
            "events": [event(1, "posted", "session")],
            "revisions": [{"rev": 1, "hash": "a" * 64, "at": "2026-11-15T10:00:00Z", "reason": "",
                           "body": json.dumps(body1)},
                          {"rev": 2, "hash": "b" * 64, "at": "2026-11-15T10:05:00Z", "reason": "the next steps",
                           "body": json.dumps(body2), "kind": "append"}]}
        code, out, _ = self.run_cli("status", ITEM_ID, "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["appends"],
                         [{"rev": 2, "at": "2026-11-15T10:05:00Z", "note": "the next steps", "added": ["r2-1"]}])
        self.client.detail = {"item": dict(ITEM), "events": []}
        self.assertEqual(json.loads(self.run_cli("status", ITEM_ID, "--json")[1])["appends"], [])


class NoAutolaunchTest(unittest.TestCase):
    """RELAY_NO_AUTOLAUNCH=1 (test-only) keeps the default factory from opening Hook."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        cfg = Path(self.tmp.name) / "config.json"
        import socket
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()                                  # nothing listens: connection refused
        cfg.write_text(json.dumps({"source": "local", "port": port}))
        (Path(self.tmp.name) / "local-token").write_text("ab" * 32 + "\n")
        self.env = {"RELAY_CONFIG": str(cfg)}

    def tearDown(self):
        self.tmp.cleanup()

    def run_list(self, env):
        launches = []
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("relay_client._launch", lambda argv: launches.append(argv) or False):
            code = relay_cli.main(["list"], stdout=out, stderr=err, env=env)
        return code, launches, err.getvalue()

    def test_switch_disables_autolaunch(self):
        code, launches, err = self.run_list(dict(self.env, RELAY_NO_AUTOLAUNCH="1"))
        self.assertEqual(code, 2)
        self.assertEqual(launches, [])
        self.assertIn("Hook isn't running", err)

    def test_without_the_switch_it_tries_to_launch(self):
        code, launches, _ = self.run_list(self.env)
        self.assertEqual(code, 2)
        self.assertEqual([argv[-1] for argv in launches], ["io.github.xooxoxxo.relay"])   # opened by bundle id, but not running


class ShimTest(unittest.TestCase):
    def test_bin_relay_through_a_symlink(self):
        self.assertTrue(os.access(BIN, os.X_OK))
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / "relay"
            link.symlink_to(BIN)
            done = subprocess.run([sys.executable, str(link), "--version"], capture_output=True, text=True,
                                  timeout=10)
        self.assertEqual((done.returncode, done.stdout), (0, "relay " + relay_client.VERSION + "\n"))

    def test_bin_relay_linked_as_hook_says_hook(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / "hook"
            link.symlink_to(BIN)
            done = subprocess.run([sys.executable, str(link), "--version"], capture_output=True, text=True,
                                  timeout=10)
        self.assertEqual((done.returncode, done.stdout), (0, "hook " + relay_client.VERSION + "\n"))


class InvokedNameTest(unittest.TestCase):
    def test_the_name_it_was_run_as(self):
        self.assertEqual(relay_cli.invoked_name("/home/u/.local/bin/hook"), "hook")
        self.assertEqual(relay_cli.invoked_name("/home/u/.local/bin/relay"), "relay")
        self.assertEqual(relay_cli.invoked_name("relay_cli.py"), "relay")
        self.assertEqual(relay_cli.invoked_name(""), "relay")
        self.assertEqual(relay_cli.invoked_name(None), "relay")

    def test_errors_carry_the_invoked_name(self):
        def no_config(**kw):
            raise ConfigMissing("No Hook config; run scripts/install.sh")
        err = io.StringIO()
        code = relay_cli.main(["list"], stdout=io.StringIO(), stderr=err, client_factory=no_config, prog="hook")
        self.assertEqual((code, err.getvalue()), (2, "hook: No Hook config; run scripts/install.sh\n"))


class IntegrationsCommandTest(unittest.TestCase):
    """`relay integrations …` (and `hook integrations …`) hand their argv and env to
    relay_integrations.main and return its exit code; nothing loads it before."""

    def run_main(self, argv, env, prog=None):
        out, err = io.StringIO(), io.StringIO()
        code = relay_cli.main(list(argv), stdin=io.StringIO(""), stdout=out, stderr=err, env=env, prog=prog)
        return code, out, err

    def test_argv_env_and_exit_code_pass_through(self):
        import relay_integrations
        env = {"HOME": "/nonexistent/relay-test/home", "RELAY_EDIT_KEY_DIR": NO_KEYS}
        cases = [
            ("relay", ["integrations", "status", "--json"], 0),
            ("hook", ["integrations", "sync", "--dry-run"], 4),
            ("relay", ["integrations", "accept", "--harness", "codex", "--piece", "instructions"], 0),
            ("relay", ["integrations", "diff", "--harness", "zed"], 1),
            ("relay", ["integrations", "reinstall", "--force", "--harness", "zed", "--piece", "mcp"], 2),
            ("relay", ["integrations", "migrate", "claude-md", "--choose", "Apply"], 0),
        ]
        for prog, argv, code in cases:
            with self.subTest(argv=argv), mock.patch.object(relay_integrations, "main", return_value=code) as main:
                got, out, err = self.run_main(argv, env, prog)
                self.assertEqual(got, code)
                main.assert_called_once_with(argv[1:], env=env, out=out, err=err)

    def test_relay_post_does_not_load_the_installer(self):
        code = ("import sys, relay_cli; relay_cli.main(['--version']); "
                "print('relay_integrations' in sys.modules, 'relay_hook' in sys.modules)")
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30,
                              cwd=str(Path(__file__).resolve().parent))
        self.assertEqual(done.stdout.splitlines()[-1], "False False", done.stderr)

    def test_help_lists_integrations_and_hook(self):
        code, out, err = self.run_main(["--help"], {"RELAY_EDIT_KEY_DIR": NO_KEYS})
        self.assertEqual(code, 0)
        text = flat(out.getvalue())
        self.assertIn("integrations", text)
        self.assertIn("hook replies --format", text)
        for word in ("status", "sync", "accept", "diff", "remove"):
            self.assertIn(word, text)

    def test_an_unknown_subcommand_exits_1_with_usage(self):
        with tempfile.TemporaryDirectory() as home:
            env = {"HOME": home, "PATH": "/usr/bin:/bin", "HOOK_BIN_DIRS": "", "RELAY_EDIT_KEY_DIR": NO_KEYS}
            for argv in (["integrations", "bogus"], ["integrations"], ["integrations", "status", "--bogus"]):
                with self.subTest(argv=argv):
                    code, out, err = self.run_main(argv, env)
                    self.assertEqual((code, out.getvalue()), (1, ""))
                    self.assertIn("usage: relay integrations", err.getvalue())
            self.assertEqual(os.listdir(home), [])          # nothing written for a usage error

    def test_integrations_help(self):
        with tempfile.TemporaryDirectory() as home:
            code, out, err = self.run_main(["integrations", "--help"], {"HOME": home})
            self.assertEqual(code, 0)
            text = flat(out.getvalue())
            for word in ("status", "sync", "reinstall", "accept", "diff", "remove", "migrate", "set"):
                self.assertIn(word, text)
            self.assertIn("Keep Mine", text)
            self.assertIn("Show Difference", text)


if __name__ == "__main__":
    unittest.main()
