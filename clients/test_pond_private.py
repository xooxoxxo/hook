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


if __name__ == "__main__":
    unittest.main()
