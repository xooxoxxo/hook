import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pond_host
import pond_install
import pond_ssh
import relay_cli


class Inputs(unittest.TestCase):
    def test_ssh_accepts_alias_or_user_at_host_and_rejects_option_and_shell_inputs(self):
        for host in ("pond-test", "operator@pond.example", "alice@192.0.2.12"):
            self.assertEqual(pond_ssh.host_name(host), host)
        for host in ("-oForwardAgent=yes", "alice@-p22", "a;id", "a b", "a\nb", ""):
            with self.subTest(host=host), self.assertRaises(ValueError):
                pond_ssh.host_name(host)

    def test_folder_stays_below_remote_home_and_never_follows_symlinks(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            (home / "linked").symlink_to(Path("/tmp"), target_is_directory=True)
            self.assertEqual(pond_host.folder_path("~/pond", home), home / "pond")
            for raw in ("~/../escape", "/", str(home), "~/linked/pond", "~other/pond", "~/two words"):
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    pond_host.folder_path(raw, home)

    def test_requires_an_https_origin(self):
        self.assertEqual(pond_install.origin("https://pond.example:8443/"), "https://pond.example:8443")
        for url in ("http://pond.example", "https://user@pond.example", "https://pond.example/?x=1",
                    "https://pond.example/#secret", "https://pond.example/path", "https://pond.example\\@bad",
                    "https://pond.example:invalid"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                pond_install.origin(url)

    def test_status_from_packaged_entry_point_with_empty_config(self):
        with TemporaryDirectory() as tmp:
            out, err = io.StringIO(), io.StringIO()
            code = relay_cli.main(["pond","status"], stdout=out, stderr=err,
                                  env={"RELAY_CONFIG": str(Path(tmp) / "config.json")})
            self.assertEqual(code, 2)
            self.assertIn("managed Pond", err.getvalue())


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "config.json"
        self.path.write_text('{"source":"local","unrelated":7}')
        self.env = {"RELAY_CONFIG": str(self.path)}
        self.status = {"installation": "a" * 32, "version": {"service":"pond", "version":"1.16.0",
                       "features":["longAnswers","admission","managedInstall"]}, "admission":"native", "claimed": False,
                       "health":{"ok":True}, "telegram":False}
        self.operations = []
        self.failure = None
        self.descriptor = {"version":"1.16.0", "digest":"sha256:" + "a"*64, "features":["longAnswers","admission","managedInstall"],
                           "platform":"linux/arm64"}
        self.tty = io.StringIO()
        self.tty.isatty = lambda: True

    def ssh(self, host, request):
        op = request["action"]
        self.operations.append(op)
        if op == self.failure:
            raise ValueError("host operation refused")
        if op == "preflight":
            return {"platform":"linux/arm64","installed": False}
        if op == "install":
            return {"installation": "a"*32}
        if op == "status":
            return {"report":self.status, "current":self.descriptor, "operation":None, "backup":None}
        if op == "invite":
            return {"link":"hook://join?v=2&pond=https%3A%2F%2Fpond.example#synthetic"}

    def run_cli(self, *args, route_error=None):
        err = io.StringIO()
        with patch.object(pond_ssh, "request", self.ssh), patch.object(pond_install, "candidate", return_value=self.descriptor), \
             patch.object(pond_host, "routed_health", side_effect=route_error):
            code = relay_cli.main(["pond",*args], env=self.env, stdout=self.tty, stderr=err)
        return code, err.getvalue()

    def test_install_verifies_both_routes_before_handoff_and_config_commit(self):
        code, err = self.run_cli("install", "operator@pond.example", "--url", "https://pond.example")
        self.assertEqual((code,err),(0,""))
        self.assertEqual(self.operations, ["preflight","install","status","invite"])
        config=json.loads(self.path.read_text())
        self.assertEqual((config["pondSSHHost"],config["pondFolder"],config["unrelated"]),
                         ("operator@pond.example","~/pond",7))
        self.assertIn("#synthetic", self.tty.getvalue())
        self.assertNotIn("#synthetic", self.path.read_text())

    def test_failed_ssh_preflight_disk_start_tls_and_identity_preserve_previous_queue(self):
        for fault in ("preflight", "install", "status", "route", "identity"):
            self.failure = fault
            self.operations.clear()
            self.status["installation"] = "b"*32 if fault == "identity" else "a"*32
            code, _ = self.run_cli("install", "operator@pond.example", "--url", "https://pond.example",
                                   route_error=ValueError("TLS") if fault == "route" else None)
            self.assertNotEqual(code,0)
            self.assertNotIn("invite", self.operations)
            self.assertEqual(json.loads(self.path.read_text()), {"source":"local","unrelated":7})

    def test_claimed_pond_rerun_does_not_mint_first_invite(self):
        self.status["claimed"] = True
        code, err = self.run_cli("install", "operator@pond.example", "--url", "https://pond.example")
        self.assertEqual((code,err),(0,""))
        self.assertNotIn("invite", self.operations)

class ManagementSafetyTests(unittest.TestCase):
    def test_switching_origins_never_reuses_a_previous_principal_or_bearer(self):
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            config.write_text(json.dumps({"mailboxURL":"https://old.example", "tokenFile":"/old",
                                          "credentialRef":"old-device", "enrolledAgent":"Previous",
                                          "context":"work"}))
            pond_install.bind_config(config, "host", "~/pond", "https://new.example", "b"*32)
            new = json.loads(config.read_text())
            for key in ("tokenFile","credentialRef","enrolledAgent"):
                self.assertNotIn(key, new)
            self.assertEqual(new["context"], "work")

    def test_keychain_access_failure_and_incomplete_config_fail_before_ssh_install(self):
        import subprocess
        for owner, reply in (("1","missing"), ("abc",""), ("1","invalid")):
            with self.subTest(owner=owner, reply=reply), patch("pond_install.subprocess.run") as run:
                if reply == "missing":
                    run.side_effect = subprocess.CalledProcessError(44, ["security"])
                else:
                    run.return_value.stdout = reply
                with self.assertRaises(ValueError):
                    pond_install.telegram_config(owner, "https://pond.example")
        with patch("pond_install.subprocess.run") as run:
            run.return_value.stdout = "123:" + "s"*25
            result = pond_install.telegram_config("1", "https://pond.example")
            self.assertNotIn(result["token"], run.call_args.args[0])

    def test_noninteractive_handoff_requires_a_terminal(self):
        with patch("builtins.open", side_effect=OSError("no tty")), self.assertRaises(ValueError):
            pond_install.terminal_for(io.StringIO())

    def test_real_ssh_command_uses_stdin_and_checks_known_host(self):
        with patch("pond_ssh.subprocess.run") as run:
            run.return_value.returncode = 255
            with self.assertRaisesRegex(ValueError, "host key"):
                pond_ssh.request("operator@pond.example", {"secret":"synthetic-only-test-value"})
            command = run.call_args.args[0]
            self.assertIn("StrictHostKeyChecking=yes", command)
            self.assertNotIn("synthetic-only-test-value", " ".join(command))
            self.assertIn("synthetic-only-test-value", run.call_args.kwargs["input"])
class ReviewRegressions(unittest.TestCase):
    def test_host_origin_canonicalization_matches_invite_issuer(self):
        self.assertEqual(pond_install.origin("https://POND.EXAMPLE:443/"), "https://pond.example")

    def test_admission_only_release_is_ineligible_for_management(self):
        import pond_release
        old = pond_release.Release("1.16.0", "sha256:" + "a"*64, pond_release.IMAGE,
                                   ("admission","longAnswers"), ("linux/arm64",))
        with self.assertRaises(ValueError):
            pond_release.select_release("^1.1.0", [old], "linux/arm64", pond_release.REQUIRED_FEATURES)

    def test_unfinished_update_recovers_without_registry_or_disk_preflight(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            pond_install.bind_config(path,"host","~/pond","https://pond.example","b"*32)
            steps = []
            def remote(host, req):
                steps.append(req["action"])
                return {"resume":True} if req["action"]=="pending" else {"id":"job","state":"completed"}
            from argparse import Namespace
            with patch.object(pond_ssh,"request",remote), patch.object(pond_install,"candidate",side_effect=AssertionError):
                self.assertEqual(pond_install.management(Namespace(action="update"),path,io.StringIO()),0)
            self.assertEqual(steps,["pending","resume","worker"])

    def follow(self, polls, clock=None):
        """`hook pond update` with a worker already running; each poll answers or raises the next of `polls`."""
        from argparse import Namespace
        with TemporaryDirectory() as tmp:
            path, out = Path(tmp) / "config.json", io.StringIO()
            pond_install.bind_config(path, "host", "~/pond", "https://pond.example", "b"*32)
            steps, replies = [], iter(polls)
            def remote(host, req):
                steps.append(req["action"])
                if req["action"] == "pending":
                    return {"resume": True, "worker": {"id": "job", "state": "running"}}
                reply = next(replies)
                if isinstance(reply, Exception):
                    raise reply
                return dict({"id": "job"}, **reply)
            now = clock or [0]
            def sleep(seconds):
                now[0] += seconds
            with patch.object(pond_ssh, "request", remote), patch.object(pond_install.time, "sleep", sleep), \
                    patch.object(pond_install.time, "monotonic", lambda: now[0]):
                try:
                    code = pond_install.management(Namespace(action="update"), path, out)
                except ValueError as exc:
                    code = exc
            return code, out.getvalue(), steps

    def test_a_dropped_poll_is_asked_again(self):
        dropped = pond_ssh.DroppedConnection("SSH failed")
        code, out, steps = self.follow([{"state": "running"}, dropped, dropped, {"state": "running"}, dropped,
                                        {"state": "completed"}])
        self.assertEqual(code, 0)
        self.assertEqual(steps, ["pending"] + ["worker"] * 6)
        self.assertEqual(out.count("Lost the connection"), 2, out)
        self.assertIn("Pond operation: completed", out)

    def test_dropped_polls_end_after_their_time(self):
        clock, dropped = [0], pond_ssh.DroppedConnection("SSH failed")
        code, _, steps = self.follow(iter(lambda: dropped, None), clock)
        self.assertIsInstance(code, ValueError)
        self.assertIn("continues on the host", str(code))
        self.assertIn("hook pond status", str(code))
        self.assertGreaterEqual(clock[0], pond_install.POLL_PATIENCE)
        self.assertLess(clock[0], pond_install.POLL_PATIENCE + 10)
        self.assertGreater(steps.count("worker"), 10)

    def test_the_time_starts_again_after_an_answer(self):
        clock, dropped = [0], pond_ssh.DroppedConnection("SSH failed")
        nearly = [dropped] * (pond_install.POLL_PATIENCE // 2 - 1)
        code, _, _ = self.follow(nearly + [{"state": "running"}] + nearly + [{"state": "completed"}], clock)
        self.assertEqual(code, 0)
        self.assertGreater(clock[0], pond_install.POLL_PATIENCE)

    def test_a_real_failure_ends_the_poll_at_once(self):
        for reply, words in (({"state": "failed", "error": "Not enough disk space"}, "Not enough disk space"),
                             ({"state": "interrupted"}, "interrupted"),
                             ({"id": "other", "state": "running"}, "replaced"),
                             (ValueError("No managed Pond"), "No managed Pond"),
                             (pond_ssh.TransportError("The SSH host returned an unreadable reply"), "unreadable")):
            with self.subTest(words=words):
                code, out, steps = self.follow([reply])
                self.assertIsInstance(code, ValueError)
                self.assertIn(words, str(code))
                self.assertEqual(steps, ["pending", "worker"])
                self.assertNotIn("Lost the connection", out)

    def test_only_ssh_itself_counts_as_a_dropped_connection(self):
        import subprocess
        def ask(action="worker", **result):
            with patch("pond_ssh.subprocess.run") as run:
                run.return_value.returncode = result.get("code", 0)
                run.return_value.stdout = result.get("stdout", '{"result": {}}')
                run.side_effect = result.get("error")
                try:
                    pond_ssh.request("operator@pond.example", {"action": action})
                except pond_ssh.TransportError as exc:
                    return isinstance(exc, pond_ssh.DroppedConnection), run.call_args.kwargs["timeout"]
        self.assertEqual(ask(code=255)[0], True)
        self.assertEqual(ask(error=subprocess.TimeoutExpired("ssh", 1))[0], True)
        self.assertEqual(ask(code=1)[0], False)
        self.assertEqual(ask(stdout="not json")[0], False)
        self.assertEqual(ask(error=OSError("no ssh"))[0], False)
        # A poll that hangs on a dead connection is given up long before a request that works.
        self.assertLess(ask(code=255)[1], pond_install.POLL_PATIENCE)
        self.assertEqual(ask("update", code=255)[1], 1100)

    def test_claimed_status_requires_version_from_admitted_client(self):
        from unittest.mock import Mock
        descriptor={"version":"1.16.0", "features":["admission"]}
        client=Mock()
        client.pond_info.return_value=None
        with patch.object(pond_install.relay_client,"Client",return_value=client), self.assertRaises(ValueError):
            pond_install.verify_principal({"credentialRef":"reference"},descriptor)
