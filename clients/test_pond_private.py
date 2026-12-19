import json
import unittest

from pond_private import (
    TAILSCALE_IMAGE,
    Step,
    forbidden_labels,
    progress_line,
    result_line,
    steps,
    summarize,
    validate_name,
)

DOMAIN = "pond.tailnet-name.ts.net"
LOGIN = "https://login.tailscale.com/a/x"


def status(backend="Running", auth_url="", online=True, tags=None, cert_domains=None,
           host="pond", health=None):
    return {
        "BackendState": backend,
        "AuthURL": auth_url,
        "Self": {"Online": online, "Tags": list(tags or []), "HostName": host},
        "CertDomains": list(cert_domains or []),
        "Health": list(health or []),
    }


def serve_ok():
    return {"TCP": {"443": {"HTTPS": True}}}


def running(domains=(DOMAIN,), serve=None, **kw):
    return summarize(status(backend="Running", cert_domains=list(domains), **kw), serve or serve_ok())


class Helpers(unittest.TestCase):
    def test_pinned_image(self):
        self.assertEqual(
            TAILSCALE_IMAGE,
            "tailscale/tailscale:v1.106.5@sha256:9119cc18a8d35d208f30dab95072c4311516c05f2419bc58b6f380008d10b387",
        )

    def test_name_rules(self):
        self.assertEqual(validate_name("pond", []), "pond")
        for bad in ("Pond", "p", "1pond", "pond_", "a" * 32):
            with self.assertRaises(ValueError):
                validate_name(bad, [])
        with self.assertRaisesRegex(ValueError, "neutral"):
            validate_name("studio-pond", ["studio"])

    def test_name_rejects_trailing_newline(self):
        for bad in ("pond\n", "pond\r"):
            with self.assertRaisesRegex(ValueError, "lowercase letters"):
                validate_name(bad, [])

    def test_summary_repr_hides_login_url(self):
        s = summarize(status(backend="NeedsLogin", auth_url=LOGIN), serve_ok())
        self.assertNotIn(LOGIN, repr(s))
        self.assertEqual(s.login_url, LOGIN)

    def test_tag_word_must_be_a_word(self):
        s = summarize(status(backend="NeedsLogin", health=["stage invalid", "tagline not permitted"]), serve_ok())
        self.assertIsNone(s.auth_error)

    def test_forbidden_labels(self):
        self.assertEqual(
            sorted(forbidden_labels("ada@box.home.example", "Adas-MacBook-Pro")),
            sorted(["ada", "box", "home", "example", "adas", "macbook", "pro"]),
        )

    def test_summary_uses_cert_domain_not_requested_name(self):
        s = summarize(status(backend="Running", cert_domains=["pond-1.tailnet-name.ts.net"], tags=["tag:pond"]), serve_ok())
        self.assertEqual(s.cert_domain, "pond-1.tailnet-name.ts.net")
        self.assertEqual(s.name, "pond-1")
        self.assertTrue(s.tagged)
        self.assertTrue(s.online)

    def test_summary_fields(self):
        s = summarize(status(backend="NeedsLogin", auth_url=LOGIN, host="pond-2"), serve_ok())
        self.assertEqual((s.backend, s.login_url, s.cert_domain, s.name, s.tagged), ("NeedsLogin", LOGIN, None, "pond-2", False))
        self.assertIsNone(summarize(status(auth_url=""), serve_ok()).login_url)

    def test_funnel_detection(self):
        self.assertTrue(summarize(status(), {}).funnel_off)
        self.assertTrue(summarize(status(), {"AllowFunnel": {DOMAIN + ":443": False}}).funnel_off)
        self.assertFalse(summarize(status(), {"AllowFunnel": {DOMAIN + ":443": True}}).funnel_off)

    def test_needs_login_step(self):
        st = steps(summarize(status(backend="NeedsLogin", auth_url=LOGIN), serve_ok()), "unchecked")
        self.assertEqual(
            [(x.step, x.state, x.problem) for x in st],
            [("sign-in", "current", "login"), ("approve", "waiting", None), ("https", "waiting", None)],
        )
        self.assertEqual(st[0].message, "Finish signing in in your browser. Hook waits here.")

    def test_machine_auth_step(self):
        st = steps(summarize(status(backend="NeedsMachineAuth", host="pond"), serve_ok()), "unchecked")
        self.assertEqual((st[0].state, st[1].state, st[1].problem), ("done", "current", "approval"))
        self.assertEqual(st[0].message, "The Pond is in your tailnet as “pond”.")
        self.assertEqual(st[1].message, "Approve “pond” in the Tailscale admin console.")
        self.assertEqual(st[2].state, "waiting")

    def test_https_off_when_no_cert_domains(self):
        st = steps(summarize(status(backend="Running", cert_domains=[]), serve_ok()), "unchecked")
        self.assertEqual((st[2].state, st[2].problem), ("problem", "https-off"))
        self.assertEqual(st[2].message, "Turn on HTTPS Certificates in the admin console’s DNS page.")

    def test_funnel_on_is_a_problem(self):
        st = steps(summarize(status(backend="Running", cert_domains=[DOMAIN]),
                             {"AllowFunnel": {DOMAIN + ":443": True}}), "ok")
        self.assertEqual(st[2].problem, "funnel-on")
        self.assertEqual(st[2].state, "problem")
        self.assertEqual(st[2].message, "Funnel is on for the Pond. Turn it off in the admin console.")

    def test_ready(self):
        st = steps(running(), "ok")
        self.assertTrue(all(x.state == "done" for x in st))
        self.assertEqual(st[1].message, "Your tailnet admitted the Pond.")
        self.assertEqual(st[2].message, "The certificate checks out and the Pond answers.")

    def test_https_argument_mapping(self):
        cases = {
            "unchecked": ("current", None, "Waiting for Tailscale to issue the certificate."),
            "pending": ("current", "cert-pending", "Waiting for Tailscale to issue the certificate."),
            "no-route": ("current", "no-route", "Set up, not yet checked from this Mac."),
            "failed": ("problem", "timeout", "Hook stopped waiting. Check Again when the step above is done."),
        }
        for https, (state, problem, message) in cases.items():
            with self.subTest(https=https):
                x = steps(running(), https)[2]
                self.assertEqual((x.state, x.problem, x.message), (state, problem, message))

    def test_unknown_https_value_is_refused(self):
        with self.assertRaises(ValueError):
            steps(running(), "bogus")

    def test_name_before_cert_domain_is_host_name(self):
        st = steps(summarize(status(backend="NeedsMachineAuth", host="pond-9"), serve_ok()), "unchecked")
        self.assertIn("“pond-9”", st[1].message)

    def test_tag_refused(self):
        s = summarize(status(backend="NeedsLogin", health=["Tags tag:pond are not permitted for this node"]), serve_ok())
        self.assertEqual(s.auth_error, "tag-refused")
        x = steps(s, "unchecked")[0]
        self.assertEqual((x.step, x.state, x.problem), ("sign-in", "problem", "tag-refused"))
        self.assertEqual(x.message, "Your tailnet refused tag:pond. Add it in Access controls, or continue without the tag.")

    def test_key_rejected(self):
        s = summarize(status(backend="NeedsLogin", health=["The auth key is invalid or expired"]), serve_ok())
        self.assertEqual(s.auth_error, "key-rejected")
        x = steps(s, "unchecked")[0]
        self.assertEqual((x.state, x.problem), ("problem", "key-rejected"))
        self.assertEqual(x.message, "Tailscale rejected the auth key. Make a new one-use key and store it again.")

    def test_unrelated_health_message_is_ignored(self):
        s = summarize(status(backend="NeedsLogin", auth_url=LOGIN, health=["Tailscale can't reach the log server"]), serve_ok())
        self.assertIsNone(s.auth_error)
        self.assertEqual(steps(s, "unchecked")[0].problem, "login")

    def test_summary_never_holds_health_text(self):
        s = summarize(status(health=["tag:pond host-secret-name is not permitted"]), serve_ok())
        self.assertNotIn("host-secret-name", repr(s))

    def test_progress_line_never_carries_url_unless_login(self):
        line = json.loads(progress_line(Step("approve", "current", "approval", "…"), login_url=LOGIN))
        self.assertNotIn("loginURL", line)

    def test_progress_line_login_and_address(self):
        login = json.loads(progress_line(Step("sign-in", "current", "login", "m"), login_url=LOGIN))
        self.assertEqual(login, {"v": 1, "step": "sign-in", "state": "current", "problem": "login", "message": "m", "loginURL": LOGIN})
        self.assertNotIn("loginURL", json.loads(progress_line(Step("sign-in", "current", "login", "m"))))
        done = Step("https", "done", None, "m")
        self.assertEqual(json.loads(progress_line(done, address="https://" + DOMAIN))["address"], "https://" + DOMAIN)
        self.assertNotIn("address", json.loads(progress_line(Step("https", "current", "no-route", "m"), address="https://x")))

    def test_progress_line_is_compact_ordered_and_readable(self):
        line = progress_line(Step("approve", "current", "approval", "Approve “pond” now."))
        self.assertNotIn("\n", line)
        self.assertTrue(line.startswith('{"v": 1, "step": "approve", "state": "current", "problem": "approval", "message": "Approve “pond”'))

    def test_progress_line_rejects_unknown_values(self):
        for bad in (Step("nope", "current", None, "m"), Step("https", "nope", None, "m"), Step("https", "problem", "nope", "m")):
            with self.assertRaises(ValueError):
                progress_line(bad)

    def test_result_line(self):
        self.assertEqual(
            json.loads(result_line("ready", "ok", "https://" + DOMAIN)),
            {"v": 1, "result": "ready", "message": "ok", "address": "https://" + DOMAIN},
        )
        self.assertNotIn("address", json.loads(result_line("waiting", "w")))
        with self.assertRaises(ValueError):
            result_line("done", "x")



# ---- Remote actions on the Pond host (fake Docker: argv is recorded, nothing runs) ----

import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pond_host
import pond_ssh

IDENTITY = "d" * 32
OLD_URL = "https://pond.example"
ORIGIN = "https://" + DOMAIN
FAKE_KEY = "test-key-not-real"
CURRENT = {"version": "1.16.0", "digest": "sha256:" + "1" * 64, "volume": "pond-" + IDENTITY,
           "imageID": "old-image", "features": ["admission"], "platform": "linux/arm64"}
NEW = dict(CURRENT, version="1.16.1", digest="sha256:" + "2" * 64, volume="pond-" + IDENTITY + "-op",
           imageID="new-image")
HERE = Path(pond_host.__file__).parent


def peer_status():
    return {
        "BackendState": "Running", "AuthURL": "",
        "Self": {"Online": True, "Tags": ["tag:pond"], "HostName": "pond",
                 "TailscaleIPs": ["100.64.0.9"], "DNSName": DOMAIN + "."},
        "CertDomains": [DOMAIN], "Health": [],
        "Peer": {"nodekey:abc": {"HostName": "peer-laptop", "DNSName": "peer-laptop.tailnet-name.ts.net.",
                                 "TailscaleIPs": ["100.64.0.10"], "Online": True}},
        "User": {"1": {"LoginName": "someone@example.invalid"}},
    }


class RemoteActions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.folder = self.home / "pond"
        self.folder.mkdir(mode=0o700)
        self.state = {"installation": IDENTITY, "url": OLD_URL, "current": CURRENT}
        self.write_state(self.state)
        self.calls = []
        self.running = {"mailbox": "a" * 12}
        self.volumes = set()
        self.status_json = json.dumps(peer_status())
        self.verified = []
        for patcher in (patch.dict(os.environ, {"HOME": str(self.home)}),
                        patch.object(pond_host.Docker, "docker", lambda d, *a, **k: self.fake_docker(d, *a, **k)),
                        patch.object(pond_host.Docker, "verify", lambda d, *a, **k: self.fake_verify(d, *a, **k))):
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_state(self, state):
        pond_host.save(self.folder / "state.json", state)
        pond_host.save(self.folder / "compose.yaml", pond_host.compose(state, state["current"], False))

    def fake_verify(self, docker_self, state, descriptor, fenced):
        self.verified.append((state.get("url"), state.get("inviteOrigin"), fenced))
        return {}

    def fake_docker(self, docker_self, *args, **kw):
        self.calls.append(args)
        tail = args[5:] if args[:1] == ("compose",) else args
        if tail[:1] == ("up",):
            for service in tail[5:]:
                self.running.setdefault(service, "b" * 12)
                if service == "tailscale":
                    self.volumes.add("tailscale-" + IDENTITY)
            return ""
        if tail[:2] == ("ps", "-q"):
            return self.running.get(tail[2], "")
        if tail[:1] in (("rm",), ("stop",)):
            self.running.pop(tail[-1], None)
            return ""
        if tail[:3] == ("exec", "-T", "tailscale"):
            if "tailscale" not in self.running:
                raise ValueError("Docker compose failed (exit 1)")
            return "{}" if "serve" in tail else self.status_json
        if tail[:2] == ("volume", "ls"):
            wanted = ""
            for item in tail:
                if item.startswith("name=^"):
                    wanted = item[len("name=^"):-1]
            return wanted if wanted in self.volumes else ""
        if tail[:2] == ("volume", "rm"):
            self.volumes.discard(tail[2])
            return ""
        return ""

    def act(self, action, **extra):
        state = self.saved()
        request = dict({"action": action, "folder": "~/pond", "url": state["url"],
                        "installation": IDENTITY}, **extra)
        return pond_host.dispatch(request)

    def enable(self, **extra):
        return self.act("private-enable", **dict({"name": "pond", "extra_args": "--advertise-tags=tag:pond"}, **extra))

    def saved(self):
        return json.loads((self.folder / "state.json").read_text())

    def spec(self):
        return json.loads((self.folder / "compose.yaml").read_text())

    def identify_compose_check(self):
        state = self.saved()
        docker = pond_host.Docker(self.folder, state)
        with patch.object(pond_host.Docker, "check_volume_users"), patch.object(pond_host.Docker, "inspect"):
            docker.identify(state)

    def compose_calls(self, verb):
        return [c[5:] for c in self.calls if c[:1] == ("compose",) and c[5] == verb]

    # Brief Step 1

    def test_enable_writes_fragment(self):
        before = self.spec()["services"]["mailbox"]
        self.assertEqual(self.enable(), {"enabled": True})
        spec = self.spec()
        self.assertEqual(spec["services"]["mailbox"], before)
        service = spec["services"]["tailscale"]
        self.assertEqual(service["image"], TAILSCALE_IMAGE)
        env = service["environment"]
        self.assertEqual(env["TS_HOSTNAME"], "pond")
        self.assertEqual(env["TS_EXTRA_ARGS"], "--advertise-tags=tag:pond")
        self.assertEqual(env["TS_USERSPACE"], "true")
        self.assertNotIn("TS_AUTHKEY", env)
        self.assertEqual(spec["volumes"]["tailscale"], {"name": "tailscale-" + IDENTITY})
        self.assertNotIn("network_mode", service)
        serve = self.folder / "tailscale" / "serve.json"
        self.assertEqual(serve.read_bytes(), (HERE / "pond-serve-private.json").read_bytes())
        self.assertEqual(stat.S_IMODE(serve.stat().st_mode), 0o644)
        self.assertEqual(self.compose_calls("up"), [("up", "-d", "--no-build", "--pull", "never", "tailscale")])
        self.assertIn(("pull", TAILSCALE_IMAGE), self.calls)
        self.assertEqual(self.saved()["private"]["name"], "pond")

    def test_placeholders_fill_values_and_keep_keys(self):
        self.enable()
        service = self.spec()["services"]["tailscale"]
        self.assertEqual(set(service["environment"]), {"TS_USERSPACE", "TS_AUTH_ONCE", "TS_STATE_DIR",
                                                       "TS_SERVE_CONFIG", "TS_HOSTNAME", "TS_EXTRA_ARGS"})
        text = (self.folder / "compose.yaml").read_text()
        for placeholder in ('"NAME"', '"EXTRA_ARGS"', "TAILSCALE_IMAGE", "-INSTALLATION"):
            self.assertNotIn(placeholder, text)
        self.assertEqual(service["volumes"], ["tailscale:/var/lib/tailscale", "./tailscale:/config:ro"])

    def test_enable_is_idempotent(self):
        self.enable()
        first_calls, first_spec = list(self.calls), (self.folder / "compose.yaml").read_bytes()
        self.calls.clear()
        self.enable()
        self.assertEqual((self.folder / "compose.yaml").read_bytes(), first_spec)
        self.assertEqual(self.calls, first_calls)
        self.assertEqual(sorted(self.running), ["mailbox", "tailscale"])
        self.assertEqual(self.volumes, {"tailscale-" + IDENTITY})
        self.assertEqual(list(self.spec()["volumes"]), ["data", "tailscale"])
        for call in first_calls:
            self.assertNotIn("create", call)
            self.assertNotIn("rm", call)
        self.identify_compose_check()

    def test_enable_refuses_a_rename(self):
        self.enable()
        with self.assertRaisesRegex(ValueError, "already uses the name pond"):
            self.enable(name="harbor")
        self.assertEqual(self.saved()["private"]["name"], "pond")

    def test_enable_validates_name_args_and_key(self):
        for extra in ({"name": "Pond"}, {"name": "pond\n"}, {"extra_args": "--auth-key=x"},
                      {"extra_args": "--advertise-tags=tag:pond --ssh"}, {"authkey": "bad key\n"}):
            with self.subTest(extra=extra), self.assertRaises(ValueError) as caught:
                self.enable(**extra)
            self.assertNotIn("bad key", str(caught.exception))
        self.assertNotIn("private", self.saved())
        self.enable(extra_args="")
        self.assertEqual(self.spec()["services"]["tailscale"]["environment"]["TS_EXTRA_ARGS"], "")

    def test_update_keeps_private_service(self):
        self.enable()
        state = self.saved()
        before = pond_host.compose(state, state["current"], False)
        after = pond_host.compose(dict(state, current=NEW), NEW, True)
        self.assertEqual(after["services"]["tailscale"], before["services"]["tailscale"])
        self.assertEqual(after["volumes"]["tailscale"], before["volumes"]["tailscale"])
        self.assertNotEqual(after["services"]["mailbox"], before["services"]["mailbox"])

    def test_update_run_never_touches_tailscale(self):
        self.enable()
        self.calls.clear()
        state = self.saved()
        docker = pond_host.Docker(self.folder, state)
        docker.serve(NEW, fenced=True)
        docker.stop()
        docker.serve(NEW, fenced=False)
        for call in self.calls:
            self.assertNotIn("tailscale", call)
            self.assertNotIn("tailscale-" + IDENTITY, call)
        self.assertEqual(self.compose_calls("up")[0][-1], "mailbox")
        self.assertEqual(self.compose_calls("stop")[0][-1], "mailbox")
        self.assertEqual(self.spec()["services"]["tailscale"],
                         pond_host.compose(state, state["current"], False)["services"]["tailscale"])
        self.assertIn("tailscale", self.running)

    def test_status_summarises_on_host(self):
        self.enable()
        result = self.act("private-status")
        self.assertEqual(list(result), ["summary"])
        summary = result["summary"]
        self.assertEqual(set(summary), {"backend", "login_url", "online", "tagged", "cert_domain",
                                        "funnel_off", "auth_error", "name"})
        self.assertEqual((summary["backend"], summary["cert_domain"], summary["name"]), ("Running", DOMAIN, "pond"))
        text = json.dumps(result)
        for secret in ("100.64.0", "peer-laptop", "someone@", "nodekey"):
            self.assertNotIn(secret, text)
        self.assertIn(("compose", "--project-name", "pond-" + IDENTITY, "--file", str(self.folder / "compose.yaml"),
                       "exec", "-T", "tailscale", "tailscale", "status", "--json"), self.calls)

    def test_status_when_tailscale_is_not_running(self):
        self.enable()
        self.running.pop("tailscale")
        summary = self.act("private-status")["summary"]
        self.assertEqual(summary["backend"], "Stopped")
        self.assertFalse(summary["online"])

    def test_authkey_file_mode_and_cleanup(self):
        self.enable(authkey=FAKE_KEY)
        key = self.folder / "tailscale" / "authkey"
        self.assertEqual(key.read_text(), FAKE_KEY)
        self.assertEqual(stat.S_IMODE(key.stat().st_mode), 0o600)
        self.assertEqual(self.spec()["services"]["tailscale"]["environment"]["TS_AUTHKEY"], "file:/config/authkey")
        self.assertNotIn(FAKE_KEY, (self.folder / "compose.yaml").read_text())
        self.assertNotIn(FAKE_KEY, (self.folder / "state.json").read_text())
        for call in self.calls:
            self.assertNotIn(FAKE_KEY, " ".join(call))
        self.identify_compose_check()
        self.calls.clear()
        self.assertEqual(self.act("private-forget-key"), {"forgotten": True})
        self.assertFalse(key.exists())
        self.assertNotIn("TS_AUTHKEY", self.spec()["services"]["tailscale"]["environment"])
        self.assertEqual(self.compose_calls("up"), [("up", "-d", "--no-build", "--pull", "never", "tailscale")])
        self.identify_compose_check()
        self.assertEqual(self.act("private-forget-key"), {"forgotten": True})

    def test_disable_refuses_when_origin_is_private(self):
        self.state["url"] = None
        self.write_state(self.state)
        self.enable()
        self.act("private-commit", origin=ORIGIN, invites_only=False)
        with self.assertRaises(ValueError) as caught:
            self.act("private-disable")
        self.assertEqual(str(caught.exception), "The Pond's address is the private name. Confirm moving devices first")
        self.assertIn("tailscale", self.spec()["services"])
        self.calls.clear()
        self.verified.clear()
        self.assertEqual(self.act("private-disable", confirm=True), {"disabled": True, "url": None})
        self.assertNotIn("tailscale", self.spec()["services"])
        state = self.saved()
        self.assertIsNone(state["url"])
        self.assertNotIn("private", state)
        self.assertNotIn("inviteOrigin", state)
        self.assertEqual(self.spec()["services"]["mailbox"]["environment"]["MAILBOX_PUBLIC_ORIGIN"], "")
        self.assertEqual(self.compose_calls("up")[-1][-1], "mailbox")
        self.assertEqual(self.verified, [(None, None, False)])
        self.identify_compose_check()
        # The next update path verifies without an HTTPS route to check.
        docker = pond_host.Docker(self.folder, state)
        with patch.object(pond_host.Docker, "verify", pond_host.Docker.__dict__["verify"]), \
             patch.object(pond_host.Docker, "inspect"), \
             patch.object(pond_host.Docker, "admin", return_value="{}"), \
             patch.object(pond_host, "check_status"), patch.object(pond_host, "routed_health") as routed:
            docker.verify(state, state["current"], False)
        routed.assert_not_called()

    def test_disable_removes_service_folder_and_volume(self):
        self.enable(authkey=FAKE_KEY)
        self.act("private-commit", origin=ORIGIN, invites_only=True)
        self.calls.clear()
        self.verified.clear()
        self.assertEqual(self.act("private-disable"), {"disabled": True})
        rm = self.compose_calls("rm")
        self.assertIn(("rm", "-s", "-f", "tailscale"), rm)
        logout = ("exec", "-T", "tailscale", "tailscale", "logout")
        self.assertIn(logout, self.compose_calls("exec"))
        verbs = [c[5:] for c in self.calls if c[:1] == ("compose",)]
        self.assertLess(verbs.index(logout), verbs.index(("rm", "-s", "-f", "tailscale")))
        self.assertIn(("volume", "rm", "tailscale-" + IDENTITY), self.calls)
        self.assertFalse((self.folder / "tailscale").exists())
        self.assertNotIn("tailscale", self.running)
        self.assertEqual(self.volumes, set())
        state = self.saved()
        self.assertNotIn("private", state)
        self.assertNotIn("inviteOrigin", state)
        self.assertEqual(state["url"], OLD_URL)
        spec = self.spec()
        self.assertNotIn("tailscale", spec["services"])
        self.assertNotIn("tailscale", spec["volumes"])
        self.assertEqual(spec["services"]["mailbox"]["environment"]["MAILBOX_PUBLIC_ORIGIN"], OLD_URL)
        self.assertEqual(self.compose_calls("up")[-1][-1], "mailbox")
        self.assertEqual(self.verified, [(OLD_URL, None, False)])
        for call in self.calls:
            self.assertNotIn("prune", call)
        self.identify_compose_check()

    def test_disable_without_invite_origin_does_not_restart_mailbox(self):
        self.enable()
        self.calls.clear()
        self.act("private-disable")
        self.assertEqual([c[-1] for c in self.compose_calls("up")], [])

    def test_commit_sets_url_only_when_unset(self):
        self.state["url"] = None
        self.write_state(self.state)
        self.enable()
        self.assertEqual(self.act("private-commit", origin=ORIGIN, invites_only=False), {"committed": True})
        state = self.saved()
        self.assertEqual(state["url"], ORIGIN)
        self.assertNotIn("inviteOrigin", state)
        self.assertEqual(self.spec()["services"]["mailbox"]["environment"]["MAILBOX_PUBLIC_ORIGIN"], ORIGIN)
        self.assertEqual(self.compose_calls("up")[-1][-1], "mailbox")
        self.assertEqual(self.verified[-1], (ORIGIN, None, False))
        self.identify_compose_check()
        self.act("status")  # the new url passes the identity check

        self.setUp()
        self.enable()
        with self.assertRaises(ValueError) as caught:
            self.act("private-commit", origin=ORIGIN, invites_only=False)
        self.assertEqual(str(caught.exception), "The Pond already has an address. Use --use-for-invites")
        self.assertEqual(self.saved()["url"], OLD_URL)

    def test_commit_requires_private_and_a_tailnet_origin(self):
        with self.assertRaises(ValueError):
            self.act("private-commit", origin=ORIGIN, invites_only=True)
        self.enable()
        for origin in ("http://" + DOMAIN, "https://pond.example", ORIGIN + "/path", "https://" + DOMAIN + ".evil",
                       "https://tailnet-name.ts.net"):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                self.act("private-commit", origin=origin, invites_only=True)

    def test_invites_only_keeps_management_url(self):
        self.enable()
        self.assertEqual(self.act("private-commit", origin=ORIGIN, invites_only=True), {"committed": True})
        state = self.saved()
        self.assertEqual((state["url"], state["inviteOrigin"]), (OLD_URL, ORIGIN))
        self.assertEqual(self.spec()["services"]["mailbox"]["environment"]["MAILBOX_PUBLIC_ORIGIN"], ORIGIN)
        with patch.object(pond_host, "public_status", return_value={"ok": True}) as public:
            self.assertEqual(pond_host.dispatch({"action": "status", "folder": "~/pond", "url": OLD_URL,
                                                 "installation": IDENTITY}), {"ok": True})
        public.assert_called_once()
        with self.assertRaises(ValueError):
            pond_host.dispatch({"action": "status", "folder": "~/pond", "url": ORIGIN, "installation": IDENTITY})
        self.identify_compose_check()

    def test_commit_requires_the_nodes_own_name(self):
        self.enable()
        self.calls.clear()
        for domains in ([], ["pond-1.tailnet-name.ts.net"]):
            status = peer_status()
            status["CertDomains"] = domains
            self.status_json = json.dumps(status)
            with self.subTest(domains=domains), self.assertRaisesRegex(ValueError, "not the Pond's name"):
                self.act("private-commit", origin=ORIGIN, invites_only=True)
            self.assertNotIn("inviteOrigin", self.saved())
        self.assertEqual(self.compose_calls("up"), [])
        self.act("private-commit", origin="https://pond-1.tailnet-name.ts.net", invites_only=True)
        self.assertEqual(self.saved()["inviteOrigin"], "https://pond-1.tailnet-name.ts.net")

    def test_disable_survives_a_failed_logout(self):
        self.enable()
        self.running.pop("tailscale")  # exec fails: the logout is best effort
        self.assertEqual(self.act("private-disable"), {"disabled": True})
        self.assertNotIn("tailscale", self.spec()["services"])

    def test_interrupted_enable_then_another_name_says_to_rerun(self):
        started = dict(self.state, private={"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE})
        pond_host.save(self.folder / "compose.yaml", pond_host.compose(started, CURRENT, False))
        with self.assertRaisesRegex(ValueError, "with the name you started with: pond"):
            self.enable(name="harbor", extra_args="")
        self.enable(extra_args="")
        self.assertEqual(self.saved()["private"]["name"], "pond")
        spec = self.spec()
        spec["services"]["tailscale"]["environment"]["TS_HOSTNAME"] = "harbor"
        spec["services"]["tailscale"]["restart"] = "always"
        pond_host.save(self.folder / "compose.yaml", spec)
        with self.assertRaisesRegex(ValueError, "Managed Compose configuration changed"):
            self.act("private-forget-key")

    def test_private_changes_wait_for_an_unfinished_update(self):
        pond_host.save(self.folder / "operation.json", {"id": "x", "phase": "testing"})
        with self.assertRaisesRegex(ValueError, "unfinished"):
            self.enable()
        self.assertNotIn("private", self.saved())

    def test_compose_origin_falls_back_to_empty_for_unset_url(self):
        state = {"installation": IDENTITY, "url": None, "current": CURRENT}
        env = pond_host.compose(state, CURRENT, False)["services"]["mailbox"]["environment"]
        self.assertEqual(env["MAILBOX_PUBLIC_ORIGIN"], "")


class VerifyRoutes(unittest.TestCase):
    def run_verify(self, state):
        docker = pond_host.Docker(Path(tempfile.gettempdir()), state)
        report = {"installation": IDENTITY}
        with patch.object(pond_host.Docker, "inspect"), \
             patch.object(pond_host.Docker, "admin", return_value=json.dumps(report)), \
             patch.object(pond_host, "check_status"), \
             patch.object(pond_host, "routed_health") as routed:
            docker.verify(state, CURRENT, False)
        return routed

    def test_verify_without_url_skips_routed_health(self):
        self.run_verify({"installation": IDENTITY, "url": None}).assert_not_called()

    def test_verify_skips_the_private_origin_but_checks_others(self):
        private = {"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE, "origin": ORIGIN}
        self.run_verify({"installation": IDENTITY, "url": ORIGIN, "private": private}).assert_not_called()
        self.run_verify({"installation": IDENTITY, "url": OLD_URL, "private": private}).assert_called_once_with(
            OLD_URL, IDENTITY, False)


class Bundling(unittest.TestCase):
    def test_private_files_are_byte_copies_beside_the_host_program(self):
        self.assertEqual(pond_host.PRIVATE_TEMPLATE, (HERE / "pond-compose-private.json").read_text())
        self.assertEqual(pond_host.PRIVATE_SERVE, (HERE / "pond-serve-private.json").read_text())

    def test_ssh_payload_carries_private_files_and_bundles_the_helper(self):
        with patch("pond_ssh.subprocess.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = '{"result": {}}'
            pond_ssh.request("operator@pond.example", {"action": "private-status"})
            payload = json.loads(run.call_args.kwargs["input"])
            self.assertEqual(payload["private_template"], (HERE / "pond-compose-private.json").read_text())
            self.assertEqual(payload["private_serve"], (HERE / "pond-serve-private.json").read_text())
            self.assertIn("pond_private", run.call_args.args[0][-1])
            pond_ssh.request("operator@pond.example", {"action": "status"})
            self.assertIn("private_template", json.loads(run.call_args.kwargs["input"]))

    def test_bundled_program_runs_a_private_action_on_python3(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            folder = home / "pond"
            folder.mkdir()
            state = {"installation": IDENTITY, "url": OLD_URL, "current": CURRENT,
                     "private": {"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE}}
            pond_host.save(folder / "state.json", state)
            bin_dir = home / "bin"
            bin_dir.mkdir()
            (bin_dir / "docker").write_text("#!/bin/sh\nexit 0\n")
            (bin_dir / "docker").chmod(0o755)
            payload = {"action": "private-status", "folder": "~/pond", "url": OLD_URL, "installation": IDENTITY,
                       "template": (HERE / "pond-compose.json").read_text(),
                       "private_template": (HERE / "pond-compose-private.json").read_text(),
                       "private_serve": (HERE / "pond-serve-private.json").read_text()}
            env = dict(os.environ, HOME=str(home), PATH=str(bin_dir) + os.pathsep + "/usr/bin:/bin")
            out = subprocess.run([sys.executable, "-I", "-c", pond_ssh.program("private-status")], cwd=str(home),
                                 input=json.dumps(payload), capture_output=True, text=True, env=env, timeout=60)
            reply = json.loads(out.stdout)
            self.assertEqual(reply["result"]["summary"]["backend"], "Stopped", reply)


if __name__ == "__main__":
    unittest.main()
