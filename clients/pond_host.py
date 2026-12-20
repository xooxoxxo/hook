"""Fixed host-side operations for a managed Pond. Runs on the Linux SSH target."""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
import shutil
import socket
import sys
import subprocess
import urllib.request
from pathlib import Path
import tempfile
import time
import uuid


# The identical template is published in the Pond repository as mailbox/compose.managed.json.
# The SSH entry point receives the packaged copy before dispatch.
COMPOSE_TEMPLATE = Path(__file__).with_name("pond-compose.json").read_text() if __name__ != "__main__" else ""
# The private connection's Compose fragment and Tailscale Serve config are published in the
# Pond repository as mailbox/compose.private.json and mailbox/serve.private.json (byte copies).
# The SSH entry point receives both packaged copies with the template.
PRIVATE_TEMPLATE = Path(__file__).with_name("pond-compose-private.json").read_text() if __name__ != "__main__" else ""
PRIVATE_SERVE = Path(__file__).with_name("pond-serve-private.json").read_text() if __name__ != "__main__" else ""


def atomic(path, contents):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(tmp, path)
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            tmp.unlink(missing_ok=True)


def save(path, record):
    atomic(path, (json.dumps(record, sort_keys=True) + "\n").encode())


def read(path):
    return json.loads(path.read_bytes())


@contextlib.contextmanager
def lock(folder):
    with os.fdopen(os.open(folder / "manage.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("A management operation is already running") from None
        yield


def phase(folder, journal, name):
    journal["phase"] = name
    save(folder / "operation.json", journal)


def open_committed(folder, runtime, journal):
    state = journal["next"]
    save(folder / "state.json", state)
    runtime.serve(state["current"], fenced=False)
    runtime.verify(state, state["current"], fenced=False)
    phase(folder, journal, "completed")
    return journal


def recover(folder, runtime, journal):
    """After a host restart never undo an intent that could have admitted new writes."""
    if journal["phase"] == "opening":
        return open_committed(folder, runtime, journal)
    source = journal["source"]
    current = source["current"]
    if journal["phase"] != "prepared":
        phase(folder, journal, "recovering")
        runtime.stop()
        runtime.serve(current, fenced=True)
        info = runtime.verify(source, current, fenced=True)
        if "snapshot" in journal and info != journal["snapshot"]:
            raise ValueError("Original volume differs from its verified snapshot; recovery remains fenced")
        journal["next"] = source
        phase(folder, journal, "opening")
        open_committed(folder, runtime, journal)
    phase(folder, journal, "restored")
    return journal


def operate(folder, runtime, kind, target):
    with lock(folder):
        return operate_locked(folder, runtime, kind, target)


def operate_locked(folder, runtime, kind, target):
    path = folder / "operation.json"
    if path.exists():
        unfinished = read(path)
        if unfinished["phase"] not in ("completed", "restored"):
            return recover(folder, runtime, unfinished)
    if kind == "resume":
        return {"phase": "current"}
    state = read(folder / "state.json")
    current = state["current"]
    runtime.identify(state)
    op = uuid.uuid4().hex
    if kind == "rollback":
        previous = state.get("previous")
        if not previous:
            raise ValueError("No previous verified backup is available")
        target = previous["source"]
        runtime.check_backup(previous)
    elif kind == "update":
        if current["digest"] == target["digest"]:
            return {"phase": "current", "id": state.get("lastOperation")}
        if state.get("adoptedCompose"):
            target = dict(target, adoptedLegacy=True)
        target = dict(target, volume=f"pond-{state['installation']}-{op}", imageID=runtime.pull(target))
    else:
        raise ValueError("Unknown operation")
    journal = {"id": op, "kind": kind, "source": state, "target": target, "started": int(time.time())}
    phase(folder, journal, "prepared")
    try:
        runtime.preserve(journal)
        phase(folder, journal, "stopping")
        runtime.stop()
        journal["snapshot"] = runtime.snapshot(current, op)
        phase(folder, journal, "snapshotted")
        if kind == "rollback":
            if (journal["snapshot"] != previous["baseline"]
                    or not runtime.same_environment(previous["backup"], op)):
                raise ValueError(f"Changes since {previous['time']} require reconciliation; recovery copy {op}")
        else:
            runtime.clone(current, target, op)
        phase(folder, journal, "testing")
        runtime.serve(target, fenced=True)
        baseline = runtime.verify(state, target, fenced=True)
        if kind == "rollback" and baseline != previous["snapshot"]:
            raise ValueError("Previous volume differs from its verified snapshot")
        for table, count in journal["snapshot"]["counts"].items():
            if baseline["counts"].get(table) != count:
                raise ValueError("Candidate failed the record count check")
        journal["next"] = dict(state, current=target, lastOperation=op,
                               previous={"source": current, "backup": op, "snapshot": journal["snapshot"],
                                         "baseline": baseline, "time": journal["started"]})
        phase(folder, journal, "opening")
    except Exception:
        recover(folder, runtime, journal)
        raise
    return open_committed(folder, runtime, journal)

def image_ref(descriptor):
    version, digest = descriptor["version"], descriptor["digest"]
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version):
        raise ValueError("Invalid managed image version")
    if not re.fullmatch("sha256:[0-9a-f]{64}", digest):
        raise ValueError("Invalid managed image digest")
    return f"ghcr.io/xooxoxxo/pond:{version}@{digest}"


def compose(state, descriptor, fenced):
    spec = json.loads(json.dumps(state["adoptedCompose"])) if "adoptedCompose" in state else json.loads(COMPOSE_TEMPLATE)
    service = spec["services"]["mailbox"]
    service["image"] = image_ref(descriptor)
    # A fresh `install --private` has no address until private-commit; invites may use another one.
    origin = state.get("inviteOrigin") or state["url"] or ""
    service["environment"].update(MAILBOX_PUBLIC_ORIGIN=origin, POND_INSTALL_ID=state["installation"],
                                  POND_MAINTENANCE="1" if fenced else "0")
    spec["volumes"]["data"]["name"] = descriptor["volume"]
    spec["name"] = state.get("adoptedCompose", {}).get("name") or "pond-" + state["installation"]
    if state.get("private"):
        merge_private(spec, state)
    return spec


PLACEHOLDER = re.compile(r"\b(?:TAILSCALE_IMAGE|NAME|INSTALLATION|EXTRA_ARGS)\b")


def fill(node, values):
    """Replace placeholders in values only: keys such as TS_HOSTNAME also contain NAME."""
    if isinstance(node, dict):
        return {key: fill(value, values) for key, value in node.items()}
    if isinstance(node, list):
        return [fill(value, values) for value in node]
    if isinstance(node, str):
        return PLACEHOLDER.sub(lambda match: values[match.group(0)], node)
    return node


def merge_private(spec, state):
    """Add the tailscale service and its state volume. Nothing here depends on the Pond release,
    so an update or rollback renders them unchanged; the image is the one stored at enable."""
    private = state["private"]
    fragment = fill(json.loads(PRIVATE_TEMPLATE), {
        "TAILSCALE_IMAGE": private["image"], "NAME": private["name"],
        "EXTRA_ARGS": private["extra_args"], "INSTALLATION": state["installation"]})
    for section in ("services", "volumes"):
        target = spec.setdefault(section, {})
        for key, value in fragment[section].items():
            if key in target:
                raise ValueError("The Compose file already has a tailscale service or volume")
            target[key] = value
    if private.get("authkey"):
        spec["services"]["tailscale"]["environment"]["TS_AUTHKEY"] = "file:/config/authkey"


def effective_features(descriptor, report):
    required = set(descriptor["features"])
    if descriptor.get("adoptedLegacy") and report.get("admission") == "legacy":
        required.discard("admission")
    return required


def check_status(status, installation, descriptor, fenced):
    health, version = status["health"], status["version"]
    if status["installation"] != installation or version.get("service") != "pond":
        raise ValueError("The reported Pond identity differs from this installation")
    if health.get("ok") is not True or bool(health.get("fenced")) != fenced:
        raise ValueError("The Pond is unhealthy or in the wrong maintenance mode")
    if version.get("version") != descriptor["version"] or not effective_features(descriptor, status).issubset(version.get("features", ())):
        raise ValueError("The authenticated version or feature set does not match the release")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def routed_health(url, installation, fenced):
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(url + "/health", timeout=8) as reply:
        result = json.loads(reply.read(16384))
    if result.get("ok") is not True or result.get("installation") != installation or bool(result.get("fenced")) != fenced:
        raise ValueError("The HTTPS route did not reach the expected healthy Pond")


class Docker:
    def __init__(self, folder, state):
        self.folder = folder
        self.state = state
        self.project = state.get("adoptedCompose", {}).get("name") or "pond-" + state["installation"]
        self.compose_args = ("compose", "--project-name", self.project, "--file", str(folder / "compose.yaml"))

    def docker(self, *args, timeout=120):
        result = subprocess.run(["docker", *args], cwd=self.folder, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=timeout)
        if result.returncode:
            raise ValueError(f"Docker {args[0]} failed (exit {result.returncode})")
        return result.stdout.strip()

    def pull(self, target):
        ref = image_ref(target)
        self.docker("pull", "--platform", target["platform"], ref, timeout=900)
        return self.docker("image", "inspect", "--format", "{{.Id}}", ref)

    def inspect(self, descriptor):
        cid = self.docker(*self.compose_args, "ps", "-q", "mailbox")
        if not re.fullmatch("[0-9a-f]{12,64}", cid):
            raise ValueError("The managed service is not running")
        actual = self.docker("inspect", "--format", "{{.Image}}", cid)
        mounts = json.loads(self.docker("inspect", "--format", "{{json .Mounts}}", cid))
        data = [m for m in mounts if m["Destination"] == "/data"]
        backups = [m for m in mounts if m["Destination"] == "/backups"]
        if (actual != descriptor["imageID"] or len(data) != 1 or data[0].get("Name") != descriptor["volume"]
                or len(backups) != 1 or backups[0]["Source"] != str(self.folder / "backups")):
            raise ValueError("The service image or mounted volumes differ from this installation")

    def check_volume_users(self, volume):
        managed = self.docker(*self.compose_args, "ps", "-q", "mailbox")
        users = self.docker("ps", "--no-trunc", "-q", "--filter", "volume=" + volume)
        if any(not managed or not cid.startswith(managed) for cid in users.splitlines()):
            raise ValueError("Another running container mounts the managed volume")

    def identify(self, state):
        current = read(self.folder / "compose.yaml")
        if current != compose(state, state["current"], False):
            if not state.get("private") and started_private(current, state) is not None:
                raise ValueError(RERUN_ON)
            raise ValueError("Managed Compose configuration changed")
        self.check_volume_users(state["current"]["volume"])
        self.inspect(state["current"])
        self.verify(state, state["current"], False)

    def preserve(self, journal):
        dest = self.folder / "recovery" / journal["id"]
        dest.mkdir(mode=0o700, parents=True)
        for name in ("compose.yaml", "pond.env", "state.json"):
            atomic(dest / name, (self.folder / name).read_bytes())

    def same_environment(self, previous, current):
        recovery = self.folder / "recovery"
        return (recovery / previous / "pond.env").read_bytes() == (recovery / current / "pond.env").read_bytes()

    def require_idle(self, volume):
        if self.docker("ps", "-q", "--filter", "volume=" + volume):
            raise ValueError("A running container still mounts the managed volume")

    def stop(self):
        self.docker(*self.compose_args, "stop", "--timeout", "30", "mailbox")
        if self.docker(*self.compose_args, "ps", "-q", "mailbox"):
            raise ValueError("Could not stop the previous writer")

    def helper(self, image, volume, mode, op):
        self.docker("volume", "inspect", volume, "--format", "{{.Name}}")
        mount = f"type=volume,source={volume},target=/data"
        if mode != "restore":
            mount += ",readonly"
        backup = f"type=bind,source={self.folder / 'backups'},target=/backups"
        if mode != "snapshot":
            backup += ",readonly"
        return json.loads(self.docker("run", "--rm", "--network", "none", "--pull", "never",
                                      "--mount", mount, "--mount", backup, image,
                                      "python3", "-m", "mailbox.admin", "maintenance", mode, op, timeout=900))

    def snapshot(self, current, op):
        self.require_idle(current["volume"])
        return self.helper(current["imageID"], current["volume"], "snapshot", op)

    def clone(self, current, target, op):
        self.create_volume(target["volume"])
        self.helper(target["imageID"], target["volume"], "restore", op)

    def create_volume(self, volume):
        existing = self.docker("volume", "ls", "--format", "{{.Name}}", "--filter", f"name=^{volume}$")
        if existing:
            raise ValueError("Proposed data volume is already occupied")
        self.docker("volume", "create", "--label", "pond.installation=" + self.state["installation"], volume)

    def check_backup(self, previous):
        source = previous["source"]
        info = self.helper(source["imageID"], source["volume"], "check", previous["backup"])
        if info != previous["snapshot"]:
            raise ValueError("Previous verified snapshot is unavailable")

    def serve(self, descriptor, fenced):
        self.docker("volume", "inspect", descriptor["volume"], "--format", "{{.Name}}")
        self.check_volume_users(descriptor["volume"])
        save(self.folder / "compose.yaml", compose(self.state, descriptor, fenced))
        self.docker(*self.compose_args, "up", "-d", "--no-build", "--pull", "never", "mailbox")

    def admin(self, *args):
        return self.docker(*self.compose_args, "exec", "-T", "mailbox", "python3", "-m", "mailbox.admin", *args)

    def verify(self, state, descriptor, fenced):
        deadline = time.monotonic() + 100
        while True:
            overrun = False
            try:
                self.inspect(descriptor)
                report = json.loads(self.admin("status", "--json"))
                check_status(report, state["installation"], descriptor, fenced)
                # No HTTPS route yet (url None) skips the check. The private origin is checked
                # from inside the tailscale container: this host may have no route to it.
                url = state.get("url")
                if url and url == (state.get("private") or {}).get("origin"):
                    # No attempt that would run past the budget: stop with the last failure instead.
                    overrun = deadline - time.monotonic() < self.PRIVATE_CHECK_SECONDS
                    if overrun or self.private_https(url[len("https://"):], state["installation"], fenced) != "ok":
                        raise ValueError("The HTTPS route did not reach the expected healthy Pond")
                elif url:
                    routed_health(url, state["installation"], fenced)
                break
            except (ValueError, OSError):
                if overrun or time.monotonic() >= deadline:
                    raise
                time.sleep(1)
        if fenced:
            return json.loads(self.admin("maintenance", "probe"))
        return report

    PRIVATE_CHECK_SECONDS = 40

    def private_https(self, domain, installation, fenced=False):
        """GET https://<domain>/health from inside the tailscale container: ok, failed, busy,
        cert-pending, unreachable or no-route. The domain is an argument, never script text."""
        try:
            result = subprocess.run(["docker", *self.compose_args, "exec", "-T", "tailscale",
                                     "sh", "-c", HTTPS_CHECK, "sh", domain],
                                    cwd=self.folder, stdin=subprocess.DEVNULL, capture_output=True,
                                    timeout=self.PRIVATE_CHECK_SECONDS)
        except subprocess.TimeoutExpired:
            return "unreachable"
        return https_result(result.returncode, result.stdout, installation, fenced)

# The private connection (`hook pond private`): a tailscale/tailscale container beside the
# mailbox in this Compose project, with Tailscale Serve and Funnel off. The auth key arrives
# only in the request on stdin and never appears in argv, state, Compose or a message.

LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
# A node name and the tailnet name at least: https://<node>.<tailnet>.ts.net
TAILNET_ORIGIN = re.compile(r"https://" + LABEL + r"(?:\." + LABEL + r")+\.ts\.net")
EXTRA_ARGS = re.compile(r"(?:--advertise-tags=tag:[a-z][a-z0-9-]*(?:,tag:[a-z][a-z0-9-]*)*)?")
AUTHKEY = re.compile(r"[A-Za-z0-9_-]{8,256}")


def private_folder(folder):
    path = folder / "tailscale"
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError("The Pond's tailscale folder is not a plain folder")
    return path


# Runs as `sh -c HTTPS_CHECK sh DOMAIN` in the tailscale container (BusyBox and Alpine's
# ssl_client, no curl). ssl_client needs one socket on a descriptor, so a loopback nc
# relays to `tailscale nc DOMAIN 443`, the node's own Serve listener. ssl_client verifies
# the chain and the name. Prints "response" and the raw reply (parsed on the host, never
# returned), "tls" after a certificate or handshake error, or "none". Exit 127: tools missing.
HTTPS_CHECK = r"""for tool in nc timeout usleep mktemp ssl_client tailscale; do
  command -v "$tool" >/dev/null 2>&1 || exit 127
done
T=$(mktemp -d) || exit 1
trap 'rm -rf "$T"' EXIT HUP INT TERM
printf 'GET /health HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n' "$1" >"$T/req"
P=$((20000 + RANDOM % 20000))
(timeout 25 nc -l -p "$P" -e tailscale nc "$1" 443 >/dev/null 2>&1 &)
usleep 250000
timeout 20 nc 127.0.0.1 "$P" -e sh -c 'ssl_client -s 3 -n "$1" 3<&0 <"$2/req" >"$2/resp" 2>"$2/err"' sh "$1" "$T" >/dev/null 2>&1
if [ -s "$T/resp" ]; then
  echo response
  head -c 65536 "$T/resp"
elif grep -qiE 'verif|alert|certificate|handshake' "$T/err" 2>/dev/null; then
  echo tls
else
  echo none
fi
"""
HTTP_STATUS = re.compile(rb"HTTP/1\.[01] ([1-5][0-9][0-9])(?: .*)?")


def dechunk(data):
    out = b""
    while True:
        line, sep, data = data.partition(b"\r\n")
        try:
            size = int(line.split(b";")[0].strip(), 16) if sep else -1
        except ValueError:
            size = -1
        if size < 0 or len(data) < size:
            return None
        if size == 0:
            return out
        out, data = out + data[:size], data[size + 2:]


def https_result(returncode, stdout, installation, fenced=False):
    """Classify the script's output. Reads only the status line, two headers and the JSON body."""
    if returncode in (126, 127):
        return "no-route"
    marker, _, raw = (stdout or b"").partition(b"\n")
    if returncode or marker not in (b"response", b"tls") or (marker == b"response" and not raw):
        return "unreachable"
    if marker == b"tls":
        return "cert-pending"
    head, sep, body = raw.partition(b"\r\n\r\n")
    lines = head.split(b"\r\n")
    match = HTTP_STATUS.fullmatch(lines[0])
    if not match:
        return "failed"
    code = int(match.group(1))
    if code >= 500:
        return "busy"
    if code != 200 or not sep:
        return "failed"
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(b":")
        headers[name.strip().lower()] = value.strip().lower()
    if headers.get(b"transfer-encoding") == b"chunked":
        body = dechunk(body)
    elif headers.get(b"content-length", b"").isdigit():
        body = body[:int(headers[b"content-length"])]
    try:
        result = json.loads(body.decode("utf-8"))
    except (AttributeError, UnicodeDecodeError, ValueError):
        return "failed"
    if (isinstance(result, dict) and result.get("ok") is True and result.get("installation") == installation
            and bool(result.get("fenced")) == fenced):
        return "ok"
    return "failed"


RERUN_ON = "Run hook pond private on again"


def started_options(private):
    tags = private["extra_args"].partition("=")[2]
    return "%s, %s" % (tags or "--no-tag", "with an auth key" if private.get("authkey") else "browser sign-in")


def started_private(current, state):
    """The private section an interrupted enable wrote to compose.yaml before state.json, or None.

    Only a file that is exactly the private render of `state` with that service counts;
    a hand-edited file stays "Managed Compose configuration changed"."""
    service = (current.get("services") or {}).get("tailscale") if isinstance(current, dict) else None
    env = service.get("environment") if isinstance(service, dict) else None
    if not isinstance(env, dict):
        return None
    name, extra, image = env.get("TS_HOSTNAME"), env.get("TS_EXTRA_ARGS"), service.get("image")
    if not all(isinstance(value, str) for value in (name, extra, image)):
        return None
    private = dict(without(state.get("private") or {}, "authkey"), name=name, extra_args=extra, image=image)
    if "TS_AUTHKEY" in env:
        private["authkey"] = True
    retry = dict(state, private=private)
    try:
        return private if compose(retry, retry["current"], False) == current else None
    except (ValueError, KeyError, TypeError):
        return None


def private_check(folder, before, after):
    """Refuse a changed Compose file, but accept the one an interrupted private action left."""
    path = folder / "operation.json"
    if path.exists() and read(path)["phase"] not in ("completed", "restored"):
        raise ValueError("A Pond update is unfinished. Run hook pond update first")
    current = read(folder / "compose.yaml")
    if current in (compose(before, before["current"], False), compose(after, after["current"], False)):
        return
    for base in (after, before):
        started = started_private(current, base)
        if started is None:
            continue
        wanted = after.get("private")
        if wanted and started["name"] != wanted["name"]:
            # An enable with another name was interrupted after writing compose.yaml.
            raise ValueError("Run hook pond private on again with the name you started with: " + started["name"])
        if wanted and (started["extra_args"], bool(started.get("authkey"))) != (
                wanted["extra_args"], bool(wanted.get("authkey"))):
            # Rerunning with this request's options would only find the same file again.
            raise ValueError(RERUN_ON + " with the options you started with: " + started_options(started))
        # A first enable was interrupted after writing compose.yaml, before state.json.
        raise ValueError(RERUN_ON)
    raise ValueError("Managed Compose configuration changed")


def private_save(folder, docker, state):
    """Compose first, then state: a rerun after an interruption finds one of the two renders."""
    save(folder / "compose.yaml", compose(state, state["current"], False))
    save(folder / "state.json", state)
    docker.state = state


def private_up(docker):
    docker.docker(*docker.compose_args, "up", "-d", "--no-build", "--pull", "never", "tailscale")


def without(record, key):
    return {k: v for k, v in record.items() if k != key}


def private_enable(folder, docker, state, request):
    import pond_private
    name, extra, key = request.get("name"), request.get("extra_args", ""), request.get("authkey")
    pond_private.validate_name(name, [])
    if not isinstance(extra, str) or not EXTRA_ARGS.fullmatch(extra):
        raise ValueError("Unsupported Tailscale options")
    if key is not None and (not isinstance(key, str) or not AUTHKEY.fullmatch(key)):
        raise ValueError("The auth key has an unexpected format")
    old = state.get("private")
    if old and old["name"] != name:
        # The node may already be in the tailnet under the old name.
        raise ValueError("The private connection already uses the name " + old["name"]
                         + ". Turn it off first to change it")
    tailscale = private_folder(folder)
    private = dict(without(old or {}, "authkey"), name=name, extra_args=extra, image=pond_private.TAILSCALE_IMAGE)
    if key is not None or (tailscale / "authkey").exists():
        private["authkey"] = True
    # A new private connection ends the grace for a Mac that missed the last disable's reply.
    after = dict(without(state, "clearedOrigin"), private=private)
    private_check(folder, state, after)
    docker.docker("pull", pond_private.TAILSCALE_IMAGE, timeout=900)
    # The pond folder itself is 0700, so 0755 here only lets a remapped container root read serve.json.
    tailscale.mkdir(exist_ok=True)
    os.chmod(tailscale, 0o755)
    atomic(tailscale / "serve.json", PRIVATE_SERVE.encode())
    os.chmod(tailscale / "serve.json", 0o644)
    if key is not None:
        atomic(tailscale / "authkey", key.encode())
        os.chmod(tailscale / "authkey", 0o600)
    private_save(folder, docker, after)
    private_up(docker)
    # The Mac shows no browser sign-in while a key (sent now or left from a run) signs the node in.
    return {"enabled": True, "url": after["url"], "key": bool(private.get("authkey"))}


def private_status(docker, state):
    import dataclasses
    import pond_private
    if not state.get("private"):
        raise ValueError("The private connection is off")
    # Our Serve config never sets AllowFunnel.
    stopped = pond_private.Summary(backend="Stopped", login_url=None, online=False, tagged=False,
                                   cert_domain=None, funnel_off=True, auth_error=None,
                                   name=state["private"]["name"])
    # The url lets a Mac that missed a commit's or disable's reply rebind to the host's.
    url = state["url"]
    key = bool(state["private"].get("authkey"))  # no browser sign-in line while a key signs in
    if not docker.docker(*docker.compose_args, "ps", "-q", "tailscale"):
        return {"summary": dataclasses.asdict(stopped), "url": url, "key": key}
    run = (*docker.compose_args, "exec", "-T", "tailscale", "tailscale")
    try:
        status = json.loads(docker.docker(*run, "status", "--json"))
        serve = json.loads(docker.docker(*run, "serve", "status", "--json") or "{}")
        if not isinstance(status, dict) or not isinstance(serve, dict):
            raise ValueError("Unexpected Tailscale status")
    except ValueError:
        return {"summary": dataclasses.asdict(dataclasses.replace(stopped, backend="Starting")), "url": url,
                "key": key}
    # Only the summary leaves the host: no peers, addresses or account names.
    return {"summary": dataclasses.asdict(pond_private.summarize(status, serve)), "url": url, "key": key}


def private_forget_key(folder, docker, state, request):
    if not state.get("private"):
        raise ValueError("The private connection is off")
    after = dict(state, private=without(state["private"], "authkey"))
    private_check(folder, state, after)
    (private_folder(folder) / "authkey").unlink(missing_ok=True)
    private_save(folder, docker, after)
    private_up(docker)
    return {"forgotten": True}


def private_restart(docker, state):
    docker.serve(state["current"], fenced=False)
    docker.verify(state, state["current"], fenced=False)


def private_commit(folder, docker, state, request):
    origin = request.get("origin")
    if not state.get("private"):
        raise ValueError("The private connection is off")
    if not isinstance(origin, str) or not TAILNET_ORIGIN.fullmatch(origin):
        raise ValueError("Use the Pond's private https address ending in .ts.net")
    after = dict(state, private=dict(state["private"], origin=origin))
    if state["url"] is None or state["url"] == origin:
        after["url"] = origin
    elif request.get("invites_only") is True:
        # state["url"] is the managing Mac's identity check; it stays.
        after["inviteOrigin"] = origin
    else:
        raise ValueError("The Pond already has an address. Use --use-for-invites")
    private_check(folder, state, after)
    if after == state:
        # A rerun of `on --use-for-invites`: the mailbox already uses this origin.
        return {"committed": True}
    status = json.loads(docker.docker(*docker.compose_args, "exec", "-T", "tailscale", "tailscale", "status", "--json"))
    domains = status.get("CertDomains") if isinstance(status, dict) else None
    if not domains or origin != "https://" + domains[0]:
        raise ValueError("That address is not the Pond's name in the tailnet")
    private_save(folder, docker, after)
    try:
        private_restart(docker, after)
    except Exception:
        private_save(folder, docker, state)
        with contextlib.suppress(ValueError, OSError, subprocess.SubprocessError):
            docker.serve(state["current"], fenced=False)
        raise
    return {"committed": True}


def private_disable(folder, docker, state, request):
    origin = (state.get("private") or {}).get("origin")
    if origin and state["url"] == origin and request.get("confirm") is not True:
        raise ValueError("The Pond's address is the private name. Confirm moving devices first")
    if origin and state.get("inviteOrigin") == origin and request.get("confirm") is not True:
        raise ValueError("New invites use the private name. Confirm moving devices first")
    after = without(state, "private")
    if origin and after.get("inviteOrigin") == origin:
        after = without(after, "inviteOrigin")
    cleared = bool(origin) and state["url"] == origin
    if cleared:
        # The address goes away with the node; the Mac clears its saved url from the result.
        # clearedOrigin lets a Mac that missed this reply still reach the private actions.
        after["url"] = None
        after["clearedOrigin"] = origin
    private_check(folder, state, after)
    before_spec, after_spec = compose(state, state["current"], False), compose(after, after["current"], False)
    if "tailscale" in read(folder / "compose.yaml")["services"] and "tailscale" not in after_spec["services"]:
        # Best effort: leave no stale node behind, or the next enable becomes pond-1.
        with contextlib.suppress(ValueError, OSError, subprocess.SubprocessError):
            docker.docker(*docker.compose_args, "exec", "-T", "tailscale", "tailscale", "logout")
        docker.docker(*docker.compose_args, "rm", "-s", "-f", "tailscale")
    volume = "tailscale-" + state["installation"]
    if docker.docker("volume", "ls", "--format", "{{.Name}}", "--filter", f"name=^{volume}$"):
        docker.docker("volume", "rm", volume)
    tailscale = private_folder(folder)
    if tailscale.exists():
        shutil.rmtree(tailscale)
    private_save(folder, docker, after)
    origin_of = lambda spec: spec["services"]["mailbox"]["environment"]["MAILBOX_PUBLIC_ORIGIN"]
    if origin_of(before_spec) != origin_of(after_spec):
        private_restart(docker, after)
    return {"disabled": True, "url": after["url"]}


def private_https_check(docker, state, request):
    """The private address checked from the Pond's own server, for a Mac with no route to it."""
    origin = request.get("origin")
    if not state.get("private"):
        raise ValueError("The private connection is off")
    if not isinstance(origin, str) or not TAILNET_ORIGIN.fullmatch(origin):
        raise ValueError("Use the Pond's private https address ending in .ts.net")
    try:
        status = json.loads(docker.docker(*docker.compose_args, "exec", "-T", "tailscale", "tailscale",
                                          "status", "--json"))
    except ValueError:
        return {"https": "unreachable"}  # the container is starting or was just recreated
    domains = status.get("CertDomains") if isinstance(status, dict) else None
    if not domains or origin != "https://" + domains[0]:
        # No certificate name yet, or it changed since the Mac's last status: check nothing,
        # the next poll sends the current name.
        return {"https": "unreachable"}
    return {"https": docker.private_https(domains[0], state["installation"])}


PRIVATE_ACTIONS = {"private-enable": private_enable, "private-commit": private_commit,
                   "private-forget-key": private_forget_key, "private-disable": private_disable}


def private_action(folder, docker, action, request):
    if action == "private-status":
        return private_status(docker, read(folder / "state.json"))
    if action == "private-https-check":
        return private_https_check(docker, read(folder / "state.json"), request)
    if action not in PRIVATE_ACTIONS:
        raise ValueError("Unknown Pond management action")
    with lock(folder):
        state = read(folder / "state.json")
        docker.state = state
        return PRIVATE_ACTIONS[action](folder, docker, state, request)


def folder_path(raw, home):
    if not isinstance(raw, str) or not raw or not re.fullmatch(r"(?:~/|/)?[A-Za-z0-9_./-]+", raw):
        raise ValueError("Use a folder under the SSH user's home, without spaces")
    if any(p in (".", "..") for p in raw.split("/")):
        raise ValueError("Parent and current-directory components are not allowed")
    path = Path(raw[2:]) if raw.startswith("~/") else Path(raw)
    path = home / path
    if home not in path.parents or path.resolve() != path:
        raise ValueError("The Pond folder must be under the SSH home and contain no symbolic links")
    return path


def preflight(folder):
    if folder.exists():
        info = folder.stat()
        if not folder.is_dir() or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("The existing Pond folder must be an owned, private directory")
        if not (folder / "state.json").is_file():
            raise ValueError("The target folder is occupied by an unmanaged installation")
    parent = folder if folder.exists() else folder.parent
    if not parent.is_dir() or shutil.disk_usage(parent).free < 1024 ** 3:
        raise ValueError("The target requires an existing parent and at least 1 GiB of free space")
    engine = Docker(parent, {"installation": "preflight"})
    endpoint = engine.docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    if not endpoint.startswith("unix://") or os.environ.get("DOCKER_HOST", endpoint) != endpoint:
        raise ValueError("The SSH target needs a local Docker socket")
    compose_version = engine.docker("compose", "version", "--short").lstrip("v")
    if int(compose_version.split(".")[0]) < 2:
        raise ValueError("Docker Compose v2 or later is required")
    machine = engine.docker("version", "--format", "{{.Server.Os}}/{{.Server.Arch}}")
    if machine not in ("linux/arm64", "linux/amd64"):
        raise ValueError("The Docker host must run linux/amd64 or linux/arm64")
    if not folder.exists():
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", 8790))
            except OSError:
                raise ValueError("Loopback port 8790 is occupied") from None
    result = {"platform": machine, "installed": folder.exists()}
    if folder.exists():
        state = read(folder / "state.json")
        result.update(current=state["current"], installation=state["installation"], url=state["url"])
    return result


def prepare_install(folder, request):
    info = preflight(folder)
    if info["installed"]:
        if info["url"] != request["url"]:
            raise ValueError("The existing installation has a different HTTPS origin")
    else:
        descriptor = request["target"]
        if descriptor["platform"] != info["platform"]:
            raise ValueError("Docker platform changed during preflight")
        identifier = uuid.uuid4().hex
        state = {"installation": identifier, "url": request["url"], "installing": True}
        docker = Docker(folder.parent, state)
        state["current"] = dict(descriptor, imageID=docker.pull(descriptor), volume="pond-" + identifier)
        env = "TZ=UTC\nMAILBOX_CONTEXT=personal\n"
        bot = request.get("telegram")
        if bot is not None:
            if (not re.fullmatch("[0-9]+:[A-Za-z0-9_-]{20,}", bot["token"])
                    or not re.fullmatch("[1-9][0-9]*", bot["owner"])):
                raise ValueError("Incomplete Telegram configuration")
            env += "TELEGRAM_BOT_TOKEN=" + bot["token"] + "\nMAILBOX_OWNER_ID=" + bot["owner"] + "\n"
        # Stage all files before the first directory rename. On success
        # each staged directory is nonempty, so a competing rename fails.
        with tempfile.TemporaryDirectory(dir=folder.parent) as staging:
            staged = Path(staging) / "pond"
            staged.mkdir(mode=0o700)
            (staged / "backups").mkdir(mode=0o700)
            atomic(staged / "pond.env", env.encode())
            save(staged / "state.json", state)
            save(staged / "compose.yaml", compose(state, state["current"], False))
            if folder.exists():
                raise ValueError("The target folder was occupied during installation")
            staged.rename(folder)
    with lock(folder):
        state = read(folder / "state.json")
        if state.get("installing"):
            docker = Docker(folder, state)
            descriptor = state["current"]
            volume = descriptor["volume"]
            present = docker.docker("volume", "ls", "--filter", f"name=^{volume}$", "--format", "{{.Name}}")
            if not present:
                if state.get("initialized"):
                    raise ValueError("Previously initialized data volume is missing")
                docker.create_volume(volume)
            owner = docker.docker("volume", "inspect", "--format", '{{index .Labels "pond.installation"}}', volume)
            if owner != state["installation"]:
                raise ValueError("Unexpected owner of the managed data volume")
            data_mount = f"type=volume,source={volume},target=/data"
            backups_mount = f"type=bind,source={folder / 'backups'},target=/backups"
            # A bind directory may belong to a different host UID. Only this
            # newly created installation's backups directory is transferred.
            docker.docker("run", "--rm", "--network", "none", "--user", "0", "--mount", backups_mount,
                          descriptor["imageID"], "chown", "1000:1000", "/backups")
            docker.docker("run", "--rm", "--network", "none", "--mount", data_mount, "--mount", backups_mount,
                          descriptor["imageID"], "python3", "-c",
                          "import tempfile; from pathlib import Path\nfor p in ('/data','/backups'):\n"
                          " with tempfile.TemporaryFile(dir=p) as f: f.write(b'test'); f.flush()")
            if (folder / "pond.env").stat().st_mode & 0o077:
                raise ValueError("Pond configuration must be private")
            if not state.get("initialized"):
                docker.require_idle(volume)
                docker.docker("run", "--rm", "--network", "none", "--mount", data_mount,
                              "-e", "POND_INSTALL_ID=" + state["installation"], descriptor["imageID"],
                              "python3", "-m", "mailbox.admin", "maintenance", "initialize")
                state["initialized"] = True
                save(folder / "state.json", state)
            docker.serve(descriptor, fenced=False)
            docker.verify(state, descriptor, fenced=False)
            state.pop("installing")
            save(folder / "state.json", state)
        return {"installation": state["installation"]}


def public_status(folder, state):
    docker = Docker(folder, state)
    try:
        docker.inspect(state["current"])
        report = json.loads(docker.admin("status", "--json"))
    except (ValueError, OSError, subprocess.SubprocessError):
        report = {"installation": None, "version": {}, "health": {"ok": False},
                  "admission": "unknown", "telegram": None}
    previous = state.get("previous") or {}
    path = folder / "operation.json"
    journal = read(path) if path.exists() else {}
    worker_path = folder / "worker.json"
    worker = worker_status(folder) if worker_path.exists() else {}
    return {"report": report, "current": state["current"], "operation": journal.get("phase"),
            "operationID": journal.get("id"), "worker": worker, "backup": previous.get("backup")}


def worker_status(folder):
    path = folder / "worker.json"
    record = read(path)
    if record.get("state") == "running":
        try:
            # Read-only status. A vanished worker can no longer hold this lock.
            with (folder / "manage.lock").open("rb") as handle:
                fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
                record = read(path)
        except BlockingIOError:
            return record
        except FileNotFoundError:
            pass
        if record.get("state") == "running":
            return dict(record, state="interrupted")
    return record


def detach(folder, runtime, kind, target):
    with lock(folder):
        ident = uuid.uuid4().hex
        path = folder / "worker.json"
        running = {"id": ident, "state": "running"}
        save(path, running)
        pid = os.fork()
        if pid:
            return running
        # Keep the inherited install lock. Detach every SSH stream before work.
        try:
            os.setsid()
            with open(os.devnull, "r+b", buffering=0) as null:
                for fd in (0, 1, 2):
                    os.dup2(null.fileno(), fd)
            try:
                result = operate_locked(folder, runtime, kind, target)
                done = dict(running, state=result["phase"])
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                done = dict(running, state="failed", error=str(exc) if isinstance(exc, ValueError) else "Host operation failed")
            save(path, done)
        finally:
            os._exit(0)


def private_transition(state, url):
    """The Mac missed the reply to private-commit (None -> origin) or private-disable --confirm
    (origin -> None) and still sends the url from before. Only these two transitions pass."""
    origin = (state.get("private") or {}).get("origin")
    if url is None:
        return origin is not None and state["url"] == origin
    return state["url"] is None and isinstance(url, str) and url in (origin, state.get("clearedOrigin"))


def dispatch(request):
    folder = folder_path(request["folder"], Path.home().resolve())
    action = request["action"]
    if action.startswith("adopt-"):
        import pond_adoption
        return pond_adoption.dispatch(sys.modules[__name__], folder, request)
    record = folder / ".pond-adoption" / "record.json"
    if record.is_file() and read(record)["phase"] != "open":
        raise ValueError("An adoption is pending or restored; use the adoption commands")
    if action == "preflight":
        return preflight(folder)
    if action == "install":
        return prepare_install(folder, request)
    if not folder.is_dir() or not (folder / "state.json").is_file():
        raise ValueError("No managed Pond at the configured folder")
    state = read(folder / "state.json")
    if request.get("installation") != state["installation"] or (
            request["url"] != state["url"] and not (action.startswith("private-") and private_transition(state, request["url"]))):
        raise ValueError("The SSH installation does not match this Mac's saved origin and identity")
    docker = Docker(folder, state)
    if action == "status":
        return public_status(folder, state)
    if action == "pending":
        worker = worker_status(folder) if (folder / "worker.json").exists() else {}
        path = folder / "operation.json"
        pending = path.exists() and read(path)["phase"] not in ("completed", "restored")
        active = worker.get("state") == "running"
        return {"resume": active or pending, "worker": worker if active else None}
    if action == "rollback-info":
        previous = state.get("previous")
        if not previous:
            raise ValueError("No previous verified backup is available")
        return {"backup": previous["backup"], "version": previous["source"]["version"],
                "time": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(previous["time"]))}
    if action == "worker":
        return worker_status(folder)
    if action == "invite":
        with lock(folder):
            docker.identify(state)
            return {"link": docker.admin("admission", "invite", "--first")}
    if action in ("update", "rollback", "resume"):
        return detach(folder, docker, action, request.get("target"))
    if action.startswith("private-"):
        return private_action(folder, docker, action, request)
    raise ValueError("Unknown Pond management action")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = json.load(sys.stdin)
        COMPOSE_TEMPLATE = payload.pop("template")
        PRIVATE_TEMPLATE = payload.pop("private_template", "")
        PRIVATE_SERVE = payload.pop("private_serve", "")
        result = {"result": dispatch(payload)}
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        result = {"error": str(exc) if isinstance(exc, ValueError) else "Pond host operation failed"}
    print(json.dumps(result))
