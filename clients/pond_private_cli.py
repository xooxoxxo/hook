"""`hook pond private on|status|off`, and the private half of `hook pond install --private`.

The steps come from pond_private; the host actions from pond_host over pond_ssh.
Secrets: the auth key goes only into the SSH stdin JSON, the login URL only to a
terminal or, with --json, to the `login` step line on stdout when stdout is a terminal,
pipe or socket (the Mac app's pipe), never when it is a file.
"""
from __future__ import annotations

import dataclasses
import getpass
import http.client
import json
import os
import re
import socket
import ssl
import stat
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from typing import Callable, List, Optional, Tuple

import pond_host
import pond_install
import pond_private
import pond_ssh

POLL_SECONDS = 3
CERT_SECONDS = 180
DEFAULT_WAIT = 900
DEFAULT_TAGS = "--advertise-tags=tag:pond"
AUTHKEY = re.compile(r"[A-Za-z0-9_-]{8,256}")

NEED_MANAGED = "Private connections need a Pond installed by Hook"
NO_TERMINAL = "A controlling terminal is required to show the sign-in link"
KEYCHAIN_FAILED = "Could not read the auth key from that Keychain item"
KEYCHAIN_FORMAT = "The Keychain item does not hold a Tailscale auth key"
OFF = "Removed the Pond's Tailscale service, its folder and its state volume."
WRONG_POND = "The private address answered, but not as this Pond."
BAD_NAME = "Tailscale reported a name that is not a tailnet address."
TAILNET_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
BUSY_LATE = "The private address did not answer within 3 minutes. Check Again later."
CERT_LATE = "Tailscale did not issue the certificate within 3 minutes. Check Again later."

# Injectable for tests.
sleep = time.sleep
clock = time.monotonic


def local_hostname() -> str:
    return socket.gethostname()


def open_terminal():
    return open("/dev/tty", "w", encoding="utf-8")


def read_keychain(service: str) -> str:
    """The auth key from the login Keychain. Never echoed, never in an error message."""
    try:
        result = subprocess.run(["/usr/bin/security", "find-generic-password", "-a", getpass.getuser(),
                                 "-s", service, "-w"], capture_output=True, text=True, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError):
        raise ValueError(KEYCHAIN_FAILED) from None
    key = result.stdout.strip()
    if not AUTHKEY.fullmatch(key):
        raise ValueError(KEYCHAIN_FORMAT)
    return key


def local_https_check(origin: str, installation: str) -> str:
    """GET <origin>/health from this Mac: system trust, no redirects.

    ok, no-route (the name does not resolve), cert-pending, busy (5xx), unreachable (the
    name resolved but the connection timed out, was refused or reset) or failed.
    """
    opener = urllib.request.build_opener(pond_host.NoRedirect())
    try:
        with opener.open(origin + "/health", timeout=8) as reply:
            result = json.loads(reply.read(16384))
    except urllib.error.HTTPError as exc:
        # 5xx: Serve answers while the Pond restarts. Anything else (a redirect, 4xx): not this Pond.
        return "busy" if 500 <= exc.code <= 599 else "failed"
    except urllib.error.URLError as exc:
        # Python 3.9 wraps a TLS handshake timeout as URLError(reason=socket.timeout).
        return connection_error(exc.reason)
    except (OSError, socket.timeout) as exc:
        return connection_error(exc)
    except (ValueError, http.client.HTTPException):
        return "failed"
    if (isinstance(result, dict) and result.get("ok") is True and result.get("installation") == installation
            and not result.get("fenced")):
        return "ok"
    return "failed"


def connection_error(reason: object) -> str:
    if isinstance(reason, socket.gaierror):
        return "no-route"
    if isinstance(reason, ssl.SSLError):
        return "cert-pending"
    # A timeout, a refused or reset connection, or any other socket error after the name
    # resolved: the Mac has a route; the node is starting, fetching a certificate or recreated.
    return "unreachable"


SERVER_RESULTS = ("ok", "cert-pending", "busy", "unreachable", "failed", "no-route")


def server_https_check(remote: Callable, origin: str, installation: str) -> str:
    """The check from inside the Pond's Tailscale container, for a Mac with no route.

    The host verifies the certificate chain and name with the container's ssl_client and
    compares the installation itself; only the classification comes back. no-route comes
    only from the host (the image lacks the tools). An SSH drop is transient: unreachable.
    A host refusal (the private connection was turned off) propagates with its message.
    """
    try:
        reply = remote("private-https-check", origin=origin)
    except pond_ssh.TransportError:
        return "unreachable"
    value = reply.get("https") if isinstance(reply, dict) else None
    return value if value in SERVER_RESULTS else "failed"


class Pond:
    """A managed Pond as this Mac knows it. `url` is None for a private-only Pond before commit."""

    def __init__(self, host: str, folder: str, url: Optional[str], installation: str):
        self.host, self.folder, self.url, self.installation = host, folder, url, installation

    def remote(self, action: str, **data):
        return pond_ssh.request(self.host, dict(action=action, folder=self.folder, url=self.url,
                                                installation=self.installation, **data))


class Outcome:
    def __init__(self, code: int, result: str, message: str, address: Optional[str] = None,
                 verified: Optional[str] = None):
        self.code, self.result, self.message, self.address, self.verified = code, result, message, address, verified

    def line(self) -> str:
        return pond_private.result_line(self.result, self.message, self.address)


def managed(path) -> Pond:
    """The Pond from this Mac's config and receipt. A private-only Pond has no mailboxURL."""
    try:
        config = pond_install.configuration(path) if path.exists() else {}
        host, folder = config.get("pondSSHHost"), config.get("pondFolder")
        if not host or not folder:
            raise ValueError(NEED_MANAGED)
        host = pond_ssh.host_name(host)
        binding = pond_install.receipt(path, host, folder)
        if not binding.exists():
            raise ValueError(NEED_MANAGED)
        known = pond_host.read(binding)
        raw = config.get("mailboxURL")
        url = pond_install.origin(raw) if raw is not None else None
    except (ValueError, OSError, KeyError, pond_install.relay_client.ConfigMissing):
        raise pond_install.MissingConfig(NEED_MANAGED) from None
    if known["url"] != url:
        raise pond_install.MissingConfig("Saved management origin differs from the selected Pond")
    return Pond(host, folder, url, known["installation"])


def rebind(path, pond: Pond) -> None:
    """The same installation got another address: rewrite the receipt's url and mailboxURL only.

    Unlike bind_config, this keeps the Mac's Pond credential (tokenFile, credentialRef,
    enrolledAgent) and its chosen source: the Pond and its admitted devices are unchanged.
    """
    settings = pond_install.configuration(path)  # trusted folder and file checks
    location = pond_install.receipt(path, pond.host, pond.folder)
    pond_install.relay_client.check_trusted_dir(location.parent)
    pond_install.relay_client.check_trusted_file(location)
    pond_host.save(location, {"installation": pond.installation, "url": pond.url})
    settings["mailboxURL"] = pond.url
    pond_host.save(path, settings)


def adopt_url(pond: Pond, reply: object) -> None:
    """Follow the host's url after a lost reply to private-commit or private-disable --confirm.

    Only those two transitions are accepted: no url -> the private origin, and the private
    origin -> no url. The caller rewrites the receipt when pond.url changed.
    """
    if not isinstance(reply, dict) or "url" not in reply or reply["url"] == pond.url:
        return
    new = reply["url"]
    try:
        if new is not None:
            if tailnet_origin(new) != new or pond.url is not None:
                raise ValueError
        else:
            if pond.url is None or tailnet_origin(pond.url) != pond.url:
                raise ValueError
    except ValueError:
        raise ValueError("Saved management origin differs from the selected Pond") from None
    pond.url = new


def parse_summary(reply: object) -> pond_private.Summary:
    """The host's summary; unknown fields are ignored, missing ones are an error."""
    data = reply.get("summary") if isinstance(reply, dict) else None
    names = {f.name for f in dataclasses.fields(pond_private.Summary)}
    if not isinstance(data, dict) or not names.issubset(data):
        raise ValueError("The Pond host returned an unreadable Tailscale status")
    return pond_private.Summary(**{key: data[key] for key in names})


def options(args, host: str) -> dict:
    """Validate the name and read the key before any SSH. Invalid input exits 2."""
    name = args.name or pond_private.DEFAULT_NAME
    try:
        pond_private.validate_name(name, pond_private.forbidden_labels(host, local_hostname()))
    except ValueError as exc:
        raise pond_install.MissingConfig(str(exc)) from None
    data = {"name": name, "extra_args": "" if args.no_tag else DEFAULT_TAGS}
    if args.auth_key_keychain:
        data["authkey"] = read_keychain(args.auth_key_keychain)
    return data


def tailnet_origin(value: object) -> str:
    """A canonical https://<name>.<tailnet>.ts.net origin, or ValueError (the host's TAILNET_ORIGIN rule)."""
    try:
        if not isinstance(value, str) or value != value.lower():
            raise ValueError(BAD_NAME)  # the canonical form must not hide another spelling
        canonical = pond_install.origin(value)
    except ValueError:
        raise ValueError(BAD_NAME) from None
    parts = urlsplit(canonical)
    host = parts.hostname or ""
    labels = host.split(".")
    if (parts.scheme != "https" or parts.username is not None or parts.password is not None
            or parts.port is not None or parts.path or parts.query or parts.fragment
            or parts.netloc != host or labels[-2:] != ["ts", "net"] or len(labels) < 4
            or not all(TAILNET_LABEL.fullmatch(label) for label in labels)):
        raise ValueError(BAD_NAME)
    return canonical


def cert_origin(summary: pond_private.Summary) -> Optional[str]:
    """The private origin from the node's CertDomains; ValueError if the host sent something else."""
    if not summary.cert_domain:
        return None
    if not isinstance(summary.cert_domain, str):
        raise ValueError(BAD_NAME)
    return tailnet_origin("https://" + summary.cert_domain)


def reaches_app(out) -> bool:
    """True when stdout is a terminal, a pipe or a socket: the Mac app reads --json from a pipe.

    A regular file (on --json > setup.log) or a stream without a real descriptor is stored
    output, so the login URL must not go there.
    """
    try:
        if out.isatty():
            return True
        mode = os.fstat(out.fileno()).st_mode
    except (OSError, ValueError, AttributeError):
        return False
    return stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode)


class Printer:
    """One line per change. --json: progress lines, with the login URL only into a terminal,
    pipe or socket. Else: messages, the login URL only to a terminal."""

    def __init__(self, out, json_mode: bool, show_login: bool = True, err=None):
        self.out, self.json, self.show_login, self.err = out, json_mode, show_login, err
        self.last = {}
        self.login = None
        self.pipe = json_mode and reaches_app(out)

    def steps(self, steps: List[pond_private.Step], summary: pond_private.Summary, address: Optional[str]):
        raw = summary.login_url if self.show_login else None
        login = pond_private.safe_login_url(raw)
        for step in steps:
            url = login if step.problem == "login" else None
            bad = step.problem == "login" and bool(raw) and login is None
            key = (step.state, step.problem, step.message, url, bad)
            if self.last.get(step.step) == key:
                continue
            self.last[step.step] = key
            if self.json:
                if bad:
                    step = dataclasses.replace(step, message=pond_private.MSG_BAD_LINK)
                self.write(pond_private.progress_line(step, login_url=url if self.pipe else None, address=address))
                if url and not self.pipe and url != self.login:
                    self.terminal(url, fallback=self.err)
                self.login = url or self.login
                continue
            if step.message:
                self.write(step.message)
            if bad:
                self.write(pond_private.MSG_BAD_LINK)
            if url and url != self.login:
                self.terminal(url)
            self.login = url or self.login

    def terminal(self, url: str, fallback=None) -> None:
        """The link to stdout when it is a terminal, else to /dev/tty, else a notice instead.

        In --json mode stdout holds only JSON lines, so the notice goes to `fallback` (stderr).
        """
        if fallback is None and self.out.isatty():
            self.write(url)
            return
        try:
            handle = open_terminal()
        except OSError:
            if fallback is not None:
                fallback.write("hook pond: %s\n" % NO_TERMINAL)
                fallback.flush()
            else:
                self.write(NO_TERMINAL)
            return
        with handle as tty:
            tty.write(url + "\n")
            tty.flush()

    def write(self, line: str) -> None:
        self.out.write(line + "\n")
        self.out.flush()

    def result(self, outcome: Outcome) -> None:
        self.write(outcome.line() if self.json else outcome.message)


def https_state(pond: Pond, summary: pond_private.Summary, origin: Optional[str],
                pending_since: Optional[float]) -> Tuple[str, Optional[str], Optional[float], Optional[str]]:
    """(https value for steps(), who verified it, when the transient wait started, late message).

    cert-pending, 5xx ("busy") and a resolved name that does not answer yet ("unreachable")
    share one 180 s window, then count as failed. Only a name that does not resolve is no-route.
    """
    if summary.backend != "Running" or not origin or not summary.funnel_off:
        return "unchecked", None, None, None
    verified = "local"
    result = local_https_check(origin, pond.installation)
    if result == "no-route":
        verified = "server"
        result = server_https_check(pond.remote, origin, pond.installation)
    if result in ("cert-pending", "busy", "unreachable"):
        start = clock() if pending_since is None else pending_since
        late = CERT_LATE if result == "cert-pending" else BUSY_LATE
        if clock() - start >= CERT_SECONDS:
            return "failed", None, start, late
        return "pending", None, start, late
    if result == "ok":
        return "ok", verified, None, None
    if result == "no-route":
        return "no-route", None, None, None
    return "failed", None, None, WRONG_POND


def bring_up(pond: Pond, data: dict, wait: int, printer: Printer, commit: str) -> Outcome:
    """private-enable, then poll private-status every 3 s until ready, stuck or out of time.

    commit: "never" (report the address only), "invites" (invites_only true) or "url" (the
    Pond's own address; only for a Pond whose url is None or already the private origin).
    """
    enabled = pond.remote("private-enable", **data)
    adopt_url(pond, enabled)
    # With an auth key (sent now, or a key file the host still holds) NeedsLogin only flashes
    # before tailscaled uses it: no browser line, no login link.
    key = "authkey" in data or (isinstance(enabled, dict) and enabled.get("key") is True)
    if pond.url is None:
        # The host has no address (also after a lost reply to private-disable --confirm).
        commit = "url"
    deadline = clock() + wait
    forgot = False
    pending_since = None
    while True:
        reply = pond.remote("private-status")
        adopt_url(pond, reply)
        summary = parse_summary(reply)
        if summary.backend in ("Running", "NeedsMachineAuth") and not forgot:
            # Once per run, as soon as the node is signed in (the one-use key is spent): the
            # host deletes the key file if there is one (idempotent otherwise).
            pond.remote("private-forget-key")
            forgot = True
        origin = cert_origin(summary)
        https, verified, pending_since, late = https_state(pond, summary, origin, pending_since)
        steps = pond_private.steps(summary, https, key=key, verified=verified)
        printer.steps(steps, summary, origin if https == "ok" else None)
        sign = steps[0]
        if sign.problem in ("tag-refused", "key-rejected"):
            if not forgot:
                # The key is useless now (refused tag) or must be replaced (rejected key).
                pond.remote("private-forget-key")
            return Outcome(1, "failed", sign.message)
        if https == "ok":
            return finish(pond, origin, commit, verified)
        if https == "no-route":
            return Outcome(3, "waiting", pond_private.MSG_NO_ROUTE)
        if https == "failed":
            return Outcome(1, "failed", late or WRONG_POND)
        if clock() >= deadline:
            return Outcome(3, "waiting", pond_private.MSG_TIMEOUT)
        sleep(POLL_SECONDS)


def finish(pond: Pond, origin: str, commit: str, verified: Optional[str]) -> Outcome:
    origin = tailnet_origin(origin)
    if pond.url == origin:
        return Outcome(0, "ready", "The Pond uses its private address " + origin, origin, verified)
    if commit == "url":
        if pond.url is not None:
            raise ValueError("The Pond already has another address. Use hook pond private on")
        pond.remote("private-commit", origin=origin, invites_only=False)
        pond.url = origin
        return Outcome(0, "ready", "The Pond now uses its private address " + origin, origin, verified)
    if commit == "invites":
        pond.remote("private-commit", origin=origin, invites_only=True)
        return Outcome(0, "ready", "New invites use the private address " + origin, origin, verified)
    return Outcome(0, "ready", "The private address works: " + origin, origin, verified)


def enable(args, path, out, err) -> int:
    pond = managed(path)
    data = options(args, pond.host)
    printer = Printer(out, args.json, err=err)
    commit = "url" if pond.url is None else ("invites" if args.use_for_invites else "never")
    before = pond.url
    try:
        outcome = bring_up(pond, data, args.wait, printer, commit)
    finally:
        if pond.url != before:
            rebind(path, pond)
    printer.result(outcome)
    return outcome.code


def show(args, path, out, err) -> int:
    pond = managed(path)
    printer = Printer(out, args.json, show_login=False, err=err)
    reply = pond.remote("private-status")
    before = pond.url
    adopt_url(pond, reply)
    if pond.url != before:
        rebind(path, pond)
    summary = parse_summary(reply)
    origin = cert_origin(summary)
    https, verified, _, late = https_state(pond, summary, origin, None)
    key = isinstance(reply, dict) and reply.get("key") is True
    steps = pond_private.steps(summary, https, key=key, verified=verified)
    if args.json:
        printer.steps(steps, summary, origin if https == "ok" else None)
    else:
        for step in steps:
            printer.write("%s: %s.%s" % (step.step, step.state, " " + step.message if step.message else ""))
    if https == "ok":
        outcome = Outcome(0, "ready", "The private address works: " + origin, origin, verified)
    elif https == "failed":
        outcome = Outcome(1, "failed", late or WRONG_POND)
    else:
        problem = next((s for s in steps if s.state in ("current", "problem")), None)
        outcome = Outcome(3, "waiting", problem.message if problem and problem.message else pond_private.MSG_STARTING)
    printer.result(outcome)
    return outcome.code


def disable(args, path, out, err) -> int:
    pond = managed(path)
    printer = Printer(out, args.json, err=err)
    result = pond.remote("private-disable", confirm=bool(args.confirm))
    before = pond.url
    adopt_url(pond, result)
    if pond.url != before:
        rebind(path, pond)
    printer.result(Outcome(0, "ready", OFF))
    return 0


def run(args, path, out, err) -> int:
    json_mode = getattr(args, "json", False)
    try:
        command = {"on": enable, "status": show, "off": disable}[args.private_action]
        return command(args, path, out, err)
    except (ValueError, OSError, KeyError, pond_install.relay_client.RelayError) as exc:
        code = 2 if isinstance(exc, (pond_install.MissingConfig, pond_install.relay_client.ConfigMissing)) else 1
        message = str(exc) if isinstance(exc, ValueError) else "The private connection command failed"
        return fail(out, err, json_mode, message, code)
    except KeyboardInterrupt:
        return fail(out, err, json_mode, "Stopped. Run the command again to continue", 130)
    except Exception:  # noqa: BLE001 - the Mac app needs a last line whatever went wrong
        return fail(out, err, json_mode, "The private connection command failed", 1)


def fail(out, err, json_mode: bool, message: str, code: int) -> int:
    err.write("hook pond: %s\n" % message)
    if json_mode:
        out.write(pond_private.result_line("failed", message) + "\n")
        out.flush()
    return code


def wait_seconds(value: str) -> int:
    number = int(value)
    if number < 0:
        raise ValueError(value)
    return number


def arguments(commands) -> None:
    private = commands.add_parser("private", help="a private HTTPS address for the Pond on your tailnet")
    actions = private.add_subparsers(dest="private_action", required=True)
    on = actions.add_parser("on", help="add the Pond to your tailnet and check its private address")
    on.add_argument("--name", default=pond_private.DEFAULT_NAME, help="the Pond's tailnet name (public in certificate logs)")
    on.add_argument("--auth-key-keychain", metavar="SERVICE", help="read a one-use auth key from this Keychain item")
    on.add_argument("--no-tag", action="store_true", help="join without tag:pond")
    on.add_argument("--use-for-invites", action="store_true", help="new invites carry the private address")
    on.add_argument("--json", action="store_true", help="one JSON progress object per line")
    on.add_argument("--wait", type=wait_seconds, default=DEFAULT_WAIT, metavar="SECONDS")
    status = actions.add_parser("status", help="show the private connection's steps")
    status.add_argument("--json", action="store_true")
    off = actions.add_parser("off", help="remove the Tailscale service and its state")
    off.add_argument("--confirm", action="store_true",
                     help="also when the Pond's address or new invites use the private one")
    off.add_argument("--json", action="store_true")


def install_arguments(new) -> None:
    new.add_argument("--private", action="store_true", help="give the Pond a private address on your tailnet")
    new.add_argument("--name", help="with --private: the Pond's tailnet name (default pond)")
    new.add_argument("--auth-key-keychain", metavar="SERVICE", help="with --private: a one-use auth key")
    new.add_argument("--no-tag", action="store_true", help="with --private: join without tag:pond")
