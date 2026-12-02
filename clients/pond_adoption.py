"""Offline transition of a positively identified legacy Compose service to managed storage."""

from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time
import uuid


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regular(path, private=False):
    mode = path.stat().st_mode
    require(
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_uid == os.getuid()
        and (not private or not mode & 0o077),
        "Expected an owned protected stack file",
    )


def topology(spec, folder, project, volume):
    """Retain the supported service's existing route and network configuration."""
    require(
        spec["name"] == project and set(spec["services"]) == {"mailbox"},
        "Expected the selected single-service Compose project",
    )
    require(not set(spec) - {"name", "services", "networks", "volumes"}, "Unsupported Compose resources")
    service = dict(spec["services"]["mailbox"])
    require(
        not set(service)
        - {
            "build",
            "image",
            "command",
            "entrypoint",
            "env_file",
            "environment",
            "networks",
            "network_mode",
            "ports",
            "volumes",
            "extra_hosts",
            "healthcheck",
            "restart",
        },
        "Unsupported legacy service option",
    )
    require(
        service.pop("command", None) is None and service.pop("entrypoint", None) is None,
        "Custom commands and entrypoints require separate review",
    )
    require(
        service.get("env_file") == [{"path": str(folder / ".env")}], "Expected the stack's single .env file"
    )
    env = service.get("environment", {})
    require(
        set(env) <= {"TZ", "MAILBOX_DATA_DIR", "MAILBOX_BACKUP_DIR"}
        and env.get("MAILBOX_DATA_DIR", "/data") == "/data"
        and env.get("MAILBOX_BACKUP_DIR", "/backups") == "/backups",
        "Unsupported inline environment overrides",
    )
    mounts = {m["target"]: m for m in service["volumes"]}
    require(
        len(service["volumes"]) == 2 and set(mounts) == {"/data", "/backups"}, "Unexpected Compose mounts"
    )
    data, backups = mounts["/data"], mounts["/backups"]
    require(
        data["type"] == "volume"
        and spec["volumes"][data["source"]]["name"] == volume
        and backups["type"] == "bind"
        and backups["source"] == str(folder / "backups"),
        "Wrong legacy mounts",
    )
    require(
        not any(m.get("read_only") or m.get("volume") or m.get("bind") for m in mounts.values()),
        "Custom mount options require separate review",
    )
    require(service.get("image"), "An explicit source image reference is required")
    service.pop("build", None)
    service["env_file"] = ["./pond.env"]
    service.setdefault("environment", {})
    service["volumes"] = ["data:/data", "./backups:/backups"]
    # A resolved Compose string would otherwise be interpolated a second time.
    require(
        "$" not in json.dumps(service) and "$" not in json.dumps(spec.get("networks", {})),
        "Literal dollar signs in the normalized topology require separate review",
    )
    return {
        "name": project,
        "services": {"mailbox": service},
        "networks": spec.get("networks", {}),
        "volumes": {"data": {"external": True}},
    }


def environment_proof(environment):
    encoded = json.dumps(environment, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def match_health(declared, image, actual):
    expected = dict(image or {})
    fields = {
        "test": "Test",
        "interval": "Interval",
        "timeout": "Timeout",
        "start_period": "StartPeriod",
        "start_interval": "StartInterval",
        "retries": "Retries",
    }
    scale = {"ns": 1, "us": 1000, "µs": 1000, "ms": 1000000, "s": 10**9, "m": 60 * 10**9, "h": 3600 * 10**9}
    for key, value in (declared or {}).items():
        require(key in fields, "Unsupported health check option")
        if key not in ("test", "retries"):
            parts = re.findall(r"(\d+(?:\.\d+)?)(ns|us|µs|ms|s|m|h)", value)
            require(parts and "".join(v + u for v, u in parts) == value, "Unsupported health check duration")
            value = int(sum(Decimal(v) * scale[u] for v, u in parts))
        expected[fields[key]] = value
    require(expected == (actual or {}), "The configured health check differs from the original container")


def match_networks(service, definitions, running, container, cid):
    if service.get("network_mode") == "none":
        require(set(running) == {"none"}, "Network mode differs")
        return
    require("network_mode" not in service and "networks" in service, "Unsupported legacy network mode")
    require({definitions[k]["name"] for k in service["networks"]} == set(running), "Recorded networks differ")
    for key, options in service["networks"].items():
        options = options or {}
        endpoint = running[definitions[key]["name"]]
        require(
            not set(options) - {"aliases"} and not endpoint.get("IPAMConfig"),
            "Custom endpoint addresses require separate review",
        )
        expected = set(options.get("aliases", []))
        automatic = {container, "mailbox", cid, cid[:12]}
        require(
            set(endpoint.get("Aliases") or ()) - automatic == expected - automatic,
            "The running network aliases differ",
        )


def source_info(runtime, req):
    folder = runtime.folder
    for name in ("compose.yaml", ".env"):
        regular(folder / name, private=name == ".env")
    require((folder / "backups").resolve(strict=True) == folder / "backups", "Invalid backups directory")
    args = runtime.compose_args
    cid = runtime.docker(*args, "ps", "-aq", "mailbox")
    require(re.fullmatch("[0-9a-f]{12,64}", cid), "Expected one stopped legacy container")
    (obj,) = json.loads(runtime.docker("inspect", cid))
    labels = obj["Config"]["Labels"]
    require(
        labels.get("com.docker.compose.project") == req["project"]
        and labels.get("com.docker.compose.service") == "mailbox"
        and labels.get("com.docker.compose.project.config_files") == str(folder / "compose.yaml")
        and labels.get("com.docker.compose.project.working_dir") == str(folder),
        "Wrong legacy project or folder",
    )
    require(
        obj["State"]["Status"] == "exited" and obj["Image"] == req["sourceImage"],
        "Expected the stopped source image",
    )
    mounts = {m["Destination"]: m for m in obj["Mounts"]}
    require(
        set(mounts) == {"/data", "/backups"}
        and mounts["/data"].get("Name") == req["volume"]
        and mounts["/backups"].get("Type") == "bind"
        and mounts["/backups"]["Source"] == str(folder / "backups")
        and all(m["RW"] for m in mounts.values()),
        "Mounted storage differs from the selected source",
    )
    runtime.require_idle(req["volume"])
    spec = json.loads(runtime.docker(*args, "config", "--no-env-resolution", "--format", "json"))
    template = topology(spec, folder, req["project"], req["volume"])
    resolved = json.loads(runtime.docker(*args, "config", "--format", "json"))["services"]["mailbox"]
    actual_env = dict(pair.split("=", 1) for pair in obj["Config"]["Env"])
    (image,) = json.loads(runtime.docker("image", "inspect", resolved["image"]))
    require(image["Id"] == req["sourceImage"], "The old image reference has moved")
    expected = dict(pair.split("=", 1) for pair in image["Config"].get("Env", []))
    expected.update(resolved.get("environment", {}))
    require(expected == actual_env, "Running and configured legacy environment differ")
    require(
        obj["Config"].get("Cmd") == image["Config"].get("Cmd")
        and obj["Config"].get("Entrypoint") == image["Config"].get("Entrypoint"),
        "Legacy entrypoint differs",
    )
    expected_ports = {}
    for port in resolved.get("ports", []):
        key = str(port["target"]) + "/" + port.get("protocol", "tcp")
        expected_ports.setdefault(key, []).append((port.get("host_ip", ""), str(port["published"])))
    actual_ports = {
        key: sorted((v["HostIp"], v["HostPort"]) for v in values)
        for key, values in (obj["HostConfig"]["PortBindings"] or {}).items()
    }
    require({k: sorted(v) for k, v in expected_ports.items()} == actual_ports, "Published ports differ")
    match_networks(
        resolved,
        spec.get("networks", {}),
        obj["NetworkSettings"]["Networks"],
        obj["Name"].lstrip("/"),
        obj["Id"],
    )
    match_health(
        resolved.get("healthcheck"), image["Config"].get("Healthcheck"), obj["Config"].get("Healthcheck")
    )
    require(
        obj["HostConfig"]["RestartPolicy"]["Name"] == resolved.get("restart", "no"),
        "The restart policy differs",
    )

    def aliases(values):
        return sorted(v.replace("=", ":", 1) for v in values or ())

    require(
        aliases(obj["HostConfig"].get("ExtraHosts")) == aliases(resolved.get("extra_hosts")),
        "Host aliases differ",
    )
    declared = resolved.get("environment", {})
    require(
        declared.get("MAILBOX_DATA_DIR", "/data") == "/data"
        and declared.get("MAILBOX_BACKUP_DIR", "/backups") == "/backups",
        "Invalid effective data or backup directory",
    )
    require(
        not {"POND_MAINTENANCE", "POND_INSTALL_ID"} & declared.keys()
        and declared.get("MAILBOX_PUBLIC_ORIGIN", req["url"]) == req["url"],
        "Unexpected existing management environment",
    )
    return (
        template,
        resolved["image"],
        sorted(declared),
        environment_proof(declared),
        obj["Config"].get("Healthcheck") or {},
    )


BIND = """
from pathlib import Path
import sqlite3, sys
from mailbox import maintenance
db = Path('/data/mailbox.db')
with sqlite3.connect(db.as_uri()+'?mode=rw',uri=True) as conn:
    conn.execute('BEGIN IMMEDIATE')
    if not conn.execute('SELECT 1 FROM owner_keys WHERE status=? LIMIT 1',('approved',)).fetchone():
        raise ValueError('Expected legacy owner identities')
    conn.execute("INSERT INTO settings(key,value) VALUES ('pond_installation_id',?)",(sys.argv[1],))
maintenance.bound_identity(db.parent,sys.argv[1])
"""


def stage(h, runtime, req, target, directory):
    folder = runtime.folder
    require(
        not any(
            (folder / n).exists() or (folder / n).is_symlink()
            for n in ("state.json", "pond.env", "operation.json", "worker.json", "recovery")
        ),
        "Existing management files",
    )
    template, old_ref, env_keys, env_proof, old_health = source_info(runtime, req)
    ident = runtime.state["installation"]
    platform = runtime.docker("version", "--format", "{{.Server.Os}}/{{.Server.Arch}}")
    require(target["platform"] == platform, "Verified target architecture differs from the engine")
    endpoint = runtime.docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    require(
        endpoint.startswith("unix://") and os.environ.get("DOCKER_HOST", endpoint) == endpoint,
        "Adoption requires the local Docker engine",
    )
    source_version = runtime.docker(
        "run",
        "--rm",
        "--network",
        "none",
        "--pull",
        "never",
        req["sourceImage"],
        "python3",
        "-c",
        "from mailbox import VERSION;print(VERSION)",
    )
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", source_version), "Unknown source version")
    target = dict(target, adoptedLegacy=True, imageID=runtime.pull(target), volume="pond-" + ident)
    state = {
        "installation": ident,
        "url": req["url"],
        "current": target,
        "initialized": True,
        "adoptedCompose": template,
        "sourceVolume": req["volume"],
    }
    record = {
        "phase": "preparing",
        "state": state,
        "sourceImage": req["sourceImage"],
        "sourceRef": old_ref,
        "sourceVersion": source_version,
        "envKeys": env_keys,
        "configuredEnv": env_proof,
        "sourceHealth": old_health,
        "composeHash": digest(folder / "compose.yaml"),
        "envHash": digest(folder / ".env"),
    }
    # Publish a complete rollback record in one rename before any volume or Compose mutation.
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        staged = Path(temp) / "record"
        staged.mkdir(mode=0o700)
        h.atomic(staged / "legacy-compose", (folder / "compose.yaml").read_bytes())
        h.atomic(staged / "legacy.env", (folder / ".env").read_bytes())
        h.save(staged / "record.json", record)
        os.rename(staged, directory)
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    runtime.state = state
    original = state["sourceVolume"]
    runtime.require_idle(original)
    snap = runtime.helper(target["imageID"], original, "snapshot", ident)
    require(
        snap == runtime.helper(target["imageID"], original, "check", ident),
        "Source snapshot failed verification",
    )
    require(
        snap["schema"] == 5 and "mailbox-token" in snap["protected"],
        "Expected schema 5 and its legacy identity",
    )
    record["snapshot"] = snap
    h.save(directory / "record.json", record)
    runtime.create_volume(target["volume"])
    restored = runtime.helper(target["imageID"], target["volume"], "restore", ident)
    require(restored == snap, "Restored candidate differs from the verified source")
    runtime.require_idle(target["volume"])
    runtime.docker(
        "run",
        "--rm",
        "--network",
        "none",
        "--pull",
        "never",
        "--mount",
        "type=volume,source=" + target["volume"] + ",target=/data",
        target["imageID"],
        "python3",
        "-c",
        BIND,
        ident,
    )
    h.atomic(folder / "pond.env", (folder / ".env").read_bytes())
    record["phase"] = "prepared"
    h.save(directory / "record.json", record)
    return record


def stable_source(folder, record):
    require(digest(folder / ".env") == record["envHash"], "Legacy environment changed during adoption")
    require(
        digest(folder / ".pond-adoption" / "legacy.env") == record["envHash"],
        "Saved legacy environment changed",
    )
    require(
        digest(folder / ".pond-adoption" / "legacy-compose") == record["composeHash"],
        "Saved legacy Compose file changed",
    )


def verify_environment(runtime, record):
    cid = runtime.docker(*runtime.compose_args, "ps", "-q", "mailbox")
    environment = json.loads(runtime.docker("inspect", "--format", "{{json .Config.Env}}", cid))
    actual = dict(pair.split("=", 1) for pair in environment)
    health = json.loads(runtime.docker("inspect", "--format", "{{json .Config.Healthcheck}}", cid)) or {}
    require(health == record["sourceHealth"], "Candidate effective health check differs from the original")
    selected = {k: actual.get(k) for k in record["envKeys"]}
    require(environment_proof(selected) == record["configuredEnv"], "The adopted runtime environment differs")


COMPARE_ROWS = """
import hashlib, json, sqlite3, sys
from pathlib import Path
op = sys.argv[1]
def connect(path):
    return sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
def tables(db):
    return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
def fingerprint(db, table):
    name = '"' + table.replace('"','""') + '"'
    sql = 'SELECT * FROM ' + name
    if table == 'settings':
        sql += " WHERE key != 'pond_installation_id'"
    rows = (json.dumps(row, separators=(',',':'), default=lambda b: {'bytes':b.hex()}).encode()
            for row in db.execute(sql))
    return sorted(hashlib.sha256(row).digest() for row in rows)
before = connect(Path('/backups') / op / 'data/mailbox.db')
after = connect(Path('/data/mailbox.db'))
added = {'admission_state','admission_invites','principals','ask_ownership',
         'mac_migration','migration_clients','migration_use'}
if (before.execute('pragma user_version').fetchone() != (5,)
        or after.execute('pragma user_version').fetchone() != (7,)
        or tables(after) != tables(before) | added or tables(before) & added):
    raise ValueError('Unrecognized migration')
setting = "SELECT value FROM settings WHERE key='pond_installation_id'"
if before.execute(setting).fetchall() or after.execute(setting).fetchall() != [(op,)]:
    raise ValueError('Unexpected binding')
if after.execute('SELECT singleton,mode,origin,bootstrapped FROM admission_state').fetchall() != [(1,'legacy',None,0)]:
    raise ValueError('Unexpected admission state')
for table in added - {'admission_state'}:
    if after.execute('SELECT 1 FROM ' + table + ' LIMIT 1').fetchone():
        raise ValueError('Unexpected identities or admission records')
for table in tables(before):
    if fingerprint(before, table) != fingerprint(after, table):
        raise ValueError('Legacy records changed')
"""


def current_original(runtime, record):
    state = record["state"]
    source, image = state["sourceVolume"], state["current"]["imageID"]
    runtime.require_idle(source)
    runtime.docker("volume", "inspect", source)
    # The signed helper stages WAL safely, with scratch files in its disposable container.
    script = (
        "from mailbox.maintenance import snapshot; import json, tempfile; from pathlib import Path;"
        "scratch=tempfile.TemporaryDirectory();"
        "print(json.dumps(snapshot(Path('/data'),Path(scratch.name),'comparison')))"
    )
    return json.loads(
        runtime.docker(
            "run",
            "--rm",
            "--network",
            "none",
            "--pull",
            "never",
            "--mount",
            "type=volume,source=" + source + ",target=/data,readonly",
            image,
            "python3",
            "-c",
            script,
            timeout=900,
        )
    )


def compare_source(runtime, record):
    require(
        current_original(runtime, record) == record["snapshot"],
        "Original volume changed; recovery remains fenced",
    )


def verify_fence(runtime, state, target, record):
    candidate = runtime.verify(state, target, True)
    source = record["snapshot"]
    require(
        candidate["schema"] == 7 and candidate["protected"] == source["protected"],
        "Candidate identity files or schema differ",
    )
    verified = runtime.helper(target["imageID"], state["sourceVolume"], "check", state["installation"])
    require(verified == source, "Recorded source snapshot differs")
    runtime.docker(
        *runtime.compose_args,
        "exec",
        "-T",
        "mailbox",
        "python3",
        "-c",
        COMPARE_ROWS,
        state["installation"],
        timeout=900,
    )


LEGACY_READ = """
import json, os, pathlib, sys, urllib.request
class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), LocalOnly())
port = int(os.environ.get('MAILBOX_PORT', '8790'))
def read(path, headers):
    request = urllib.request.Request('http://127.0.0.1:' + str(port) + path, headers=headers)
    with opener.open(request, timeout=5) as response:
        return json.load(response)
token = pathlib.Path('/data/mailbox-token').read_text().strip()
headers = {'Authorization': 'Bearer ' + token}
if (read('/version', headers).get('version') != sys.argv[1] or read('/health', {}).get('ok') is not True
        or not isinstance(read('/asks', headers).get('items'), list)):
    raise ValueError('Legacy recovery verification failed')
"""


def verify_legacy(runtime, record):
    descriptor = {"imageID": record["sourceImage"], "volume": record["state"]["sourceVolume"]}
    deadline = time.monotonic() + 100
    while True:
        try:
            runtime.inspect(descriptor)
            runtime.docker(
                *runtime.compose_args,
                "exec",
                "-T",
                "mailbox",
                "python3",
                "-c",
                LEGACY_READ,
                record["sourceVersion"],
            )
            return
        except ValueError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)


def dispatch(h, folder, req):
    project, volume = req["project"], req["volume"]
    require(
        re.fullmatch("[a-z0-9][a-z0-9_-]*", project)
        and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]*", volume)
        and re.fullmatch("sha256:[0-9a-f]{64}", req["sourceImage"]),
        "Invalid adoption identity",
    )
    require(
        folder.is_dir() and folder.stat().st_uid == os.getuid() and not folder.stat().st_mode & 0o077,
        "The adoption folder must already be owned and private",
    )
    directory = folder / ".pond-adoption"
    require(not directory.is_symlink(), "Invalid recovery directory")
    action = req["action"][6:]
    with h.lock(folder):
        if not directory.exists():
            require(action == "prepare", "No active adoption record")
            runtime = h.Docker(
                folder, {"installation": uuid.uuid4().hex, "adoptedCompose": {"name": project}}
            )
            record = stage(h, runtime, req, req["target"], directory)
        else:
            record = h.read(directory / "record.json")
        state = record["state"]
        require(
            (state["url"], state["adoptedCompose"]["name"], state["sourceVolume"], record["sourceImage"])
            == (req["url"], project, volume, req["sourceImage"]),
            "Adoption identity differs from the recorded operation",
        )
        runtime = h.Docker(folder, state)
        stable_source(folder, record)
        phase = record["phase"]
        target = state["current"]

        def mark(value):
            record["phase"] = value
            h.save(directory / "record.json", record)

        if action == "prepare" and phase == "restored":
            source_info(runtime, req)
            existing_env = folder / "pond.env"
            if existing_env.exists():
                require(
                    digest(existing_env) == record["envHash"],
                    "Recovery found a different managed environment",
                )
                os.replace(existing_env, directory / "prepared.env")
            os.rename(directory, folder / (".pond-adoption-restored-" + state["installation"]))
            runtime = h.Docker(
                folder, {"installation": uuid.uuid4().hex, "adoptedCompose": {"name": project}}
            )
            record = stage(h, runtime, req, req["target"], directory)
            state = record["state"]
            target = state["current"]
            phase = record["phase"]
        if action == "prepare":
            require(
                req["target"]["digest"] == target["digest"] and phase == "prepared",
                "Interrupted preparation requires abort",
            )
        elif action in ("fence", "open"):
            expected = (
                ("prepared", "fencing", "fenced") if action == "fence" else ("fenced", "opening", "open")
            )
            require(phase in expected, "Invalid adoption phase")
            require(
                digest(folder / "pond.env") == record["envHash"],
                "Managed environment differs from the verified source",
            )
            runtime.require_idle(volume)
            fenced = action == "fence"
            current = (folder / "compose.yaml").read_bytes()
            legacy_compose = hashlib.sha256(current).hexdigest() == record["composeHash"]
            if legacy_compose:
                require(phase in ("prepared", "fencing"), "Unexpected legacy Compose file")
            else:
                require(phase != "prepared", "Legacy Compose file changed")
                spec = json.loads(current)
                require(
                    spec == h.compose(state, target, True)
                    or (phase in ("opening", "open") and spec == h.compose(state, target, False)),
                    "Managed Compose file differs from the recorded adoption",
                )
            already_open = False
            if phase == "opening":
                compare_source(runtime, record)
                if runtime.docker(*runtime.compose_args, "ps", "-q", "mailbox"):
                    runtime.inspect(target)
                    report = json.loads(runtime.admin("status", "--json"))
                    require(
                        report["installation"] == state["installation"] and report["health"].get("ok"),
                        "Cannot establish candidate health while resuming opening",
                    )
                    already_open = not report["health"].get("fenced", False)
                    if already_open:
                        require(
                            spec == h.compose(state, target, False),
                            "Route and active candidate fence disagree",
                        )
                else:
                    # Re-prove an offline candidate under a fence; possible new writes require reconciliation.
                    runtime.serve(target, True)
            if not fenced and phase in ("opening", "fenced") and not already_open:
                runtime.inspect(target)
                verify_environment(runtime, record)
                verify_fence(runtime, state, target, record)
                compare_source(runtime, record)
            if phase != ("fenced" if fenced else "open") and not already_open:
                mark("fencing" if fenced else "opening")
                if not fenced:
                    h.save(folder / "state.json", state)
                runtime.serve(target, fenced)
            verify_environment(runtime, record)
            if fenced:
                verify_fence(runtime, state, target, record)
                compare_source(runtime, record)
            else:
                runtime.verify(state, target, False)
            mark("fenced" if fenced else "open")
        elif action == "abort":
            require(
                phase in ("preparing", "prepared", "fencing", "fenced", "aborting", "restored"),
                "Opening may have admitted writes; automatic legacy rollback is unsafe",
            )
            require(
                runtime.docker("image", "inspect", "--format", "{{.Id}}", record["sourceRef"])
                == record["sourceImage"],
                "Restore the recorded source image before rollback",
            )
            if phase != "restored":
                mark("aborting")
                current = (folder / "compose.yaml").read_bytes()
                if hashlib.sha256(current).hexdigest() != record["composeHash"]:
                    require(
                        json.loads(current) == h.compose(state, target, True),
                        "Unexpected Compose file during rollback",
                    )
                    runtime.stop()
                h.atomic(folder / "compose.yaml", (directory / "legacy-compose").read_bytes())
                runtime.check_volume_users(volume)
                if not runtime.docker("ps", "-q", "--filter", "volume=" + volume):
                    if "snapshot" in record:
                        compare_source(runtime, record)
                    else:
                        # Preparation failed before a verified snapshot existed. Require the exact stopped
                        # original container and original data; never let Compose create replacement storage.
                        source_info(runtime, req)
                        runtime.docker("volume", "inspect", volume)
                        source = current_original(runtime, record)
                        require(
                            source["schema"] == 5 and "mailbox-token" in source["protected"],
                            "Missing original schema or protected legacy credential",
                        )
                    runtime.docker(
                        *runtime.compose_args, "up", "-d", "--no-build", "--pull", "never", "mailbox"
                    )
                verify_legacy(runtime, record)
                mark("restored")
        elif action != "inspect":
            raise ValueError("Unknown adoption operation")
        return {
            "phase": record["phase"],
            "installation": state["installation"],
            "project": project,
            "folder": str(folder),
            "sourceVolume": volume,
            "volume": target["volume"],
            "digest": target["digest"],
        }
