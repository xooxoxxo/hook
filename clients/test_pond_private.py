import json
import unittest

from pond_private import (
    TAILSCALE_IMAGE,
    Step,
    forbidden_labels,
    progress_line,
    result_line,
    safe_login_url,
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

    def test_default_word_pond_in_alias_is_not_forbidden(self):
        self.assertEqual(validate_name("pond", forbidden_labels("pond", "test-mac")), "pond")
        self.assertEqual(validate_name("pond-2", forbidden_labels("pond", "test-mac")), "pond-2")
        with self.assertRaisesRegex(ValueError, "neutral"):
            validate_name("studio-pond", forbidden_labels("pond-studio", "test-mac"))
        self.assertIn("pond", forbidden_labels("pond-studio", "test-mac"))

    def test_safe_login_url(self):
        self.assertEqual(safe_login_url(LOGIN), LOGIN)
        for bad in (LOGIN + "\x1b]8;;https://evil.example\x07", "\x1b[2J" + LOGIN, "https://evil.example/a/x",
                    "http://login.tailscale.com/a/x", "https://user@login.tailscale.com/a/x",
                    "https://login.tailscale.com:8443/a/x", "https://login.tailscale.com.evil.example/a/x",
                    "https://login.tailscale.com/a/x y", "https://login.tailscale.com\\@evil.example/a",
                    "https://login.tailscale.com", "", None, 7):
            with self.subTest(bad=bad):
                self.assertIsNone(safe_login_url(bad))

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

    def test_server_verified_https_says_so(self):
        done = steps(running(), "ok", verified="server")[2]
        self.assertEqual((done.state, done.problem, done.message),
                         ("done", None, "Checked from the Pond's server; this Mac is not on the tailnet."))
        self.assertEqual(steps(running(), "ok", verified="local")[2].message,
                         "The certificate checks out and the Pond answers.")

    def test_key_path_waits_instead_of_the_browser_line(self):
        login = summarize(status(backend="NeedsLogin", auth_url=LOGIN), serve_ok())
        self.assertEqual(steps(login, "unchecked", key=True)[0],
                         Step("sign-in", "current", None, "Waiting for the Pond to join your tailnet."))
        self.assertEqual(steps(login, "unchecked")[0].problem, "login")
        rejected = summarize(status(backend="NeedsLogin", health=["auth key expired"]), serve_ok())
        self.assertEqual(steps(rejected, "unchecked", key=True)[0].problem, "key-rejected")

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
        self.assertEqual(self.enable(), {"enabled": True, "url": OLD_URL, "key": False})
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
        self.assertEqual(sorted(result), ["key", "summary", "url"])
        self.assertEqual(result["url"], OLD_URL)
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
        self.assertEqual(self.act("private-disable", confirm=True), {"disabled": True, "url": OLD_URL})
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

    def test_disable_refuses_when_new_invites_use_the_private_origin(self):
        self.enable()
        self.act("private-commit", origin=ORIGIN, invites_only=True)
        self.calls.clear()
        with self.assertRaises(ValueError) as caught:
            self.act("private-disable")
        self.assertEqual(str(caught.exception), "New invites use the private name. Confirm moving devices first")
        self.assertIn("tailscale", self.spec()["services"])
        self.assertEqual(self.saved()["inviteOrigin"], ORIGIN)
        self.assertEqual(self.compose_calls("rm"), [])

    def test_lost_commit_reply_still_matches(self):
        self.state["url"] = None
        self.write_state(self.state)
        self.enable()
        self.act("private-commit", origin=ORIGIN, invites_only=False)
        # The reply was lost: the Mac still sends url null.
        stale = {"folder": "~/pond", "url": None, "installation": IDENTITY}
        self.assertEqual(pond_host.dispatch(dict(stale, action="private-status"))["url"], ORIGIN)
        self.assertEqual(pond_host.dispatch(dict(stale, action="private-enable", name="pond",
                                                 extra_args="--advertise-tags=tag:pond"))["url"], ORIGIN)
        for action in ("status", "invite", "update", "pending"):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, "does not match"):
                pond_host.dispatch(dict(stale, action=action))
        with self.assertRaisesRegex(ValueError, "does not match"):
            pond_host.dispatch(dict(stale, action="private-status", url="https://other.tailnet-name.ts.net"))
        self.assertEqual(pond_host.dispatch(dict(stale, action="private-disable", confirm=True)),
                         {"disabled": True, "url": None})

    def test_lost_disable_reply_still_matches(self):
        self.state["url"] = None
        self.write_state(self.state)
        self.enable()
        self.act("private-commit", origin=ORIGIN, invites_only=False)
        self.act("private-disable", confirm=True)
        # The reply was lost: the Mac still sends the private origin.
        stale = {"folder": "~/pond", "url": ORIGIN, "installation": IDENTITY}
        self.assertEqual(pond_host.dispatch(dict(stale, action="private-disable", confirm=True)),
                         {"disabled": True, "url": None})
        for action in ("status", "invite", "update"):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, "does not match"):
                pond_host.dispatch(dict(stale, action=action))
        self.assertEqual(pond_host.dispatch(dict(stale, action="private-enable", name="pond",
                                                 extra_args=""))["url"], None)
        # Once a new private connection starts, the old origin no longer passes.
        with self.assertRaisesRegex(ValueError, "does not match"):
            pond_host.dispatch(dict(stale, action="private-status"))
        self.identify_compose_check()

    def test_interrupted_first_enable_says_run_on_again(self):
        started = dict(self.state, private={"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE})
        pond_host.save(self.folder / "compose.yaml", pond_host.compose(started, CURRENT, False))
        with self.assertRaises(ValueError) as caught:
            self.act("private-disable")
        self.assertEqual(str(caught.exception), "Run hook pond private on again")
        with self.assertRaises(ValueError) as caught:
            self.identify_compose_check()
        self.assertEqual(str(caught.exception), "Run hook pond private on again")
        spec = self.spec()
        spec["services"]["tailscale"]["restart"] = "always"
        pond_host.save(self.folder / "compose.yaml", spec)
        for run in (lambda: self.act("private-disable"), self.identify_compose_check):
            with self.assertRaisesRegex(ValueError, "Managed Compose configuration changed"):
                run()
        pond_host.save(self.folder / "compose.yaml", pond_host.compose(started, CURRENT, False))
        self.enable(extra_args="")
        self.identify_compose_check()

    def test_commit_rerun_changes_nothing(self):
        self.enable()
        self.act("private-commit", origin=ORIGIN, invites_only=True)
        before = (self.folder / "state.json").read_bytes(), (self.folder / "compose.yaml").read_bytes()
        self.calls.clear()
        self.verified.clear()
        self.assertEqual(self.act("private-commit", origin=ORIGIN, invites_only=True), {"committed": True})
        self.assertEqual(((self.folder / "state.json").read_bytes(), (self.folder / "compose.yaml").read_bytes()),
                         before)
        self.assertEqual(self.compose_calls("up"), [])
        self.assertEqual(self.verified, [])

    def test_update_and_rollback_keep_the_private_service(self):
        self.enable(authkey=FAKE_KEY)
        self.act("private-forget-key")
        self.act("private-commit", origin=ORIGIN, invites_only=True)
        (self.folder / "pond.env").write_text("TZ=UTC\n")
        snapshot = {"counts": {"items": 3}, "schema": 6}
        tailscale_before = self.spec()["services"]["tailscale"], self.spec()["volumes"]["tailscale"]
        self.calls.clear()
        with patch.object(pond_host.Docker, "inspect"), \
             patch.object(pond_host.Docker, "helper", return_value=snapshot), \
             patch.object(pond_host.Docker, "verify", return_value=snapshot):
            for kind, target in (("update", NEW), ("rollback", None)):
                with self.subTest(kind=kind):
                    state = self.saved()
                    result = pond_host.operate(self.folder, pond_host.Docker(self.folder, state), kind, target)
                    self.assertEqual(result["phase"], "completed")
                    spec = self.spec()
                    self.assertEqual((spec["services"]["tailscale"], spec["volumes"]["tailscale"]), tailscale_before)
                    self.assertEqual(spec["services"]["mailbox"]["environment"]["MAILBOX_PUBLIC_ORIGIN"], ORIGIN)
                    state = self.saved()
                    self.assertEqual(state["private"]["origin"], ORIGIN)
                    pond_host.Docker(self.folder, state).identify(state)
        self.assertEqual(self.saved()["current"]["digest"], CURRENT["digest"])
        compose = [c[5:] for c in self.calls if c[:1] == ("compose",)]
        self.assertTrue(compose)
        for call in compose:
            self.assertNotIn("tailscale", call)
        for call in self.calls:
            self.assertNotIn("tailscale-" + IDENTITY, call)
        self.assertIn("tailscale", self.running)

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
        self.assertEqual(self.act("private-disable"), {"disabled": True, "url": OLD_URL})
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

    # Task 2.5: the private address checked from inside the tailscale container

    def run_check(self, returncode=0, stdout=b"", origin=ORIGIN, timeout=False):
        runs = []

        def fake_run(argv, **kw):
            runs.append((argv, kw))
            if timeout:
                raise subprocess.TimeoutExpired(argv, kw.get("timeout"))
            return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=b"")

        with patch.object(pond_host.subprocess, "run", fake_run):
            result = self.act("private-https-check", origin=origin)
        return result, runs

    def test_https_check_needs_private_and_the_nodes_own_tailnet_origin(self):
        with self.assertRaisesRegex(ValueError, "private connection is off"):
            self.run_check()
        self.enable()
        for origin in ("https://pond.example", "http://" + DOMAIN, ORIGIN + "/health", ORIGIN + ":443", None):
            with self.subTest(origin=origin), self.assertRaisesRegex(ValueError, "ending in .ts.net"):
                self.run_check(origin=origin)
        # CertDomains empty or changed between polls: no check runs, the next poll catches up.
        self.assertEqual(self.run_check(origin="https://pond-1.tailnet-name.ts.net"), ({"https": "unreachable"}, []))
        self.status_json = json.dumps(dict(peer_status(), CertDomains=[]))
        self.assertEqual(self.run_check(), ({"https": "unreachable"}, []))
        self.act("private-disable")
        with self.assertRaisesRegex(ValueError, "private connection is off"):
            self.run_check()

    def test_https_check_script_cleans_up_on_signals(self):
        self.assertIn("""trap 'rm -rf "$T"' EXIT HUP INT TERM""", pond_host.HTTPS_CHECK)

    def test_status_reports_whether_a_key_is_in_use(self):
        self.enable(authkey=FAKE_KEY)
        self.assertIs(self.act("private-status")["key"], True)
        self.running.pop("tailscale")
        self.assertIs(self.act("private-status")["key"], True)  # the stopped summary too
        self.running["tailscale"] = "b" * 12
        self.act("private-forget-key")
        self.assertIs(self.act("private-status")["key"], False)

    def test_tailscale_renamed_the_node_but_the_requested_name_still_counts(self):
        # After off, the logged-out device record keeps "pond": the node comes back as pond-1.
        renamed = "pond-1.tailnet-name.ts.net"
        self.status_json = json.dumps(dict(peer_status(), CertDomains=[renamed]))
        self.enable()
        self.assertEqual(self.enable()["enabled"], True)  # a rerun of on --name pond is not a rename
        self.assertEqual(self.act("private-status")["summary"]["name"], "pond-1")
        with patch.object(pond_host.Docker, "private_https", return_value="ok") as check:
            self.assertEqual(self.act("private-https-check", origin="https://" + renamed), {"https": "ok"})
        self.assertEqual(check.call_args.args[0], renamed)
        self.act("private-commit", origin="https://" + renamed, invites_only=True)
        self.assertEqual(self.saved()["private"]["name"], "pond")
        self.assertEqual(self.enable()["enabled"], True)
        with self.assertRaisesRegex(ValueError, "already uses the name pond"):
            self.enable(name="pond-1")

    def test_https_check_runs_the_script_with_the_domain_as_an_argument(self):
        self.enable()
        result, runs = self.run_check(stdout=health_reply(200, {"ok": True, "installation": IDENTITY}))
        self.assertEqual(result, {"https": "ok"})
        self.assertEqual(len(runs), 1)
        argv, kw = runs[0]
        self.assertEqual(argv[:11], ["docker", "compose", "--project-name", "pond-" + IDENTITY, "--file",
                                     str(self.folder / "compose.yaml"), "exec", "-T", "tailscale", "sh", "-c"])
        self.assertEqual(argv[11:], [pond_host.HTTPS_CHECK, "sh", DOMAIN])
        self.assertNotIn(DOMAIN, pond_host.HTTPS_CHECK)
        self.assertNotIn("tailnet-name", pond_host.HTTPS_CHECK)
        self.assertIs(kw["stdin"], subprocess.DEVNULL)
        self.assertNotIn("input", kw)
        self.assertLessEqual(kw["timeout"], 40)
        self.assertEqual(kw["cwd"], self.folder)

    def test_https_check_results(self):
        self.enable()
        ok = {"ok": True, "installation": IDENTITY}
        cases = [
            (0, health_reply(200, ok), "ok"),
            (0, health_reply(200, ok, chunked=True), "ok"),
            (0, health_reply(200, {"ok": True, "installation": "e" * 32}), "failed"),
            (0, health_reply(200, {"ok": True}), "failed"),
            (0, health_reply(200, dict(ok, fenced=True)), "failed"),
            (0, health_reply(204, ok), "failed"),
            (0, health_reply(302, ok), "failed"),
            (0, health_reply(404, ok), "failed"),
            (0, b"response\nnot http at all", "failed"),
            (0, b"response\nHTTP/1.1 200 OK\r\n\r\nnot json", "failed"),
            (0, health_reply(503, {}), "busy"),
            (0, health_reply(502, {}), "busy"),
            (0, b"tls\n", "cert-pending"),
            (0, b"none\n", "unreachable"),
            (0, b"", "unreachable"),
            (1, b"", "unreachable"),
            (127, b"", "no-route"),
            (126, b"", "no-route"),
        ]
        for code, stdout, expected in cases:
            with self.subTest(code=code, stdout=stdout[:40], expected=expected):
                result, _ = self.run_check(code, stdout)
                self.assertEqual(result, {"https": expected})
        result, _ = self.run_check(timeout=True)
        self.assertEqual(result, {"https": "unreachable"})

    def test_https_check_never_returns_the_response(self):
        self.enable()
        body = {"ok": True, "installation": "e" * 32, "marker": "raw-body-marker"}
        result, _ = self.run_check(stdout=health_reply(200, body) + b"\r\nX-Marker: raw-header-marker")
        self.assertEqual(result, {"https": "failed"})
        self.assertNotIn("marker", json.dumps(result))

    def test_https_check_when_tailscale_status_fails_is_unreachable(self):
        self.enable()
        self.running.pop("tailscale")
        result, runs = self.run_check()
        self.assertEqual((result, runs), ({"https": "unreachable"}, []))

    def test_rerun_on_names_the_options_it_started_with(self):
        cases = [
            ({"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE},
             {"extra_args": "--advertise-tags=tag:pond"}, "--no-tag, browser sign-in"),
            ({"name": "pond", "extra_args": "--advertise-tags=tag:pond", "image": TAILSCALE_IMAGE, "authkey": True},
             {"extra_args": ""}, "tag:pond, with an auth key"),
            ({"name": "pond", "extra_args": "--advertise-tags=tag:pond", "image": TAILSCALE_IMAGE},
             {"authkey": FAKE_KEY}, "tag:pond, browser sign-in"),
        ]
        for private, rerun, words in cases:
            with self.subTest(words=words):
                started = dict(self.state, private=private)
                pond_host.save(self.folder / "compose.yaml", pond_host.compose(started, CURRENT, False))
                with self.assertRaises(ValueError) as caught:
                    self.enable(**rerun)
                self.assertEqual(str(caught.exception),
                                 "Run hook pond private on again with the options you started with: " + words)
                self.assertNotIn("private", self.saved())
                self.assertFalse((self.folder / "tailscale" / "authkey").exists())
        # Following the advice finishes the setup.
        self.enable(extra_args="--advertise-tags=tag:pond")
        self.assertEqual(self.saved()["private"]["extra_args"], "--advertise-tags=tag:pond")
        # A hand-edited file is still refused.
        self.write_state(self.state)
        started = dict(self.state, private={"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE})
        spec = pond_host.compose(started, CURRENT, False)
        spec["services"]["tailscale"]["restart"] = "always"
        pond_host.save(self.folder / "compose.yaml", spec)
        with self.assertRaisesRegex(ValueError, "Managed Compose configuration changed"):
            self.enable()

    def test_enable_reports_whether_a_key_is_in_use(self):
        self.assertIs(self.enable()["key"], False)
        self.assertIs(self.enable(authkey=FAKE_KEY)["key"], True)
        self.assertIs(self.enable()["key"], True)  # the key file is still there
        self.act("private-forget-key")
        self.assertIs(self.enable()["key"], False)


class VerifyRoutes(unittest.TestCase):
    def run_verify(self, state, private=("ok",), fenced=False):
        docker = pond_host.Docker(Path(tempfile.gettempdir()), state)
        report = {"installation": IDENTITY}
        self.checks, self.sleeps, now = [], [], [0.0]
        answers = list(private)

        def check(docker_self, domain, installation, fenced):
            self.checks.append((domain, installation, fenced))
            return answers.pop(0) if len(answers) > 1 else answers[0]

        def sleep(seconds):
            self.sleeps.append(seconds)
            now[0] += seconds

        with patch.object(pond_host.Docker, "inspect"), \
             patch.object(pond_host.Docker, "admin", return_value=json.dumps(report)), \
             patch.object(pond_host.Docker, "private_https", check), \
             patch.object(pond_host.time, "monotonic", lambda: now[0]), \
             patch.object(pond_host.time, "sleep", sleep), \
             patch.object(pond_host, "check_status"), \
             patch.object(pond_host, "routed_health") as routed:
            docker.verify(state, CURRENT, fenced)
        return routed

    def test_verify_without_url_skips_routed_health(self):
        self.run_verify({"installation": IDENTITY, "url": None}).assert_not_called()
        self.assertEqual(self.checks, [])

    def test_verify_checks_the_private_origin_from_the_container_and_others_routed(self):
        private = {"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE, "origin": ORIGIN}
        self.run_verify({"installation": IDENTITY, "url": ORIGIN, "private": private}).assert_not_called()
        self.assertEqual(self.checks, [(DOMAIN, IDENTITY, False)])
        self.run_verify({"installation": IDENTITY, "url": ORIGIN, "private": private}, fenced=True)
        self.assertEqual(self.checks, [(DOMAIN, IDENTITY, True)])
        self.run_verify({"installation": IDENTITY, "url": OLD_URL, "private": private}).assert_called_once_with(
            OLD_URL, IDENTITY, False)
        self.assertEqual(self.checks, [])

    def test_verify_starts_no_private_check_that_would_overrun_the_budget(self):
        private = {"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE, "origin": ORIGIN}
        state = {"installation": IDENTITY, "url": ORIGIN, "private": private}
        docker = pond_host.Docker(Path(tempfile.gettempdir()), state)
        now, starts = [0.0], []

        def check(docker_self, domain, installation, fenced):
            starts.append(now[0])
            now[0] += 25  # an attempt that ends in unreachable after a while
            return "unreachable"

        def sleep(seconds):
            now[0] += seconds

        with patch.object(pond_host.Docker, "inspect"), \
             patch.object(pond_host.Docker, "admin", return_value="{}"), \
             patch.object(pond_host.Docker, "private_https", check), \
             patch.object(pond_host.time, "monotonic", lambda: now[0]), \
             patch.object(pond_host.time, "sleep", sleep), \
             patch.object(pond_host, "check_status"), \
             self.assertRaisesRegex(ValueError, "HTTPS route did not reach"):
            docker.verify(state, CURRENT, False)
        # At 78 s only 22 s remain, less than one attempt's 40 s timeout: no fourth attempt.
        self.assertEqual(starts, [0, 26, 52])
        self.assertEqual(now[0], 78)

    def test_verify_retries_the_private_check_then_fails_like_a_routed_check(self):
        private = {"name": "pond", "extra_args": "", "image": TAILSCALE_IMAGE, "origin": ORIGIN}
        state = {"installation": IDENTITY, "url": ORIGIN, "private": private}
        self.run_verify(state, private=("unreachable", "cert-pending", "ok"))
        self.assertEqual((len(self.checks), self.sleeps), (3, [1, 1]))
        for answer in ("cert-pending", "failed", "busy", "no-route"):
            with self.subTest(answer=answer), self.assertRaisesRegex(ValueError, "HTTPS route did not reach"):
                self.run_verify(state, private=(answer,))
            self.assertEqual(sum(self.sleeps), 61)  # the last attempt starts with 40 s left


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



# ---- The CLI: hook pond private on|status|off and install --private (fake SSH, nothing leaves) ----

import dataclasses
import io
from types import SimpleNamespace
from urllib.parse import quote

import pond_install
import pond_private
import pond_private_cli
import relay_cli

REAL_SERVER_CHECK = pond_private_cli.server_https_check
SSH_TARGET = "operator@server.example"
LOGIN_B = "https://login.tailscale.com/a/y"
NO_TERMINAL = "A controlling terminal is required to show the sign-in link"
DESCRIPTOR = {"version": "1.16.0", "digest": "sha256:" + "a" * 64,
              "features": ["longAnswers", "admission", "managedInstall"], "platform": "linux/arm64"}


def snap(backend="Running", cert=True, login=None, health=None, tags=("tag:pond",), domain=DOMAIN):
    s = summarize(status(backend=backend, auth_url=login or "", tags=tags, health=health,
                         cert_domains=[domain] if cert else []), serve_ok())
    return dataclasses.asdict(s)


NEEDS_LOGIN = snap("NeedsLogin", cert=False, login=LOGIN, tags=())
NEEDS_APPROVAL = snap("NeedsMachineAuth", cert=False)
NO_CERT = snap("Running", cert=False)
READY = snap("Running")


class FakeSSH:
    """Stands in for subprocess.run inside pond_ssh.request: records argv and the stdin JSON."""

    def __init__(self, statuses, url=OLD_URL, installed=True, claimed=False, refuse_disable=False, stale=(),
                 server=None, key=False):
        self.server = list(server) if server is not None else None  # private-https-check answers
        self.key = key  # the host's key flag: a key file left by an earlier run
        self.stale = set(stale)  # urls a Mac that missed a reply may still send to private-* actions
        self.calls = []
        self.statuses = list(statuses)
        self.url = url
        self.installed = installed
        self.claimed = claimed
        self.refuse_disable = refuse_disable
        self.origin = None

    def __call__(self, argv, input=None, **kw):
        payload = json.loads(input)
        for key in ("template", "private_template", "private_serve"):
            payload.pop(key)
        self.calls.append((list(argv), payload))
        if payload["action"] == "private-https-check" and self.server and self.server[0] == "ssh-down":
            self.server.pop(0)
            return SimpleNamespace(returncode=255, stdout="", stderr="")  # SSH dropped
        try:
            envelope = {"result": self.handle(payload)}
        except ValueError as exc:
            envelope = {"error": str(exc)}
        return SimpleNamespace(returncode=0, stdout=json.dumps(envelope), stderr="")

    def actions(self):
        return [payload["action"] for _, payload in self.calls]

    def sent(self, action):
        return [payload for _, payload in self.calls if payload["action"] == action]

    def handle(self, p):
        action = p["action"]
        if action == "preflight":
            info = {"platform": "linux/arm64", "installed": self.installed}
            if self.installed:
                info.update(current=DESCRIPTOR, installation=IDENTITY, url=self.url)
            return info
        if action == "install":
            if self.installed and p["url"] != self.url:
                raise ValueError("The existing installation has a different HTTPS origin")
            self.installed, self.url = True, p["url"]
            return {"installation": IDENTITY}
        if p.get("installation") != IDENTITY or (
                p["url"] != self.url and not (action.startswith("private-") and p["url"] in self.stale)):
            raise ValueError("The SSH installation does not match this Mac's saved origin and identity")
        if action == "private-enable":
            return {"enabled": True, "url": self.url, "key": self.key or "authkey" in p}
        if action == "private-https-check":
            if self.server is None:
                raise ValueError("The private connection is off")
            return {"https": self.server.pop(0) if len(self.server) > 1 else self.server[0]}
        if action == "private-status":
            return {"summary": self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0], "url": self.url,
                    "key": self.key}
        if action == "private-forget-key":
            return {"forgotten": True}
        if action == "private-commit":
            if self.url is None or self.url == p["origin"]:
                self.url = p["origin"]
            elif p["invites_only"] is not True:
                raise ValueError("The Pond already has an address. Use --use-for-invites")
            self.origin = p["origin"]
            return {"committed": True}
        if action == "private-disable":
            if self.refuse_disable and p.get("confirm") is not True:
                raise ValueError("The Pond's address is the private name. Confirm moving devices first")
            if self.url is not None and self.url == self.origin:
                self.url = None
            return {"disabled": True, "url": self.url}
        if action == "status":
            report = {"installation": IDENTITY, "version": {"service": "pond", "version": "1.16.0",
                      "features": DESCRIPTOR["features"]}, "admission": "native", "claimed": self.claimed,
                      "health": {"ok": True}, "telegram": False}
            return {"report": report, "current": DESCRIPTOR, "operation": None, "backup": None}
        if action == "invite":
            return {"link": "hook://join?v=2&pond=" + quote(self.url, safe="") + "#synthetic"}
        raise ValueError("Unknown Pond management action")


class Clock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds

    def time(self):
        return self.now


class Terminal(io.StringIO):
    def isatty(self):
        return True


class FdOut(io.StringIO):
    """Captured stdout whose file descriptor is a real pipe, socket or regular file."""

    def __init__(self, fd):
        super().__init__()
        self.fd = fd

    def fileno(self):
        return self.fd


class Cli(unittest.TestCase):
    def pipe_out(self):
        """stdout as the Mac app sees it: a pipe."""
        read_end, write_end = os.pipe()
        self.addCleanup(os.close, read_end)
        self.addCleanup(os.close, write_end)
        return FdOut(write_end)

    def file_out(self):
        """stdout redirected to a file: on --json > setup.log."""
        fd = os.open(str(self.path.parent / "setup.log"), os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, fd)
        return FdOut(fd)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "config.json"
        self.env = {"RELAY_CONFIG": str(self.path)}
        self.clock = Clock()
        self.https = ["ok"]
        self.https_calls = []
        self.server_calls = []
        self.keychain = []
        self.tty = None  # None: there is no /dev/tty
        self.routed = []
        self.real_server = False  # True: the real server_https_check over FakeSSH

    def manage(self, url=OLD_URL):
        pond_install.bind_config(self.path, SSH_TARGET, "~/pond", url, IDENTITY)

    def local_check(self, origin, installation):
        self.https_calls.append((origin, installation))
        return self.https.pop(0) if len(self.https) > 1 else self.https[0]

    def server_check(self, remote, origin, installation):
        self.server_calls.append(origin)
        if self.real_server:
            return REAL_SERVER_CHECK(remote, origin, installation)
        return "no-route"

    def read_keychain(self, service):
        self.keychain.append(service)
        return FAKE_KEY

    def open_terminal(self):
        if self.tty is None:
            raise OSError("no tty")
        return contextlib_closing(self.tty)

    def run_cli(self, fake, *args, stdout=None):
        out = stdout if stdout is not None else io.StringIO()
        err = io.StringIO()
        with patch("pond_ssh.subprocess.run", fake), \
                patch.object(pond_private_cli, "sleep", self.clock.sleep), \
                patch.object(pond_private_cli, "clock", self.clock.time), \
                patch.object(pond_private_cli, "local_https_check", self.local_check), \
                patch.object(pond_private_cli, "server_https_check", self.server_check), \
                patch.object(pond_private_cli, "read_keychain", self.read_keychain), \
                patch.object(pond_private_cli, "open_terminal", self.open_terminal), \
                patch.object(pond_private_cli, "local_hostname", lambda: "test-mac"), \
                patch.object(pond_install, "candidate", return_value=DESCRIPTOR), \
                patch.object(pond_host, "routed_health", lambda *a: self.routed.append(a)):
            code = relay_cli.main(["pond", *args], env=self.env, stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def lines(self, text):
        return [json.loads(line) for line in text.splitlines()]

    def config(self):
        return json.loads(self.path.read_text())

    def receipt(self):
        return pond_host.read(pond_install.receipt(self.path, SSH_TARGET, "~/pond"))

    # Brief Step 1

    def test_on_requires_managed_pond(self):
        for config in (None, {"source": "local"}, {"pondSSHHost": SSH_TARGET, "mailboxURL": OLD_URL},
                       {"pondSSHHost": SSH_TARGET, "pondFolder": "~/pond", "mailboxURL": OLD_URL}):
            with self.subTest(config=config):
                if config is not None:
                    self.path.write_text(json.dumps(config))
                fake = FakeSSH([READY])
                code, out, err = self.run_cli(fake, "private", "on")
                self.assertEqual(code, 2)
                self.assertIn("Private connections need a Pond installed by Hook", err)
                self.assertEqual(fake.calls, [])

    def test_on_json_emits_steps_in_order(self):
        self.manage()
        fake = FakeSSH([NEEDS_LOGIN, NEEDS_APPROVAL, NO_CERT, READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", stdout=self.pipe_out())
        self.assertEqual((code, err), (0, ""))
        lines = self.lines(out)
        pairs = [(line["step"], line["state"]) for line in lines[:-1]]
        self.assertEqual(pairs, [("sign-in", "current"), ("approve", "waiting"), ("https", "waiting"),
                                 ("sign-in", "done"), ("approve", "current"),
                                 ("approve", "done"), ("https", "problem"),
                                 ("https", "done")])
        self.assertEqual(lines[0]["loginURL"], LOGIN)
        self.assertEqual(lines[-2]["address"], ORIGIN)
        self.assertEqual(lines[-1]["result"], "ready")
        self.assertEqual(lines[-1]["address"], ORIGIN)
        self.assertEqual(sum(LOGIN in line for line in out.splitlines()), 1)
        self.assertEqual(self.https_calls, [(ORIGIN, IDENTITY)])
        self.assertEqual(self.clock.sleeps, [3, 3, 3])
        self.assertEqual(fake.sent("private-enable")[0]["extra_args"], "--advertise-tags=tag:pond")
        self.assertNotIn("authkey", fake.sent("private-enable")[0])

    def test_login_url_only_on_tty_or_json_pipe(self):
        self.manage()
        stored = io.StringIO()  # stdout redirected to a file
        fake = FakeSSH([NEEDS_LOGIN, NEEDS_LOGIN, READY])
        code, out, err = self.run_cli(fake, "private", "on", stdout=stored)
        self.assertEqual(code, 0)
        self.assertNotIn(LOGIN, out + err)
        self.assertNotIn("login.tailscale.com", self.path.read_text())
        self.assertIn(NO_TERMINAL, out)
        self.assertIn("Finish signing in in your browser. Hook waits here.", out)
        # With a controlling terminal the link goes there, and still not to stdout.
        self.tty = Terminal()
        fake = FakeSSH([NEEDS_LOGIN, READY])
        code, out, err = self.run_cli(fake, "private", "on", stdout=io.StringIO())
        self.assertEqual(code, 0)
        self.assertNotIn(LOGIN, out + err)
        self.assertIn(LOGIN, self.tty.getvalue())
        # A terminal on stdout gets the link directly.
        terminal = Terminal()
        fake = FakeSSH([NEEDS_LOGIN, READY])
        code, out, _ = self.run_cli(fake, "private", "on", stdout=terminal)
        self.assertIn(LOGIN, out)
        # --json into the Mac app's pipe carries the link on the login step line.
        code, out, err = self.run_cli(FakeSSH([NEEDS_LOGIN, READY]), "private", "on", "--json",
                                      stdout=self.pipe_out())
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.lines(out)[0]["loginURL"], LOGIN)
        # --json into a regular file (on --json > setup.log): the link goes to the terminal only.
        for tty in (None, Terminal()):
            with self.subTest(tty=tty):
                self.tty = tty
                code, out, err = self.run_cli(FakeSSH([NEEDS_LOGIN, NEEDS_LOGIN, READY]), "private", "on",
                                              "--json", stdout=self.file_out())
                self.assertEqual(code, 0)
                self.assertNotIn(LOGIN, out + err)
                self.assertNotIn("loginURL", out)
                first = self.lines(out)[0]
                self.assertEqual((first["step"], first["problem"]), ("sign-in", "login"))
                if tty is None:
                    self.assertEqual(err.count(NO_TERMINAL), 1)
                else:
                    self.assertEqual(tty.getvalue(), LOGIN + "\n")
                    self.assertEqual(err, "")
        self.assertNotIn("login.tailscale.com", self.path.read_text())

    def test_stdout_reaches_the_app_only_as_terminal_pipe_or_socket(self):
        import socket
        reaches = pond_private_cli.reaches_app
        self.assertTrue(reaches(Terminal()))
        self.assertTrue(reaches(self.pipe_out()))
        left, right = socket.socketpair()
        self.addCleanup(left.close)
        self.addCleanup(right.close)
        self.assertTrue(reaches(FdOut(left.fileno())))
        self.assertFalse(reaches(self.file_out()))
        self.assertFalse(reaches(io.StringIO()))
        fifo = self.path.parent / "fifo"
        os.mkfifo(str(fifo))
        fd = os.open(str(fifo), os.O_RDWR)  # O_RDWR: no reader needed on macOS and Linux
        self.addCleanup(os.close, fd)
        self.assertTrue(reaches(FdOut(fd)))

    def test_auth_key_goes_on_stdin_only(self):
        self.manage()
        fake = FakeSSH([NEEDS_LOGIN, NO_CERT, NO_CERT, READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--auth-key-keychain", "Hook Pond Tailscale")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.keychain, ["Hook Pond Tailscale"])
        for argv, payload in fake.calls:
            self.assertNotIn(FAKE_KEY, " ".join(argv))
        self.assertEqual(fake.sent("private-enable")[0]["authkey"], FAKE_KEY)
        self.assertEqual([p for p in fake.sent("private-status") if FAKE_KEY in json.dumps(p)], [])
        self.assertNotIn(FAKE_KEY, out + err)
        self.assertEqual(len(fake.sent("private-forget-key")), 1)
        actions = fake.actions()
        self.assertEqual(actions.index("private-forget-key"), 3)  # right after the first Running status

    def test_key_forgotten_once_signed_in_awaiting_approval(self):
        self.manage()
        fake = FakeSSH([NEEDS_LOGIN, NEEDS_APPROVAL])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--wait", "9",
                                      "--auth-key-keychain", "Hook Pond Tailscale")
        self.assertEqual(code, 3, err)
        actions = fake.actions()
        self.assertEqual(actions.count("private-forget-key"), 1)
        self.assertEqual(actions[:4], ["private-enable", "private-status", "private-status", "private-forget-key"])

    def test_tag_refused_then_no_tag(self):
        self.manage()
        refused = snap("NeedsLogin", cert=False, tags=(), health=["requested tags [tag:pond] are invalid or not permitted"])
        fake = FakeSSH([refused])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 1)
        lines = self.lines(out)
        first = lines[0]
        self.assertEqual((first["step"], first["state"], first["problem"]), ("sign-in", "problem", "tag-refused"))
        self.assertEqual(lines[-1]["result"], "failed")
        self.assertEqual(fake.actions(), ["private-enable", "private-status", "private-forget-key"])
        rejected = snap("NeedsLogin", cert=False, tags=(), health=["auth key expired"])
        fake = FakeSSH([rejected])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--auth-key-keychain", "Hook Pond Tailscale")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[0]["problem"], "key-rejected")
        self.assertEqual(fake.actions().count("private-forget-key"), 1)
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--no-tag")
        self.assertEqual(code, 0)
        self.assertEqual(fake.sent("private-enable")[0]["extra_args"], "")

    def test_commit_only_after_https_ok(self):
        self.manage(None)
        self.https = ["no-route"]
        fake = FakeSSH([READY], url=None)
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 3)
        lines = self.lines(out)
        self.assertEqual(lines[-1]["result"], "waiting")
        self.assertNotIn("address", lines[-1])
        self.assertNotIn("private-commit", fake.actions())
        self.assertEqual(self.server_calls, [ORIGIN])
        self.assertIsNone(self.config()["mailboxURL"])
        self.assertEqual(self.clock.sleeps, [])  # a name that does not resolve ends the run at once

    def test_unreachable_while_the_node_starts_is_retried(self):
        # Timeouts, refused and reset connections after the name resolved: a slow first
        # certificate fetch, or the container recreated by private-forget-key.
        self.manage()
        self.https = ["unreachable", "unreachable", "ok"]
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--use-for-invites")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.clock.now, 6)
        self.assertEqual(self.server_calls, [])
        self.assertEqual(len(fake.sent("private-commit")), 1)

    def test_unreachable_for_three_minutes_fails(self):
        self.manage()
        self.https = ["unreachable"]
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--use-for-invites")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["message"], pond_private_cli.BUSY_LATE)
        self.assertGreaterEqual(self.clock.now, 180)
        self.assertLess(self.clock.now, 190)
        self.assertEqual(self.server_calls, [])
        self.assertNotIn("private-commit", fake.actions())

    def test_wait_timeout_exits_3(self):
        self.manage()
        fake = FakeSSH([NEEDS_APPROVAL])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--wait", "30")
        self.assertEqual(code, 3)
        lines = self.lines(out)
        self.assertEqual(lines[-1]["result"], "waiting")
        self.assertEqual(len(lines), 4)  # three steps once, then the result: no line per poll
        self.assertEqual(sum(self.clock.sleeps), 30)
        self.assertTrue(all(s == 3 for s in self.clock.sleeps))
        self.assertNotIn("private-commit", fake.actions())

    def test_existing_origin_needs_flag(self):
        self.manage(OLD_URL)
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        last = self.lines(out)[-1]
        self.assertEqual((last["result"], last["address"]), ("ready", ORIGIN))
        self.assertNotIn("private-commit", fake.actions())
        self.assertEqual(self.config()["mailboxURL"], OLD_URL)
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--use-for-invites")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(fake.sent("private-commit"), [dict(fake.sent("private-commit")[0], origin=ORIGIN,
                                                            invites_only=True)])
        self.assertEqual(self.config()["mailboxURL"], OLD_URL)
        self.assertEqual(self.receipt()["url"], OLD_URL)

    def test_install_private_rejects_url(self):
        fake = FakeSSH([READY], installed=False, url=None)
        code, out, err = self.run_cli(fake, "install", SSH_TARGET, "--url", OLD_URL, "--private")
        self.assertEqual(code, 2)
        self.assertEqual(fake.calls, [])
        self.assertFalse(self.path.exists())

    def test_install_private_prints_invite_only_after_commit(self):
        self.path.write_text('{"source":"local","unrelated":7}')
        tty = Terminal()
        fake = FakeSSH([NEEDS_LOGIN, READY], installed=False, url=None)
        self.https = ["no-route"]
        code, out, err = self.run_cli(fake, "install", SSH_TARGET, "--private", stdout=tty)
        self.assertEqual(code, 3, err)
        self.assertNotIn("invite", fake.actions())
        self.assertNotIn("private-commit", fake.actions())
        self.assertNotIn("hook://join", out)
        self.assertEqual(self.config(), {"source": "local", "unrelated": 7})
        self.assertEqual(fake.sent("install")[0]["url"], None)
        # Rerun once the Mac has a route: it resumes the same install.
        self.https = ["ok"]
        tty = Terminal()
        code, out, err = self.run_cli(fake, "install", SSH_TARGET, "--private", stdout=tty)
        self.assertEqual((code, err), (0, ""))
        actions = fake.actions()
        tail = actions[actions.index("preflight", 1):]
        self.assertEqual([a for a in tail if a not in ("private-status", "private-forget-key")],
                         ["preflight", "install", "private-enable", "private-commit", "status", "invite"])
        self.assertEqual(fake.sent("private-commit")[-1]["invites_only"], False)
        link = [line for line in out.splitlines() if line.startswith("hook://join")][0]
        from urllib.parse import parse_qs, urlsplit
        self.assertEqual(parse_qs(urlsplit(link).query)["pond"], [ORIGIN])
        self.assertEqual(self.routed, [(ORIGIN, IDENTITY, False)])
        config = self.config()
        self.assertEqual((config["mailboxURL"], config["pondSSHHost"], config["unrelated"]),
                         (ORIGIN, SSH_TARGET, 7))
        self.assertEqual(self.receipt(), {"installation": IDENTITY, "url": ORIGIN})
        self.assertNotIn("#synthetic", self.path.read_text())

    # Controller rulings

    def test_private_only_pond_reenables_and_commits_url(self):
        self.manage(None)
        fake = FakeSSH([READY], url=None)
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(fake.sent("private-commit")[0]["invites_only"], False)
        self.assertEqual(fake.sent("private-enable")[0]["url"], None)
        self.assertEqual(self.config()["mailboxURL"], ORIGIN)
        self.assertEqual(self.receipt()["url"], ORIGIN)
        # The same works with mailboxURL absent from the config.
        config = self.config()
        config.pop("mailboxURL")
        self.path.write_text(json.dumps(config))
        pond_host.save(pond_install.receipt(self.path, SSH_TARGET, "~/pond"), {"installation": IDENTITY, "url": None})
        fake = FakeSSH([READY], url=None)
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))

    def test_off_rebinds_url_none(self):
        self.manage(ORIGIN)
        fake = FakeSSH([READY], url=ORIGIN, refuse_disable=True)
        fake.origin = ORIGIN
        code, out, err = self.run_cli(fake, "private", "off", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["result"], "failed")
        self.assertIn("Confirm moving devices first", self.lines(out)[-1]["message"])
        self.assertEqual(self.config()["mailboxURL"], ORIGIN)
        code, out, err = self.run_cli(fake, "private", "off", "--confirm")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(fake.sent("private-disable")[-1]["confirm"], True)
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("state volume", out)
        config = self.config()
        self.assertEqual((config["mailboxURL"], config["pondSSHHost"], config["pondFolder"]),
                         (None, SSH_TARGET, "~/pond"))
        self.assertEqual(self.receipt(), {"installation": IDENTITY, "url": None})
        # Later requests carry url null and pass the host's identity check.
        fake.statuses = [READY]
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))

    def test_lost_commit_reply_rebinds_to_the_hosts_url(self):
        self.manage(None)
        fake = FakeSSH([READY], url=ORIGIN, stale={None})
        fake.origin = ORIGIN
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("private-commit", fake.actions())
        self.assertEqual(fake.sent("private-status")[0]["url"], ORIGIN)
        self.assertEqual((self.config()["mailboxURL"], self.receipt()["url"]), (ORIGIN, ORIGIN))
        # status rebinds too
        self.manage(None)
        code, out, err = self.run_cli(fake, "private", "status", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((self.config()["mailboxURL"], self.receipt()["url"]), (ORIGIN, ORIGIN))

    def test_lost_disable_reply_rebinds_to_no_url(self):
        self.manage(ORIGIN)
        fake = FakeSSH([READY], url=None, stale={ORIGIN})
        code, out, err = self.run_cli(fake, "private", "off", "--confirm")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((self.config()["mailboxURL"], self.receipt()["url"]), (None, None))
        # A later on commits the private address again.
        self.manage(ORIGIN)
        fake = FakeSSH([READY], url=None, stale={ORIGIN})
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(fake.sent("private-commit")[0]["invites_only"], False)
        self.assertEqual(fake.sent("private-commit")[0]["url"], None)
        self.assertEqual((self.config()["mailboxURL"], self.receipt()["url"]), (ORIGIN, ORIGIN))

    def test_host_url_outside_the_two_transitions_is_refused(self):
        self.manage(OLD_URL)
        fake = FakeSSH([READY], url="https://other.example", stale={OLD_URL})
        code, out, err = self.run_cli(fake, "private", "status", "--json")
        self.assertEqual(code, 1)
        self.assertIn("Saved management origin differs", err)
        self.assertEqual(self.config()["mailboxURL"], OLD_URL)

    def test_off_keeps_a_public_url(self):
        self.manage(OLD_URL)
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "off")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.config()["mailboxURL"], OLD_URL)

    def test_status_never_prints_login_url(self):
        self.manage()
        for flags in ((), ("--json",)):
            with self.subTest(flags=flags):
                self.tty = Terminal()
                fake = FakeSSH([NEEDS_LOGIN])
                code, out, err = self.run_cli(fake, "private", "status", *flags, stdout=Terminal())
                self.assertEqual(code, 3)
                self.assertNotIn(LOGIN, out + err + self.tty.getvalue())
                self.assertNotIn("loginURL", out)
                self.assertEqual(fake.actions(), ["private-status"])
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "status", "--json")
        self.assertEqual(code, 0)
        lines = self.lines(out)
        self.assertEqual([line.get("state") for line in lines[:3]], ["done", "done", "done"])
        self.assertEqual((lines[-1]["result"], lines[-1]["address"]), ("ready", ORIGIN))

    def test_new_login_url_is_shown_again(self):
        self.manage()
        fake = FakeSSH([NEEDS_LOGIN, snap("NeedsLogin", cert=False, login=LOGIN_B, tags=()), READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", stdout=self.pipe_out())
        self.assertEqual(code, 0)
        urls = [line.get("loginURL") for line in self.lines(out) if "loginURL" in line]
        self.assertEqual(urls, [LOGIN, LOGIN_B])

    def test_name_must_be_neutral(self):
        self.manage()
        for name, message in (("server-pond", "neutral"), ("Pond", "lowercase"), ("test-pond", "neutral")):
            with self.subTest(name=name):
                fake = FakeSSH([READY])
                code, out, err = self.run_cli(fake, "private", "on", "--name", name)
                self.assertEqual(code, 2)
                self.assertIn(message, err)
                self.assertEqual(fake.calls, [])

    def test_cert_pending_retries_for_three_minutes_then_fails(self):
        self.manage()
        self.https = ["cert-pending"]
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 1)
        lines = self.lines(out)
        self.assertEqual([(l.get("step"), l.get("problem")) for l in lines if l.get("step") == "https"],
                         [("https", "cert-pending"), ("https", "timeout")])
        self.assertEqual(lines[-1]["result"], "failed")
        self.assertGreaterEqual(self.clock.now, 180)
        self.assertLess(self.clock.now, 190)
        self.assertNotIn("private-commit", fake.actions())

    def test_wrong_installation_fails_without_commit(self):
        self.manage(None)
        self.https = ["failed"]
        fake = FakeSSH([READY], url=None)
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["result"], "failed")
        self.assertNotIn("private-commit", fake.actions())

    def test_ssh_failure_in_json_mode_ends_with_a_result_line(self):
        self.manage()
        fake = FakeSSH([READY], url="https://other.example")
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["result"], "failed")
        self.assertIn("does not match", err)

    def test_unexpected_login_link_is_dropped(self):
        self.manage()
        evil = snap("NeedsLogin", cert=False, login="https://evil.example/a/x", tags=())
        fake = FakeSSH([evil, READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 0)
        first = self.lines(out)[0]
        self.assertNotIn("loginURL", first)
        self.assertEqual(first["message"], pond_private.MSG_BAD_LINK)
        self.assertNotIn("evil.example", out + err)
        self.tty = Terminal()
        escape = snap("NeedsLogin", cert=False, login=LOGIN + "\x1b[2J", tags=())
        code, out, err = self.run_cli(FakeSSH([escape, READY]), "private", "on", stdout=Terminal())
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b", out + self.tty.getvalue())
        self.assertNotIn(LOGIN, out + self.tty.getvalue())
        self.assertIn(pond_private.MSG_BAD_LINK, out)

    def test_cert_domain_must_be_a_tailnet_name(self):
        for domain in ("pond.evil.example", "tailnet-name.ts.net", "pond.tailnet-name.ts.net:8443",
                       "pond.tailnet-name.ts.net/x", "user@pond.tailnet-name.ts.net", "Pond.tailnet-name.ts.net",
                       "pond.tailnet-name.ts.net\x1b[2J"):
            with self.subTest(domain=domain):
                self.manage(None)
                self.https_calls = []
                fake = FakeSSH([snap("Running", domain=domain)], url=None)
                code, out, err = self.run_cli(fake, "private", "on", "--json")
                self.assertEqual(code, 1)
                last = self.lines(out)[-1]
                self.assertEqual((last["result"], last["message"]), ("failed", pond_private_cli.BAD_NAME))
                self.assertNotIn("private-commit", fake.actions())
                self.assertEqual(self.https_calls, [])
                self.assertIsNone(self.config()["mailboxURL"])

    def test_tailnet_origin(self):
        self.assertEqual(pond_private_cli.tailnet_origin(ORIGIN), ORIGIN)
        self.assertEqual(pond_private_cli.tailnet_origin(ORIGIN + ":443"), ORIGIN)
        for bad in ("https://tailnet-name.ts.net", ORIGIN + ":8443", ORIGIN + "/x", ORIGIN + "?q",
                    ORIGIN + "#f", "https://user@" + DOMAIN, "http://" + DOMAIN, "https://pond.example",
                    "https://pond.tailnet-name.ts.net.evil.example", "https://-pond.tailnet-name.ts.net", "https://POND.tailnet-name.ts.net", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pond_private_cli.tailnet_origin(bad)

    def test_address_change_keeps_credential_and_source(self):
        self.manage(ORIGIN)
        config = dict(self.config(), source="local", credentialRef="test-ref", tokenFile="/synthetic/token",
                      enrolledAgent="Test agent", unrelated=7)
        self.path.write_text(json.dumps(config))
        fake = FakeSSH([READY], url=ORIGIN, refuse_disable=True)
        fake.origin = ORIGIN
        code, out, err = self.run_cli(fake, "private", "off", "--confirm")
        self.assertEqual((code, err), (0, ""))
        after = self.config()
        self.assertIsNone(after["mailboxURL"])
        self.assertEqual(self.receipt(), {"installation": IDENTITY, "url": None})
        for key in ("source", "credentialRef", "tokenFile", "enrolledAgent", "unrelated", "pondSSHHost", "pondFolder"):
            self.assertEqual(after[key], config[key], key)
        fake.statuses = [READY]
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        after = self.config()
        self.assertEqual(after["mailboxURL"], ORIGIN)
        self.assertEqual(self.receipt(), {"installation": IDENTITY, "url": ORIGIN})
        for key in ("source", "credentialRef", "tokenFile", "enrolledAgent", "unrelated"):
            self.assertEqual(after[key], config[key], key)

    def test_status_with_extra_fields_is_read_and_missing_fields_fail_cleanly(self):
        self.manage()
        code, out, err = self.run_cli(FakeSSH([dict(READY, futureField=True)]), "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        broken = {k: v for k, v in READY.items() if k != "backend"}
        code, out, err = self.run_cli(FakeSSH([broken]), "private", "on", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["result"], "failed")
        self.assertIn("unreadable Tailscale status", err)

    def test_interrupt_and_unexpected_errors_end_with_a_result_line(self):
        self.manage()
        def interrupted(seconds):
            raise KeyboardInterrupt
        self.clock.sleep = interrupted
        code, out, err = self.run_cli(FakeSSH([NEEDS_APPROVAL]), "private", "on", "--json")
        self.assertEqual(code, 130)
        self.assertEqual(self.lines(out)[-1]["result"], "failed")
        self.assertIn("Stopped", err)
        self.clock = Clock()
        self.local_check = lambda origin, installation: (_ for _ in ()).throw(RuntimeError("boom"))
        code, out, err = self.run_cli(FakeSSH([READY]), "private", "on", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["result"], "failed")
        self.assertNotIn("boom", out + err)

    def test_server_errors_are_retried_like_a_pending_certificate(self):
        self.manage()
        self.https = ["busy", "busy", "ok"]
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.clock.now, 6)
        self.https = ["busy"]
        self.clock = Clock()
        code, out, err = self.run_cli(FakeSSH([READY]), "private", "on", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["message"], pond_private_cli.BUSY_LATE)
        self.assertGreaterEqual(self.clock.now, 180)
        self.assertLess(self.clock.now, 190)

    def test_install_private_refuses_telegram(self):
        fake = FakeSSH([READY], installed=False, url=None)
        code, out, err = self.run_cli(fake, "install", SSH_TARGET, "--private", "--telegram-owner-id", "1")
        self.assertEqual(code, 2)
        self.assertIn("Turn on Telegram after the private address is set", err)
        self.assertEqual(fake.calls, [])

    def test_default_name_with_pond_alias(self):
        pond_install.bind_config(self.path, "pond", "~/pond", OLD_URL, IDENTITY)
        fake = FakeSSH([READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(fake.sent("private-enable")[0]["name"], "pond")

    def test_install_private_refuses_options_without_private(self):
        for extra in (("--name", "pond"), ("--no-tag",), ("--auth-key-keychain", "Hook Pond Tailscale")):
            with self.subTest(extra=extra):
                fake = FakeSSH([READY], installed=False, url=None)
                code, out, err = self.run_cli(fake, "install", SSH_TARGET, "--url", OLD_URL, *extra)
                self.assertEqual(code, 2)
                self.assertEqual(fake.calls, [])

    # Task 2.5: the check from the Pond's server

    def test_server_check_commits_when_this_mac_has_no_route(self):
        self.manage(None)
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([READY], url=None, server=["ok"])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        lines = self.lines(out)
        https = [line for line in lines if line.get("step") == "https"][-1]
        self.assertEqual(https, {"v": 1, "step": "https", "state": "done", "problem": None,
                                 "message": pond_private.MSG_HTTPS_SERVER, "address": ORIGIN})
        self.assertEqual(set(lines[-1]), {"v", "result", "message", "address"})
        self.assertEqual([p["origin"] for p in fake.sent("private-https-check")], [ORIGIN])
        self.assertEqual(fake.sent("private-commit")[0]["origin"], ORIGIN)
        self.assertEqual(self.config()["mailboxURL"], ORIGIN)
        self.assertEqual(self.server_calls, [ORIGIN])

    def test_install_private_checked_from_the_server_prints_the_invite(self):
        self.path.write_text('{"source":"local"}')
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([NEEDS_LOGIN, READY], installed=False, url=None, server=["ok"])
        code, out, err = self.run_cli(fake, "install", SSH_TARGET, "--private", stdout=Terminal())
        self.assertEqual((code, err), (0, ""))
        self.assertIn(pond_private.MSG_HTTPS_SERVER, out.splitlines())
        self.assertNotIn(pond_private.MSG_HTTPS_DONE, out)
        actions = [a for a in fake.actions() if a not in ("private-status", "private-forget-key")]
        self.assertEqual(actions, ["preflight", "install", "private-enable", "private-https-check",
                                   "private-commit", "status", "invite"])
        self.assertEqual(self.routed, [])  # this Mac has no route: the server's check stands
        link = [line for line in out.splitlines() if line.startswith("hook://join")][0]
        from urllib.parse import parse_qs, urlsplit
        self.assertEqual(parse_qs(urlsplit(link).query)["pond"], [ORIGIN])
        self.assertEqual(self.config()["mailboxURL"], ORIGIN)
        self.assertEqual(self.receipt(), {"installation": IDENTITY, "url": ORIGIN})

    def test_server_cert_pending_then_ok_within_the_window(self):
        self.manage()
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([READY], server=["cert-pending", "busy", "unreachable", "ok"])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--use-for-invites")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.clock.now, 9)
        self.assertEqual(len(fake.sent("private-https-check")), 4)
        self.assertEqual(len(fake.sent("private-commit")), 1)

    def test_server_unreachable_for_three_minutes_fails(self):
        self.manage()
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([READY], server=["unreachable"])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--use-for-invites")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1]["message"], pond_private_cli.BUSY_LATE)
        self.assertGreaterEqual(self.clock.now, 180)
        self.assertLess(self.clock.now, 190)
        self.assertNotIn("private-commit", fake.actions())

    def test_server_check_missing_tools_is_no_route(self):
        self.manage(None)
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([READY], url=None, server=["no-route"])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 3)
        self.assertEqual(self.lines(out)[-1]["message"], pond_private.MSG_NO_ROUTE)
        self.assertNotIn("private-commit", fake.actions())

    def test_server_check_refusal_fails_with_the_hosts_message(self):
        self.manage(None)
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([READY], url=None, server=None)  # turned off between polls
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(self.lines(out)[-1], {"v": 1, "result": "failed", "message": "The private connection is off"})
        self.assertIn("The private connection is off", err)
        self.assertNotIn("private-commit", fake.actions())

    def test_ssh_drop_during_the_server_check_is_retried(self):
        self.manage(None)
        self.https = ["no-route"]
        self.real_server = True
        fake = FakeSSH([READY], url=None, server=["ssh-down", "ok"])
        code, out, err = self.run_cli(fake, "private", "on", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.clock.now, 3)
        self.assertEqual(len(fake.sent("private-commit")), 1)

    def test_status_on_the_key_path_shows_waiting(self):
        self.manage()
        fake = FakeSSH([NEEDS_LOGIN], key=True)
        code, out, err = self.run_cli(fake, "private", "status")
        self.assertEqual(code, 3)
        self.assertEqual(out.splitlines()[0], "sign-in: current. " + pond_private.MSG_STARTING)
        self.assertNotIn(pond_private.MSG_LOGIN, out)
        fake = FakeSSH([NEEDS_LOGIN])
        code, out, err = self.run_cli(fake, "private", "status")
        self.assertEqual(out.splitlines()[0], "sign-in: current. " + pond_private.MSG_LOGIN)

    def test_rerun_with_the_requested_name_after_tailscale_renamed_it(self):
        self.manage()
        renamed = "pond-1.tailnet-name.ts.net"
        fake = FakeSSH([snap("Running", domain=renamed)])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--name", "pond", "--use-for-invites")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(fake.sent("private-enable")[0]["name"], "pond")
        self.assertEqual(fake.sent("private-commit")[0]["origin"], "https://" + renamed)
        self.assertEqual(self.lines(out)[-1]["address"], "https://" + renamed)

    def test_key_path_shows_waiting_not_the_browser_line(self):
        self.manage()
        self.tty = Terminal()
        fake = FakeSSH([NEEDS_LOGIN, NEEDS_LOGIN, READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", "--auth-key-keychain", "Hook Pond Tailscale",
                                      stdout=self.pipe_out())
        self.assertEqual((code, err), (0, ""))
        first = self.lines(out)[0]
        self.assertEqual((first["step"], first["state"], first["problem"], first["message"]),
                         ("sign-in", "current", None, pond_private.MSG_STARTING))
        self.assertNotIn(LOGIN, out + err + self.tty.getvalue())
        self.assertNotIn("loginURL", out)
        self.assertNotIn(pond_private.MSG_LOGIN, out)
        fake = FakeSSH([NEEDS_LOGIN, READY])
        code, out, err = self.run_cli(fake, "private", "on", "--auth-key-keychain", "Hook Pond Tailscale",
                                      stdout=Terminal())
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], pond_private.MSG_STARTING)
        self.assertNotIn(LOGIN, out + self.tty.getvalue())
        self.assertNotIn(pond_private.MSG_LOGIN, out)
        # A key file left by an earlier run: the host says a key is in use.
        fake = FakeSSH([NEEDS_LOGIN, READY], key=True)
        code, out, err = self.run_cli(fake, "private", "on", "--json", stdout=self.pipe_out())
        self.assertEqual(code, 0)
        self.assertEqual(self.lines(out)[0]["message"], pond_private.MSG_STARTING)
        self.assertNotIn(LOGIN, out)
        # Without a key the browser line and the link stay.
        fake = FakeSSH([NEEDS_LOGIN, READY])
        code, out, err = self.run_cli(fake, "private", "on", "--json", stdout=self.pipe_out())
        self.assertEqual(code, 0)
        self.assertEqual((self.lines(out)[0]["problem"], self.lines(out)[0]["loginURL"]), ("login", LOGIN))


def contextlib_closing(stream):
    import contextlib
    return contextlib.nullcontext(stream)


class HttpsCheck(unittest.TestCase):
    def check(self, outcome):
        import ssl
        import urllib.error

        class Reply(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        class Opener:
            def __init__(self):
                self.urls = []

            def open(self, url, timeout=None):
                self.urls.append(url)
                if isinstance(outcome, BaseException):
                    raise outcome
                return Reply(json.dumps(outcome).encode())

        opener = Opener()
        with patch.object(pond_private_cli.urllib.request, "build_opener", return_value=opener) as build:
            result = pond_private_cli.local_https_check(ORIGIN, IDENTITY)
        self.assertEqual(opener.urls, [ORIGIN + "/health"])
        self.assertIsInstance(build.call_args.args[0], pond_host.NoRedirect)
        return result

    def test_classification(self):
        import socket
        import ssl
        import urllib.error
        self.assertEqual(self.check({"ok": True, "installation": IDENTITY}), "ok")
        self.assertEqual(self.check({"ok": True, "installation": "e" * 32}), "failed")
        self.assertEqual(self.check({"ok": False, "installation": IDENTITY}), "failed")
        # Only a name that does not resolve means this Mac has no route to the tailnet.
        self.assertEqual(self.check(urllib.error.URLError(socket.gaierror(8, "nodename nor servname"))), "no-route")
        self.assertEqual(self.check(socket.gaierror(8, "nodename nor servname")), "no-route")
        # The name resolved: the node is starting, fetching its certificate or recreated.
        for error in (urllib.error.URLError(ConnectionRefusedError(61, "refused")), ConnectionRefusedError(61, "x"),
                      socket.timeout("timed out"), urllib.error.URLError(socket.timeout("handshake timed out")),
                      ConnectionResetError(54, "reset"), urllib.error.URLError(ConnectionResetError(54, "reset"))):
            with self.subTest(error=error):
                self.assertEqual(self.check(error), "unreachable")
        self.assertEqual(self.check(urllib.error.URLError(ssl.SSLCertVerificationError(1, "verify failed"))),
                         "cert-pending")
        self.assertEqual(self.check(ssl.SSLError(1, "handshake")), "cert-pending")
        self.assertEqual(self.check(urllib.error.HTTPError(ORIGIN + "/health", 302, "Found", {}, None)), "failed")
        self.assertEqual(self.check(urllib.error.HTTPError(ORIGIN + "/health", 404, "Not Found", {}, None)), "failed")
        self.assertEqual(self.check(urllib.error.HTTPError(ORIGIN + "/health", 502, "Bad Gateway", {}, None)), "busy")
        import http.client
        self.assertEqual(self.check(http.client.BadStatusLine("x")), "failed")

    def test_server_check_maps_the_hosts_answer(self):
        calls = []

        def remote(reply):
            def call(action, **data):
                calls.append((action, data))
                if isinstance(reply, Exception):
                    raise reply
                return reply
            return call

        for value in ("ok", "cert-pending", "busy", "unreachable", "failed", "no-route"):
            with self.subTest(value=value):
                self.assertEqual(pond_private_cli.server_https_check(remote({"https": value}), ORIGIN, IDENTITY), value)
        for reply in ({"https": "weird"}, {}, None, {"https": None}):
            with self.subTest(reply=reply):
                self.assertEqual(pond_private_cli.server_https_check(remote(reply), ORIGIN, IDENTITY), "failed")
        # A host refusal (an older host, no private section, another name) means no check ran.
        # SSH transport errors are transient; a host refusal is reported as it is.
        for error in (pond_ssh.TransportError("SSH did not complete. Check the host, then run pond status"),
                      pond_ssh.TransportError("The SSH host returned an unreadable reply")):
            with self.subTest(error=error):
                self.assertEqual(pond_private_cli.server_https_check(remote(error), ORIGIN, IDENTITY), "unreachable")
        with self.assertRaisesRegex(ValueError, "The private connection is off"):
            pond_private_cli.server_https_check(remote(ValueError("The private connection is off")), ORIGIN, IDENTITY)
        self.assertEqual(calls[0], ("private-https-check", {"origin": ORIGIN}))

    def test_ssh_transport_errors_have_their_own_type(self):
        def run(returncode=0, stdout='{"result": {}}', error=None):
            with patch("pond_ssh.subprocess.run") as fake:
                fake.return_value = SimpleNamespace(returncode=returncode, stdout=stdout, stderr="")
                if error:
                    fake.side_effect = error
                return pond_ssh.request("operator@pond.example", {"action": "private-status"})
        for kw in ({"returncode": 255}, {"stdout": "not json"}, {"error": OSError("x")},
                   {"error": subprocess.TimeoutExpired("ssh", 1)}):
            with self.subTest(kw=kw), self.assertRaises(pond_ssh.TransportError):
                run(**kw)
        with self.assertRaises(ValueError) as caught:
            run(stdout='{"error": "The private connection is off"}')
        self.assertNotIsInstance(caught.exception, pond_ssh.TransportError)


def health_reply(code, body, chunked=False):
    """What the in-container script prints: a marker line, then the raw HTTP response."""
    data = json.dumps(body).encode()
    reason = {200: b"OK", 204: b"No Content", 302: b"Found", 404: b"Not Found", 502: b"Bad Gateway",
              503: b"Service Unavailable"}[code]
    head = b"HTTP/1.1 %d %s\r\nContent-Type: application/json\r\n" % (code, reason)
    if chunked:
        half = len(data) // 2
        payload = b"".join(b"%x\r\n%s\r\n" % (len(part), part) for part in (data[:half], data[half:])) + b"0\r\n\r\n"
        return b"response\n" + head + b"Transfer-Encoding: chunked\r\n\r\n" + payload
    return b"response\n" + head + b"Content-Length: %d\r\n\r\n" % len(data) + data


import re


class HttpsScript(unittest.TestCase):
    """The in-container script under /bin/sh with fake nc, ssl_client, timeout, usleep and tailscale."""

    FAKES = {
        "nc": r'''#!/bin/sh
if [ "$1" = "-l" ]; then echo "listen $*" >>"$LOG"; exit 0; fi
host=$1; port=$2; shift 3
echo "connect $host $port $*" >>"$LOG"
exec "$@" </dev/null
''',
        "ssl_client": r'''#!/bin/sh
echo "ssl_client $*" >>"$LOG"
cat >"$LOG.req"
case "$MODE" in
  ok) printf 'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}' ;;
  tls) echo "SSL error: certificate verify failed" >&2; exit 1 ;;
  alert) echo "tlsv1 alert internal error" >&2; exit 1 ;;
  none) echo "connection closed" >&2; exit 1 ;;
esac
''',
        "timeout": '#!/bin/sh\nshift\nexec "$@"\n',
        "usleep": "#!/bin/sh\nexit 0\n",
        "tailscale": "#!/bin/sh\nexit 0\n",
    }

    def run_script(self, mode, missing=()):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        for name, text in self.FAKES.items():
            if name in missing:
                continue
            (bin_dir / name).write_text(text)
            (bin_dir / name).chmod(0o755)
        log = root / "log"
        env = {"PATH": str(bin_dir) + ":/usr/bin:/bin", "LOG": str(log), "MODE": mode, "TMPDIR": str(root)}
        out = subprocess.run(["/bin/sh", "-c", pond_host.HTTPS_CHECK, "sh", DOMAIN], env=env,
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        return out, (log.read_text() if log.exists() else ""), root

    def test_right_name_returns_the_response(self):
        out, log, root = self.run_script("ok")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout, b"response\nHTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}")
        self.assertIn("ssl_client -s 3 -n " + DOMAIN, log)
        self.assertRegex(log, r"listen -l -p [0-9]+ -e tailscale nc " + DOMAIN.replace(".", r"\.") + " 443")
        # The fake nc logs what follows -e: the inner sh gets the domain and folder as arguments.
        inner = re.search(r"connect 127\.0\.0\.1 [0-9]+ sh -c (.*) sh (\S+) (\S+)\n", log)
        self.assertIsNotNone(inner, log)
        self.assertNotIn(DOMAIN, inner.group(1))
        self.assertEqual(inner.group(2), DOMAIN)
        request = Path(str(root / "log") + ".req").read_bytes()
        self.assertEqual(request, b"GET /health HTTP/1.1\r\nHost: " + DOMAIN.encode() + b"\r\nConnection: close\r\n\r\n")
        self.assertFalse(Path(inner.group(3)).exists())  # the trap removed the temporary folder

    def test_tls_errors_and_no_answer(self):
        for mode, marker in (("tls", b"tls\n"), ("alert", b"tls\n"), ("none", b"none\n")):
            with self.subTest(mode=mode):
                out, log, _ = self.run_script(mode)
                self.assertEqual((out.returncode, out.stdout), (0, marker), out.stderr)
                folder = re.search(r" sh \S+ (\S+)\n", log).group(1)
                self.assertFalse(Path(folder).exists())

    def test_missing_tools_exit_127(self):
        for tool in ("ssl_client", "usleep", "tailscale"):  # macOS has its own nc and timeout
            with self.subTest(tool=tool):
                out, log, _ = self.run_script("ok", missing=(tool,))
                self.assertEqual((out.returncode, out.stdout, log), (127, b"", ""))

    def test_reply_parsing(self):
        ok = {"ok": True, "installation": IDENTITY}
        self.assertEqual(pond_host.https_result(0, health_reply(200, ok), IDENTITY), "ok")
        self.assertEqual(pond_host.https_result(0, health_reply(200, dict(ok, fenced=True)), IDENTITY, True), "ok")
        self.assertEqual(pond_host.https_result(0, health_reply(200, ok), IDENTITY, True), "failed")
        self.assertEqual(pond_host.https_result(0, b"response\nHTTP/1.1 200 OK\r\n\r\n\xff\xfe", IDENTITY), "failed")
        self.assertEqual(pond_host.https_result(0, b"response\n", IDENTITY), "unreachable")


class Keychain(unittest.TestCase):
    def test_reads_the_named_item_for_this_user_and_never_echoes_it(self):
        with patch("pond_private_cli.subprocess.run") as run, patch("pond_private_cli.getpass.getuser",
                                                                     return_value="tester"):
            run.return_value.stdout = FAKE_KEY + "\n"
            self.assertEqual(pond_private_cli.read_keychain("Hook Pond Tailscale"), FAKE_KEY)
            argv = run.call_args.args[0]
            self.assertEqual(argv, ["/usr/bin/security", "find-generic-password", "-a", "tester",
                                    "-s", "Hook Pond Tailscale", "-w"])
            run.return_value.stdout = "bad key with spaces " + FAKE_KEY
            with self.assertRaises(ValueError) as caught:
                pond_private_cli.read_keychain("Hook Pond Tailscale")
            self.assertNotIn(FAKE_KEY, str(caught.exception))
            run.side_effect = subprocess.CalledProcessError(44, argv)
            with self.assertRaises(ValueError) as caught:
                pond_private_cli.read_keychain("Hook Pond Tailscale")
            self.assertIsNone(caught.exception.__cause__)


if __name__ == "__main__":
    unittest.main()
