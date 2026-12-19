"""Pure helpers for `hook pond private`: names, status summary, steps, progress lines.

Stdlib only and free of other clients/ modules: this file also runs on the
Pond's SSH host. Synthetic examples only (pond.tailnet-name.ts.net).
"""
from __future__ import annotations

import json
import re
from urllib.parse import urlsplit
from dataclasses import dataclass, field
from typing import List, Optional

TAILSCALE_IMAGE = (
    "tailscale/tailscale:v1.106.5"
    "@sha256:9119cc18a8d35d208f30dab95072c4311516c05f2419bc58b6f380008d10b387"
)

DEFAULT_NAME = "pond"
NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,30}$")
NAME_FORMAT_ERROR = "Use 2 to 31 lowercase letters, digits or hyphens, starting with a letter"
NAME_NEUTRAL_ERROR = "Pick a neutral name: it will be public in certificate logs"

STEP_NAMES = ("sign-in", "approve", "https")
STATES = ("waiting", "current", "done", "problem")
PROBLEMS = (
    "login", "tag-refused", "key-rejected", "approval", "https-off",
    "cert-pending", "no-route", "funnel-on", "timeout",
)
RESULTS = ("ready", "waiting", "failed")
HTTPS_VALUES = ("unchecked", "pending", "ok", "no-route", "failed")

MSG_LOGIN = "Finish signing in in your browser. Hook waits here."
MSG_TAG_REFUSED = "Your tailnet refused tag:pond. Add it in Access controls, or continue without the tag."
MSG_KEY_REJECTED = "Tailscale rejected the auth key. Make a new one-use key and store it again."
MSG_STARTING = "Waiting for the Pond to join your tailnet."
MSG_APPROVE_DONE = "Your tailnet admitted the Pond."
MSG_HTTPS_OFF = "Turn on HTTPS Certificates in the admin console’s DNS page."
MSG_CERT_PENDING = "Waiting for Tailscale to issue the certificate."
MSG_NO_ROUTE = "Set up, not yet checked from this Mac."
MSG_FUNNEL_ON = "Funnel is on for the Pond. Turn it off in the admin console."
MSG_HTTPS_DONE = "The certificate checks out and the Pond answers."
MSG_HTTPS_SERVER = "Checked from the Pond's server; this Mac is not on the tailnet."
MSG_TIMEOUT = "Hook stopped waiting. Check Again when the step above is done."


@dataclass(frozen=True)
class Summary:
    backend: str
    login_url: Optional[str] = field(repr=False)
    online: bool
    tagged: bool
    cert_domain: Optional[str]
    funnel_off: bool
    auth_error: Optional[str]  # "tag-refused", "key-rejected" or None
    name: Optional[str]  # first label of cert_domain, else Self.HostName


@dataclass(frozen=True)
class Step:
    step: str
    state: str
    problem: Optional[str]
    message: str


LOGIN_HOST = "login.tailscale.com"
MSG_BAD_LINK = "Tailscale returned an unexpected sign-in link; open the admin console instead."


def safe_login_url(value: object) -> Optional[str]:
    """The login URL from the host, or None unless it is a plain https://login.tailscale.com/... link."""
    if not isinstance(value, str) or not value or len(value) > 2048:
        return None
    if not all(33 <= ord(ch) <= 126 for ch in value):  # no control characters, spaces or non-ASCII
        return None
    try:
        parts = urlsplit(value)
    except ValueError:
        return None
    # Exact netloc: no userinfo, no port, no other host.
    if parts.scheme != "https" or parts.netloc != LOGIN_HOST or not parts.path.startswith("/"):
        return None
    return value


def validate_name(name: str, forbidden: List[str]) -> str:
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        raise ValueError(NAME_FORMAT_ERROR)
    # "pond" is the neutral default: an SSH alias or hostname label "pond" leaks nothing.
    if any(label and label != DEFAULT_NAME and label in name for label in forbidden):
        raise ValueError(NAME_NEUTRAL_ERROR)
    return name


def forbidden_labels(ssh_target: str, local_hostname: str) -> List[str]:
    user, _, host = ssh_target.rpartition("@")
    parts = [user] if user else []
    parts += re.split(r"[.-]", host)
    parts += re.split(r"[.-]", local_hostname)
    out: List[str] = []
    for part in parts:
        label = part.lower()
        if len(label) >= 3 and label not in out:
            out.append(label)
    return out


def _auth_error(health: object) -> Optional[str]:
    """Classify the status Health list. Never returns the raw message."""
    if not isinstance(health, list):
        return None
    for message in health:
        if not isinstance(message, str):
            continue
        text = message.lower()
        if re.search(r"tag:|\btags?\b", text) and any(w in text for w in ("not permitted", "invalid", "not allowed")):
            return "tag-refused"
        if ("auth key" in text or "authkey" in text) and any(
            w in text for w in ("invalid", "expired", "not valid", "rejected")
        ):
            return "key-rejected"
    return None


def summarize(status: dict, serve: dict) -> Summary:
    me = status.get("Self") or {}
    domains = status.get("CertDomains") or []
    cert_domain = domains[0] if domains else None
    funnel = (serve or {}).get("AllowFunnel") or {}
    funnel_off = not any(funnel.values()) if isinstance(funnel, dict) else not funnel
    host = me.get("HostName") or None
    name = cert_domain.split(".")[0] if cert_domain else host
    return Summary(
        backend=str(status.get("BackendState") or ""),
        login_url=status.get("AuthURL") or None,
        online=bool(me.get("Online")),
        tagged="tag:pond" in (me.get("Tags") or []),
        cert_domain=cert_domain,
        funnel_off=funnel_off,
        auth_error=_auth_error(status.get("Health")),
        name=name,
    )


def steps(summary: Summary, https: str, key: bool = False, verified: Optional[str] = None) -> List[Step]:
    """key: an auth key signs the node in, so NeedsLogin is only a moment before it is used.
    verified: "server" when the check ran from the Pond's server, not this Mac."""
    if https not in HTTPS_VALUES:
        raise ValueError("unknown https value: %r" % (https,))
    name = summary.name or "pond"
    backend = summary.backend
    running = backend == "Running"
    signed_in = running or backend == "NeedsMachineAuth"

    if signed_in:
        sign = Step("sign-in", "done", None, "The Pond is in your tailnet as “%s”." % name)
    elif summary.auth_error == "tag-refused":
        sign = Step("sign-in", "problem", "tag-refused", MSG_TAG_REFUSED)
    elif summary.auth_error == "key-rejected":
        sign = Step("sign-in", "problem", "key-rejected", MSG_KEY_REJECTED)
    elif backend == "NeedsLogin" and key:
        sign = Step("sign-in", "current", None, MSG_STARTING)
    elif backend == "NeedsLogin":
        sign = Step("sign-in", "current", "login", MSG_LOGIN)
    else:
        sign = Step("sign-in", "current", None, MSG_STARTING)

    if running:
        approve = Step("approve", "done", None, MSG_APPROVE_DONE)
    elif backend == "NeedsMachineAuth":
        approve = Step("approve", "current", "approval", "Approve “%s” in the Tailscale admin console." % name)
    else:
        approve = Step("approve", "waiting", None, "")

    if not running:
        https_step = Step("https", "waiting", None, "")
    elif not summary.cert_domain:
        https_step = Step("https", "problem", "https-off", MSG_HTTPS_OFF)
    elif not summary.funnel_off:
        https_step = Step("https", "problem", "funnel-on", MSG_FUNNEL_ON)
    elif https == "ok":
        https_step = Step("https", "done", None, MSG_HTTPS_SERVER if verified == "server" else MSG_HTTPS_DONE)
    elif https == "pending":
        https_step = Step("https", "current", "cert-pending", MSG_CERT_PENDING)
    elif https == "no-route":
        https_step = Step("https", "current", "no-route", MSG_NO_ROUTE)
    elif https == "failed":
        https_step = Step("https", "problem", "timeout", MSG_TIMEOUT)
    else:  # unchecked
        https_step = Step("https", "current", None, MSG_CERT_PENDING)
    return [sign, approve, https_step]


def _dump(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(", ", ": "))


def progress_line(step: Step, login_url: Optional[str] = None, address: Optional[str] = None) -> str:
    if step.step not in STEP_NAMES:
        raise ValueError("unknown step: %r" % (step.step,))
    if step.state not in STATES:
        raise ValueError("unknown state: %r" % (step.state,))
    if step.problem is not None and step.problem not in PROBLEMS:
        raise ValueError("unknown problem: %r" % (step.problem,))
    obj = {"v": 1, "step": step.step, "state": step.state, "problem": step.problem, "message": step.message}
    if step.problem == "login" and login_url:
        obj["loginURL"] = login_url
    if step.step == "https" and step.state == "done" and address:
        obj["address"] = address
    return _dump(obj)


def result_line(result: str, message: str, address: Optional[str] = None) -> str:
    if result not in RESULTS:
        raise ValueError("unknown result: %r" % (result,))
    obj = {"v": 1, "result": result, "message": message}
    if address:
        obj["address"] = address
    return _dump(obj)
