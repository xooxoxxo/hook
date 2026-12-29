"""Run the bundled, fixed management program over OpenSSH. Request data travels on stdin."""
import json
from pathlib import Path
import re
import shlex
import subprocess


def host_name(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9][a-zA-Z0-9.-]*", value):
        raise ValueError("Use an SSH alias, hostname or user@host without spaces or options")
    return value


# Helper modules the fixed program imports for some actions, sent in the same `-c` text.
BUNDLED = (("adopt-", "pond_adoption"), ("private-", "pond_private"))


def program(action):
    """The source run on the host: pond_host.py, after the helper module its action needs."""
    here = Path(__file__).parent
    source = (here / "pond_host.py").read_text()
    for prefix, module in BUNDLED:
        if action.startswith(prefix):
            helper = (here / (module + ".py")).read_text()
            source = ("import sys, types\nm=types.ModuleType(" + repr(module) + ")\n"
                      "sys.modules[m.__name__]=m\nexec(" + repr(helper) + ",m.__dict__)\nexec(" + repr(source) + ")")
    return source


def payload_with_files(payload):
    here = Path(__file__).parent
    return dict(payload, template=(here / "pond-compose.json").read_text(),
                private_template=(here / "pond-compose-private.json").read_text(),
                private_serve=(here / "pond-serve-private.json").read_text())


class TransportError(ValueError):
    """SSH itself failed or the reply was unreadable: the host may not have answered at all."""


class DroppedConnection(TransportError):
    """SSH could not connect, lost the connection or timed out. A later try can work."""


# A poll only reads a small file. One that hangs on a dead connection must not hold up the next.
POLL_TIMEOUT = 60


def request(host, payload):
    source = program(payload.get("action", ""))
    command = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
               "-o", "ConnectTimeout=12", "--", host_name(host), "python3 -c " + shlex.quote(source)]
    try:
        process = subprocess.run(command, input=json.dumps(payload_with_files(payload)), capture_output=True, text=True,
                                 timeout=POLL_TIMEOUT if payload.get("action") == "worker" else 1100)
    except (OSError, subprocess.SubprocessError) as exc:
        kind = DroppedConnection if isinstance(exc, subprocess.TimeoutExpired) else TransportError
        raise kind("SSH did not complete. Check the host, then run pond status") from None
    if process.returncode:
        # 255 is ssh's own exit status; anything else is the remote program's.
        kind = DroppedConnection if process.returncode == 255 else TransportError
        raise kind("SSH failed. Check the host key, SSH access and remote Python 3")
    try:
        envelope = json.loads(process.stdout)
    except ValueError:
        raise TransportError("The SSH host returned an unreadable reply") from None
    if "error" in envelope:
        raise ValueError(envelope["error"])
    return envelope["result"]
