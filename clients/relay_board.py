"""Post short messages to a board-capable Pond from an admitted agent session."""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import socket
import uuid

from relay_client import (
    EditKeys,
    Refused,
    RelayError,
    Unreachable,
    check_trusted_dir,
    check_trusted_file,
    ensure_private_dir,
)

POST_ID = re.compile(r"p_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def origin(env, override=None):
    codex = env.get("CODEX_THREAD_ID")
    claude = env.get("CLAUDE_CODE_SESSION_ID") or env.get("CLAUDE_SESSION_ID")
    session = override or env.get("HOOK_BOARD_SESSION") or codex or claude
    if not isinstance(session, str) or not session.strip():
        raise RelayError("Supply the posting session with --session or HOOK_BOARD_SESSION.")
    agent = "codex" if codex else "claude" if claude else "agent"
    return {"agent": agent, "machine": socket.gethostname(), "session": session}


def require_board(client):
    if client.local or not client.has_feature("board"):
        raise RelayError("The board needs a Pond that advertises the board feature (1.18.0 or newer).")


class BoardKeys(EditKeys):
    """Reuse the private ask key directory, isolating board records by post, source and session."""

    @contextlib.contextmanager
    def _locked(self):
        ensure_private_dir(self.dir)
        check_trusted_dir(self.dir)
        path = self.dir / "board-operations.lock"
        check_trusted_file(path)
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def begin(self, source, session, route, payload):
        # Hash the complete user operation. Pending files retain no message or answer text.
        identity = json.dumps(
            [source, session, route, payload], sort_keys=True, separators=(",", ":"), ensure_ascii=True
        )
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        path = self.dir / ("board-pending-" + digest + ".json")
        with self._locked():
            record = self._read(path)
            if record is None:
                if path.exists():
                    raise RelayError(
                        "The saved board request is unreadable. Its identity must be recovered before retrying."
                    )
                record = {"operationId": str(uuid.uuid4())}
                if route == "/posts":
                    record["key"] = secrets.token_urlsafe(32)
                self._write(path, record)
        return path, record

    def finish(self, path, pending, post=None, source=None, session=None):
        with self._locked():
            if post is not None:
                destination = self._post_path(post)
                saved = {"key": pending["key"], "source": source, "session": session}
                existing = self._read(destination)
                if existing is not None and any(existing.get(k) != v for k, v in saved.items()):
                    raise RelayError("The Pond returned an id that belongs to a different board post.")
                if existing is None:
                    self._write(destination, saved)
            # A concurrent retry can finish after another caller started a new operation.
            if self._read(path) == pending:
                path.unlink()

    def _post_path(self, post):
        if not isinstance(post, str) or not POST_ID.fullmatch(post):
            raise RelayError("Invalid board post id.")
        return self.dir / (post + ".json")

    def record(self, post, source, session):
        record = self._read(self._post_path(post)) or {}
        if record.get("source") != source or record.get("session") != session or not record.get("key"):
            raise RelayError("This session has no posting key for that post on the selected Pond.")
        return record


def say(client, args, *, close=False):
    if not close:
        import relay_jsonschema

        errors = relay_jsonschema.validate(args, input_schema())
        if errors:
            raise RelayError("; ".join(errors))
    project = args.get("project")
    text = args.get("text")
    if not isinstance(text, str) or not text.strip():
        raise RelayError("A post needs message text.")
    who = origin(client.env, args.get("session"))
    require_board(client)
    keys = BoardKeys(client.env)
    source = client.source_key()
    session = who["session"]
    post = args.get("post")
    payload = {"text": text}
    if "reply" in args:
        payload["reply"] = args["reply"]
    if post is None:
        if not isinstance(project, str) or not project.strip():
            raise RelayError("A new board post needs a project.")
        payload.update({"project": project, "from": who})
        for name in ("ask", "urgency"):
            if name in args:
                payload[name] = args[name]
        route = "/posts"
    else:
        if "ask" in args or "urgency" in args:
            raise RelayError("Set ask and urgency when creating the post.")
        record = keys.record(post, source, session)
        route = "/posts/" + post + "/messages"
        if close:
            payload["close"] = True
    path, pending = keys.begin(source, session, route, payload)
    body = dict(payload, operationId=pending["operationId"])
    if post is None:
        body["editKeyHash"] = keys.key_hash(pending["key"])
    else:
        body["editKey"] = record["key"]
    try:
        response = client._call("POST", route, body)
    except Refused as error:
        # Server failures and timeouts can follow a committed write. Keep their request id.
        if error.status == 400:
            keys.finish(path, pending)
        raise
    if post is None:
        created = response.get("id")
        if not isinstance(created, str) or not POST_ID.fullmatch(created):
            raise Unreachable("The Pond did not return a board post id. Retry the same message.")
        keys.finish(path, pending, created, source, session)
        return {"id": created, "openUrl": "hook://p/" + created}
    keys.finish(path, pending)
    return {"id": post, "openUrl": "hook://p/" + post}


def arguments(sub):
    say = sub.add_parser("say", help="send the owner a short message from this session")
    say.add_argument("project")
    say.add_argument("message")
    say.add_argument("--session", help="posting session if the harness does not supply one")
    say.add_argument("--post", help="follow up on an existing board post")
    say.add_argument("--ask", help="link a related ask on this Pond")
    say.add_argument("--urgency", choices=("now", "normal"))
    reply = say.add_mutually_exclusive_group()
    reply.add_argument("--yesno", action="store_true")
    reply.add_argument("--choice", action="append")
    reply.add_argument("--date", action="store_true")
    reply.add_argument("--text", action="store_true", help="ask for a written reply")
    reply.add_argument("--reply-json", metavar="JSON", help="a structured reply control")
    say.add_argument("--min", dest="minimum", metavar="YYYY-MM-DD")
    say.add_argument("--max", dest="maximum", metavar="YYYY-MM-DD")
    say.add_argument("--multi", action="store_true")


def cli_post(args):
    body = {"project": args.project, "text": args.message}
    for name in ("post", "ask", "session", "urgency"):
        value = getattr(args, name)
        if value is not None:
            body[name] = value
    if args.multi and not args.choice:
        raise RelayError("--multi requires --choice.")
    if (args.minimum or args.maximum) and not args.date:
        raise RelayError("--min and --max require --date.")
    if args.reply_json is not None:
        try:
            body["reply"] = json.loads(args.reply_json)
        except ValueError:
            raise RelayError("--reply-json expects a JSON reply control.") from None
    elif args.choice:
        body["reply"] = {"kind": "choice", "choices": args.choice, "multi": args.multi}
    elif args.date:
        body["reply"] = {"kind": "date"}
        if args.minimum:
            body["reply"]["min"] = args.minimum
        if args.maximum:
            body["reply"]["max"] = args.maximum
    elif args.yesno or args.text:
        body["reply"] = {"kind": "yesno" if args.yesno else "text"}
    return body


def input_schema():
    from pathlib import Path

    return json.loads(
        (Path(__file__).resolve().parents[1] / "schema" / "post.v1.json").read_text(encoding="utf-8")
    )


def status(client, post, session=None):
    require_board(client)
    session = origin(client.env, session)["session"]
    record = BoardKeys(client.env).record(post, client.source_key(), session)
    path = "/posts/" + post
    result = client._call("GET", path, headers={"X-Hook-Edit-Key": record["key"]})
    events = list(result.get("events", []))
    cursor = result.get("next")
    while cursor is not None:
        if not events or type(cursor) is not int or cursor != events[-1].get("seq"):
            raise Unreachable("The Pond returned an invalid board history cursor.")
        page = client._call("GET", path + "?after=" + str(cursor), headers={"X-Hook-Edit-Key": record["key"]})
        batch = page.get("events")
        if not isinstance(batch, list) or not batch or batch[0].get("seq", 0) <= cursor:
            raise Unreachable("The Pond returned an invalid board history page.")
        events.extend(batch)
        cursor = page.get("next")
    return {**result, "events": events, "next": None}


def answer_line(post, project, excerpt, event, *, prompt=False):
    from relay_client import answer_value, session_label, session_text

    answer = event["answer"]
    value = answer.get("date") or answer_value(answer)
    # A hook must fit even when a long non-ASCII answer is JSON-escaped by its harness.
    cap = 480 if prompt else 8000
    line = (
        f"Hook: [{post}] {session_label(project, 60)} · post {session_text(excerpt, 60)}"
        f" — owner: {session_text(value, cap)}"
    )
    return line + f" (full answer: hook status {post} --json)" if prompt and len(value) > cap else line


def wait(client, post, *, timeout, interval, after, out, err, sleep, monotonic):
    from relay_client import Refused

    deadline = monotonic() + timeout
    delay = max(1, interval if interval is not None else 20)
    record = BoardKeys(client.env).record(post, client.source_key(), origin(client.env)["session"])
    detail = None
    cursor = after
    while True:
        try:
            if detail is None:
                detail = status(client, post)
                cursor = max(after, detail["turnSeq"] - 1)
            batch = client._call(
                "POST", "/posts/poll", {"posts": [{"id": post, "editKey": record["key"], "after": cursor}]}
            )
            result = batch["posts"][0]
            for event in result["events"]:
                if event["seq"] <= cursor:
                    continue
                cursor = event["seq"]
                if event["author"] == "owner" and event["kind"] == "answer":
                    out.write(answer_line(post, detail["project"], detail["text"], event) + "\n")
                    return 0
                if event["kind"] in ("manual", "seen", "close"):
                    out.write("Post archived (" + event["kind"] + ").\n")
                    return 3
            if result.get("more"):
                continue
        except (Unreachable, Refused) as error:
            if isinstance(error, Refused) and error.status < 500:
                raise
        left = deadline - monotonic()
        if left <= 0:
            err.write("Timed out waiting for an owner answer.\n")
            return 3
        sleep(min(delay, left))


def prompt_replies(client, session, *, new, deadline, clock, fits=None):
    """Batch keyed polls for this source and session. Leave deferred events for the next prompt."""
    from relay_client import NotFound, config_dir
    from relay_replies import CursorStore

    if not session or getattr(client, "local", False):
        return [], False
    keys = BoardKeys(client.env)
    source = client.source_key()
    records = []
    for path in sorted(keys.dir.glob("p_*.json")):
        if deadline is not None and clock() >= deadline:
            return [], True
        if POST_ID.fullmatch(path.stem):
            record = keys._read(path) or {}
            if record.get("session") == session and record.get("source") == source and record.get("key"):
                records.append((path.stem, record["key"]))
    if not records:
        return [], False
    lock_wait = max(0, deadline - clock()) if deadline is not None else 2
    path = config_dir(client.env) / "board-replies-cursor.json"
    lines = []
    previous = getattr(client, "deadline", None)
    try:
        if deadline is not None:
            client.deadline = deadline if previous is None else min(deadline, previous)
        with CursorStore(path, lock_timeout=lock_wait) as cursors:
            pending = []
            for post, key in records:
                pending.append({"id": post, "editKey": key, "after": cursors.cursor(source, post) or 0})
            # After retention expiry, one stale id must not hide replies on still-live posts.
            batches = [pending[i : i + 100] for i in range(0, len(pending), 100)]
            while batches:
                if deadline is not None and clock() >= deadline:
                    return lines, True
                batch = batches.pop(0)
                try:
                    response = client._call("POST", "/posts/poll", {"posts": batch})
                except NotFound:
                    if len(batch) > 1:
                        mid = len(batch) // 2
                        batches[0:0] = [batch[:mid], batch[mid:]]
                    continue
                requested = {item["id"]: item for item in batch}
                for group in response["posts"]:
                    request = requested.get(group["id"])
                    if request is None:
                        continue
                    after = request["after"]
                    for event in group["events"]:
                        seq = event.get("seq")
                        if type(seq) is not int or seq <= after:
                            raise Unreachable("The Pond returned an invalid board reply cursor.")
                        if event.get("author") == "owner" and event.get("kind") == "answer":
                            line = answer_line(
                                group["id"], group["project"], group["text"], event, prompt=True
                            )
                            if fits is not None and not fits(lines + [line]):
                                if new:
                                    cursors.save()
                                return lines, True
                            lines.append(line)
                        after = seq
                        if new:
                            cursors.set_cursor(source, group["id"], after)
                    if new and after != request["after"]:
                        cursors.save()
                    if group.get("more") and after > request["after"]:
                        batches.append([{**request, "after": after}])
    except (Unreachable, Refused):
        return lines, True
    finally:
        client.deadline = previous
    return lines, False
