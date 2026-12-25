"""The `relay` command (also linked as `hook`): post an instructable, check on it, list, resolve, read replies;
`relay hook replies` for harness hooks (relay_hook) and `relay integrations` (relay_integrations).

Exit codes: 0 ok, 1 refused / not found / bad input, 2 no config or Hook unreachable,
3 `wait` saw no owner answer before its timeout.
Standard library only; runs on Python 3.9+.

Test-only switch: RELAY_NO_AUTOLAUNCH=1 turns auto-launch off for every command, so a
test or smoke run against a temp Hook never opens the installed app.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Callable, Dict, List, Optional

# The installed support directory can be inside the signed Mac app.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import relay_replies
import relay_wait
from relay_client import (LIST_KINDS, OWNER_LABELS, UNVERIFIED_MESSAGE, VERSION, Client, EditKeys, PondTooOld, Refused,
                          RelayError, accepted_rev, answer_state, answer_value, appends_of, event_rev, instructable_of,
                          is_verified,
                          item_kind, left_words, messages, open_questions, owner_events, questions,
                          requirements_of, revision_of, session_label, session_text, session_text_cut, terminal_text)

DEFAULT_TIMEOUT = 10.0
SUBSTEPS_SENTENCE = ("A step that needs more than one action can hold `substeps`: 1 to 10 step objects "
                     "(same keys, no nesting, not on verify), shown indented and ticked one by one. "
                     "At most 60 steps and sub-steps in total.")
QUESTIONS_SENTENCE = ("Any step or sub-step (not verify) can hold a `question` {prompt, choices 0-6, multi}: "
                      "the owner answers it per step without closing the ask, so bundle related questions "
                      "into one ask. At most 20. Read the answers with relay_status, relay status or relay wait.")
BLOCKING_SENTENCE = ("A step or sub-step (not verify) can set `blocking: true` when the next steps can't "
                     "start without it: the owner can't open later steps until it is done. Use it only when "
                     "later steps fail without it, and put the reason in `warning` (at most 300 chars). "
                     "`warning` alone shows a caution above step instructions. Ask-level `warning` shows above all steps (Pond 1.6.0 or This Mac with ask-warning). A Pond that is too old refuses these keys.")
OPTIONAL_SENTENCE = ("A step or sub-step (not verify) can set `optional: true` when the owner may finish it "
                     "without doing or answering it, e.g. a feedback question or a nice-to-have; it can't "
                     "also be blocking. On a step with sub-steps it makes every sub-step optional. "
                     "A Pond that is too old refuses this key.")
REQUIRED_SENTENCE = ("`required: true` on a step keeps the owner's Done off until that step is finished "
                     "(ticked, answered, or all sub-steps); `done` on the ask lists `steps`, `reply` or `message` "
                     "(the owner messages the session) the same way; Skip always stays. Needs Pond 1.3.0.")
CHOICE_SENTENCE = ("A choice that needs the owner's words is an object {\"label\", \"text\"} (text is its field's "
                   "placeholder, at most 100 chars), never a label like \"Mix (reply what)\": the answer arrives "
                   "as \"choice: Mix · <words>\" or \"Mix · <words>\". Not in a multi question. Needs Pond 1.4.0; "
                   "on an older Pond use plain strings and say in the prompt what to write.")
FIELDS_SENTENCE = ("A step or sub-step (not verify) can hold `fields`: 1 to 20 rows {label, value, copy}, "
                   "shown as a settings table under `do`. Use it for form settings and config values instead of "
                   "listing them in `detail`; `copy: true` adds a Copy button. Labels are unique in the step, "
                   "values one line. On a Pond without the fields feature each row goes as a sub-step "
                   "(label as do, value as code) and a note says so.")
BRIEF_SENTENCE = ("Put what you would have told the owner in chat in `brief`: Markdown, up to 8000 characters, "
                  "with the why, the context and the links you used. Hook shows it as Background, and Ask about "
                  "this answers the owner's questions from it. A correction sends it again. On a Pond without "
                  "the brief feature the ask goes without it and a note says so.")
FILES_SENTENCE = ("When the owner should read a document, write it as a Markdown file and point to it with "
                  "`file` on a step or sub-step (not verify), or with a link that has `path` instead of `url`: "
                  "an absolute path (/... or ~/...) on the owner's Mac, which Hook opens rendered. Keep `do` to "
                  "one action and `detail` to a few lines; never paste a whole document into an ask. "
                  "A Pond that is too old refuses these keys.")


# The core rules for a complete ask. relay_post, relay_amend and relay_append carry them in their
# own descriptions, because agents read those on every call and often skip the skill.
WALKTHROUGH_RULES = ("Rules:\n"
                     "1. The ask is the full walkthrough. If you would explain more in chat than the ask holds, "
                     "it is incomplete.\n"
                     "2. Every click is a sub-step with its `url`.\n"
                     "3. Settings go in `fields`.\n"
                     "4. A secret step first says how to create the secret (sub-steps with links), then gives "
                     "the Keychain command.\n"
                     "5. One action per `do`. Values go in `code`, `url` or `fields`.")
WALKTHROUGH_SHORT = ("The ask is the whole walkthrough: each click a sub-step with its url, settings in fields, "
                     "a secret's creation steps before its Keychain command, one action per do, values in "
                     "code, url or fields.")

AMEND_SENTENCE = ("Send the whole corrected instructable: keep every step's `id` and leave ids out only on new "
                  "steps, and send the `brief` again (left out, it is removed). Only the process that posted the ask holds its edit key. The owner reviews the change "
                  "in Hook before acting on it.")
APPEND_SENTENCE = ("Add steps to the end of an open ask you posted, after the owner's answer. Nothing the owner "
                   "saw changes, so there is no review. To change a step they saw, use relay amend. If the ask is "
                   "closed, post a follow-up ask.")
REFRESH_DOCS_HELP = ("copy every document to the Pond again, even one the ask already holds (by default a "
                     "path the ask holds keeps the copy the owner saw)")
DOCS_SENTENCE = ("The documents an ask carries on the Pond: the checked copies of the files its steps and links "
                 "point at. To hand work over, name the ask id; the next agent reads the plan with "
                 "`relay docs <id> get <n>`. The agent that finishes the work runs `relay docs <id> release` once "
                 "the ask is closed. Documents also go 7 days after the ask is closed.")
OWNER_TEXT_CAP = 8000   # past it, the line names the rest: relay status <id> --json


class _ParserExit(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


# The names the CLI answers to: `relay`, and `hook` since the rename. Messages use the
# name it was run as; anything else (python3 relay_cli.py) is `relay`.
NAMES = ("relay", "hook")


def invoked_name(argv0: Optional[str]) -> str:
    name = os.path.basename(argv0 or "")
    return name if name in NAMES else "relay"


def _parser(out: Any, err: Any, prog: str = "relay", pond: bool = False) -> argparse.ArgumentParser:
    class Parser(argparse.ArgumentParser):
        """argparse that writes to the given streams and never calls sys.exit."""

        def _print_message(self, message: str, file: Any = None) -> None:
            if message:
                (out if file is sys.stdout else err).write(message)

        def exit(self, status: int = 0, message: Optional[str] = None) -> None:  # type: ignore[override]
            if message:
                err.write(message)
            raise _ParserExit(status)

    parser = Parser(prog=prog, description="Send the owner instructables through Hook and read the answers.")
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    host = sub.add_parser("host", help="configure this agent")
    enroll = host.add_subparsers(dest="action", required=True).add_parser("enroll", help="join a Pond")
    enroll.add_argument("--agent", metavar="LABEL", help="agent label for the approving device")
    if pond:
        import pond_install
        pond_install.arguments(sub)
    else:
        sub.add_parser("pond", help="install or manage a Pond over SSH")

    import relay_board
    relay_board.arguments(sub)

    post = sub.add_parser("post", help="post one instructable",
                          description=" ".join((WALKTHROUGH_SHORT, SUBSTEPS_SENTENCE, QUESTIONS_SENTENCE, BLOCKING_SENTENCE,
                                                OPTIONAL_SENTENCE, REQUIRED_SENTENCE, CHOICE_SENTENCE,
                                                FIELDS_SENTENCE, BRIEF_SENTENCE, FILES_SENTENCE)))
    post.add_argument("project")
    post.add_argument("--json", dest="json_src", required=True, metavar="FILE|-",
                      help="the instructable, from a file or - for stdin")
    status = sub.add_parser("status", help="status of one ask and the owner's answers")
    status.add_argument("id")
    status.add_argument("--json", action="store_true")
    listing = sub.add_parser("list", help="open asks")
    listing.add_argument("--json", action="store_true")
    listing.add_argument("--kind", choices=LIST_KINDS, default=None,
                         help="only plain asks, or only the bug reports Hook files (with how often each happened)")
    for name, text in (("done", "mark an ask done"), ("skip", "skip (decline) an ask")):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("id")
        cmd.add_argument("note", nargs="?")
    sub.add_parser("hook", add_help=False,
                   help="for agent harness hooks: `hook replies --format FORMAT` (always exits 0)")
    sub.add_parser("integrations", add_help=False,
                   help="install Hook into the agent harnesses on this Mac: status, sync, reinstall, "
                        "accept, diff, remove, migrate, set")
    replies = sub.add_parser("replies", help="new owner answers")
    replies.add_argument("--new", action="store_true", help="remember what was shown")
    replies.add_argument("--hook", action="store_true",
                         help="run as a UserPromptSubmit hook (the 0.12 name of `hook replies --format plain`); "
                              "always exits 0")
    wait = sub.add_parser("wait", help="wait for the owner's answer to one ask (run it in the background)")
    wait.add_argument("id")
    wait.add_argument("--timeout", type=float, default=28800.0, metavar="SECONDS",
                      help="give up after this many seconds and exit 3 (default 8 h)")
    wait.add_argument("--interval", type=float, default=None, metavar="SECONDS",
                      help="seconds between checks, at least 1 (default 2 on This Mac, 20 with a Pond)")
    wait.add_argument("--after", type=int, default=0, metavar="SEQ",
                      help="only answers after this event seq (the last seq a previous wait printed)")
    amend = sub.add_parser("amend", help="correct an open ask you posted (the owner reviews it in Hook)",
                           description=AMEND_SENTENCE)
    amend.add_argument("id")
    amend.add_argument("--reason", required=True, metavar="TEXT",
                       help="what was wrong and what changed, one line (at most 200 chars)")
    amend.add_argument("--base", type=int, default=None, metavar="REV",
                       help="the version you corrected (default: the newest, if this Mac wrote it)")
    amend.add_argument("--json", dest="json_src", default="-", metavar="FILE|-",
                       help="the whole corrected instructable, from a file or - for stdin (the default)")
    amend.add_argument("--refresh-docs", action="store_true", help=REFRESH_DOCS_HELP)
    append = sub.add_parser("append", help="add steps to the end of an open ask you posted (no review)",
                            description=APPEND_SENTENCE)
    append.add_argument("id")
    append.add_argument("--note", required=True, metavar="TEXT",
                        help="what the new steps are for, one line (at most 200 chars)")
    append.add_argument("--json", dest="json_src", default="-", metavar="FILE|-",
                        help="a JSON array of 1 to 10 steps, from a file or - for stdin (the default)")
    append.add_argument("--refresh-docs", action="store_true", help=REFRESH_DOCS_HELP)
    docs = sub.add_parser("docs", help="list, read or release the documents an ask carries on the Pond",
                          description=DOCS_SENTENCE)
    docs.add_argument("id")
    docs.add_argument("--json", action="store_true", help="the list as JSON")
    action = docs.add_subparsers(dest="docs_action", metavar="<action>")
    get = action.add_parser("get", help="print document n, checked against its fingerprint")
    get.add_argument("n", type=int)
    get.add_argument("-o", dest="output", metavar="FILE",
                     help="write it to FILE instead, a new file: never over an existing file or link")
    action.add_parser("release", help="let the Pond delete the documents of a closed ask")
    return parser


class _Ctx:
    def __init__(self, stdin: Any, out: Any, err: Any, factory: Callable[..., Any],
                 env: Optional[Dict[str, str]] = None) -> None:
        self.stdin, self.out, self.err, self.factory = stdin, out, err, factory
        self.env = env

    def say(self, line: str) -> None:
        self.out.write(line + "\n")


def resolved_by(events: list) -> Optional[str]:
    """Actor of the last resolved/declined event; None when a reopen came after it."""
    for event in reversed(events or []):
        if not isinstance(event, dict):
            continue
        if event.get("kind") == "reopened":
            return None
        if event.get("kind") in ("resolved", "declined"):
            actor = event.get("actor")
            return actor if isinstance(actor, str) else None
    return None


def problems(detail: dict) -> List[Dict[str, Any]]:
    """The owner's problem reports: [{"id", "step", "note", "rev", "at"}], oldest first."""
    events = detail.get("events") if isinstance(detail.get("events"), list) else []
    found: List[Dict[str, Any]] = []
    for event in events:
        if not isinstance(event, dict) or event.get("kind") != "problem" or event.get("actor") != "owner":
            continue
        try:
            body = json.loads(event.get("text") or "")
        except (TypeError, ValueError):
            body = None
        body = body if isinstance(body, dict) else {}
        found.append({"id": body.get("id"), "step": body.get("step"), "note": body.get("note"),
                      "rev": event_rev(event), "at": event.get("at")})
    return found


def format_status(detail: dict) -> list:
    """`relay status`: owner text and answers quoted on one line each (session_text), so nothing
    the owner or an ask says can pass for a line of its own."""
    item = detail.get("item") if isinstance(detail.get("item"), dict) else {}
    ask = item.get("id")
    events = detail.get("events") if isinstance(detail.get("events"), list) else []
    status = item.get("status") or "?"
    title = session_text(item["title"], 120) if item.get("title") else "?"
    where = f"{session_label(item.get('projectId') or '?', 60)} · {title}"
    by = None if status == "open" else resolved_by(events)
    lines = [f"{status} (by {by}) · {where}" if by else f"{status} · {where}"]
    current = revision_of(detail)
    if current is not None and current["rev"] > 1:
        lines.append(f"version {current['rev']}, accepted by the owner: version {accepted_rev(detail)}")
    for event in events:
        if not isinstance(event, dict) or event.get("actor") != "owner":
            continue
        at = session_label(event.get("at") or "?", 40)
        if event.get("kind") == "problem":
            continue
        if event.get("kind") == "accepted":
            lines.append(f"{at} accepted version {event_rev(event)}")
            continue
        if event.get("kind") == "message" and not is_verified(event):
            lines.append(f"{at} {UNVERIFIED_MESSAGE}: {session_text_cut(event.get('text') or '', OWNER_TEXT_CAP, ask)}")
            continue
        if event.get("kind") == "moved":
            lines.append(f"{at} Moved to {session_label(event.get('text') or '?', 60)} by the owner")
            continue
        label = OWNER_LABELS.get(event.get("kind"))
        if label is None:
            continue
        text = event.get("text") or ""
        lines.append(f"{at} {label}: {session_text_cut(text, OWNER_TEXT_CAP, ask)}" if text else f"{at} {label}")
    for problem in problems(detail):
        lines.append(f"{session_label(problem['at'] or '?', 40)} problem on step "
                     f"{session_label(problem['step'] or '?', 20)} (version {problem['rev']}), quoted: "
                     f"{session_text_cut(problem['note'], OWNER_TEXT_CAP, ask)}")
    asked = questions(instructable_of(detail))
    given, earlier = answer_state(detail)
    if asked:
        open_paths = open_questions(detail, given)
        lines.append(f"Answers ({len(asked) - len(open_paths)} of {len(asked)}):")
        for path, question in asked.items():
            prompt = str(question.get("prompt") or "").strip().split("\n")[0]
            lines.append(f"  {path}  {session_text(prompt, 120)}")
            if path in given:
                answer = given[path]
                note = f" (version {answer['rev']}, an earlier question)" if answer["stale"] else ""
                lines.append("     " + session_text_cut(answer_value(answer), OWNER_TEXT_CAP, ask) + note)
        if open_paths:
            lines.append("Unanswered: " + ", ".join(open_paths))
    left = requirements_line(detail)
    if left is not None:
        lines.append(left)
    if earlier:
        lines.append("Answers to steps this version no longer has (they don't count):")
        for answer in earlier:
            lines.append(f"  {session_label(answer['step'], 20)} (version {answer['rev']}, step id "
                         f"{session_label(answer['id'], 40)})  " + session_text_cut(answer_value(answer), OWNER_TEXT_CAP, ask))
    return lines


def requirements_line(detail: dict) -> Optional[str]:
    """"Left before Done: step 2, the reply, a message" or "Ready for Done" from the item's
    `requirements` (Pond 1.3.0); None for an ask without requirements or on an older Pond."""
    requirements = requirements_of(detail)
    if requirements is None:
        return None
    if requirements["ready"]:
        return "Ready for Done"
    words = left_words(requirements["left"])
    return "Left before Done: " + ", ".join(words) if words else None


def _answer_json(answer: Dict[str, Any], *keys: str) -> Dict[str, Any]:
    value = {k: v for k, v in answer.items() if k in ("picked", "text", "at", "rev") + keys}
    value["verified"] = is_verified(answer)
    return value


def answers_json(detail: dict) -> Dict[str, Any]:
    """{"answers": {path: {picked|text, at, rev, stale, verified}}, "unanswered": [path, ...],
    "earlier": [{id, step, picked|text, at, rev, verified}, ...]} for status --json and MCP.
    `stale`: the owner answered an earlier version of the question; `verified`: the answer came
    with Hook's owner key or from Telegram; `earlier`: answers to steps the current version no
    longer has (by step id, with the path the owner answered), which never count."""
    given, earlier = answer_state(detail)
    return {"answers": {path: _answer_json(a, "stale") for path, a in given.items()},
            "unanswered": open_questions(detail, given),
            "earlier": [_answer_json(a, "id", "step") for a in earlier]}


def revision_json(detail: dict, editable: bool) -> Dict[str, Any]:
    """The version fields of status --json and relay_status: rev, hash, acceptedRev, the current
    instructable (with step ids), the owner's problem reports, and whether this Mac can correct it."""
    current = revision_of(detail)
    return {"rev": current["rev"] if current is not None else 1,
            "hash": current["hash"] if current is not None else None,
            "acceptedRev": accepted_rev(detail), "instructable": instructable_of(detail),
            "problems": problems(detail), "editable": editable}


def is_editable(ask_id: Any, env: Optional[Dict[str, str]] = None) -> bool:
    """Is there an edit-key file for this ask on this Mac? An unreadable folder counts as no."""
    try:
        record = EditKeys(env).load(str(ask_id or ""))
    except RelayError:
        return False
    return record is not None and isinstance(record.get("key"), str)


def _status_json(detail: dict, editable: bool = False) -> Dict[str, Any]:
    item = detail.get("item") if isinstance(detail.get("item"), dict) else {}
    events = detail.get("events") if isinstance(detail.get("events"), list) else []
    status = item.get("status")
    return {"id": item.get("id"), "status": status,
            "resolvedBy": resolved_by(events) if status != "open" else None,
            "project": item.get("projectId"), "title": item.get("title"),
            "ownerEvents": owner_events_json(events), "messages": messages(detail),
            "requirements": requirements_of(detail), **answers_json(detail), **revision_json(detail, editable),
            "appends": appends_of(detail)}


def owner_events_json(events: Any) -> List[Dict[str, Any]]:
    """ownerEvents of status --json and relay_status: {kind, text, at} for each owner act
    (relay_client.OWNER_EVENT_KINDS; never Pond 1.3.0's progress)."""
    return [{"kind": e.get("kind"), "text": e.get("text"), "at": e.get("at")} for e in owner_events(events)]


def _read_json(src: str, stdin: Any) -> Any:
    """--json - or --json FILE, decoded as utf-8-sig so a BOM is accepted."""
    try:
        if src == "-":
            buffer = getattr(stdin, "buffer", None)
            if buffer is not None:
                text = buffer.read().decode("utf-8-sig")
            else:
                text = stdin.read()
                text = text[1:] if text.startswith("\ufeff") else text
        else:
            with open(src, encoding="utf-8-sig") as fh:
                text = fh.read()
    except UnicodeDecodeError:
        raise RelayError("--json input isn't UTF-8") from None
    except OSError as exc:
        raise RelayError(f"can't read {src}: {exc.strerror}") from None
    try:
        return json.loads(text)
    except ValueError as exc:
        raise RelayError(f"--json input isn't valid JSON: {exc}") from None


def _read_instructable(src: str, stdin: Any) -> Dict[str, Any]:
    obj = _read_json(src, stdin)
    if not isinstance(obj, dict):
        raise RelayError("--json input must be a JSON object")
    return obj


def print_notes(res: Dict[str, Any], err: Any) -> None:
    """One `note: <field> not copied to the Pond: <reason>` line on stderr per document Hook
    could not copy (relay_docs), per step whose fields went as sub-steps (relay_fields), and when
    a Pond without the brief feature got the ask without its brief; then
    one `hint: <path>: <advice>` line per relay_lint hint, which never stops the ask."""
    notes = res.get("notes") if isinstance(res.get("notes"), list) else []
    for line in notes:
        err.write(f"note: {line}\n")
    hints = res.get("hints") if isinstance(res.get("hints"), list) else []
    for line in hints:
        err.write(f"hint: {line}\n")


def _cmd_say(args: argparse.Namespace, ctx: _Ctx) -> int:
    import relay_board
    body = relay_board.cli_post(args)
    result = relay_board.say(ctx.factory(autolaunch=False, timeout=DEFAULT_TIMEOUT), body)
    ctx.say(result["id"])
    ctx.say(result["openUrl"])
    return 0


def _cmd_post(args: argparse.Namespace, ctx: _Ctx) -> int:
    instructable = _read_instructable(args.json_src, ctx.stdin)
    res = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT).post(args.project, instructable)
    print_notes(res, ctx.err)
    item = res.get("item") if isinstance(res.get("item"), dict) else {}
    ctx.say(("deduped " if res.get("deduped") else "posted ") + str(item.get("id")))
    if res.get("openUrl"):
        ctx.say("open " + str(res["openUrl"]))
    return 0


def _cmd_status(args: argparse.Namespace, ctx: _Ctx) -> int:
    client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
    if args.id.startswith("p_"):
        import relay_board
        detail = relay_board.status(client, args.id)
        if args.json:
            ctx.say(json.dumps(detail, ensure_ascii=False, indent=2))
        else:
            ctx.say(f"{session_label(detail['project'], 60)} · {detail['state']}")
            for event in detail.get("events", []):
                if event.get("kind") == "answer" and event.get("author") == "owner":
                    ctx.say(relay_board.answer_line(args.id, detail["project"], detail["text"], event))
                elif event.get("text"):
                    ctx.say(session_label(event["author"], 20) + ": " + session_text(event["text"], 1000))
        return 0
    detail = client.get(args.id)
    if args.json:
        editable = is_editable(args.id.strip(), getattr(client, "env", ctx.env))
        ctx.say(json.dumps(_status_json(detail, editable), ensure_ascii=False, indent=2))
    else:
        for line in format_status(detail):
            ctx.say(line)
    return 0


def _urgency(item: Dict[str, Any]) -> str:
    payload = item.get("payload") if isinstance(item.get("payload"), dict) else {}
    instructable = payload.get("instructable") if isinstance(payload.get("instructable"), dict) else {}
    urgency = instructable.get("urgency")
    return urgency if isinstance(urgency, str) and urgency else "today"


def bug_count(item: Dict[str, Any]) -> Optional[int]:
    """How often a bug report's crash happened (Pond 1.2.0); None for a plain ask."""
    bug = item.get("bug") if isinstance(item.get("bug"), dict) else {}
    count = bug.get("count")
    return count if isinstance(count, int) and not isinstance(count, bool) else None


def _cmd_list(args: argparse.Namespace, ctx: _Ctx) -> int:
    client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
    items = client.list("open", 36500) if args.kind is None else client.list("open", 36500, kind=args.kind)
    if args.json:
        ctx.say(json.dumps(items, ensure_ascii=False, indent=2))
        return 0
    for item in items:
        count = bug_count(item)
        head = f"bug ×{count}" if item_kind(item) == "bug" and count is not None else (
            "bug" if item_kind(item) == "bug" else _urgency(item))
        ctx.say(f"{item.get('id')} {head} {item.get('projectId') or '?'} · {item.get('title') or '?'}")
    return 0


def _resolve(args: argparse.Namespace, ctx: _Ctx, verdict: str, word: str) -> int:
    client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
    detail = client.get(args.id)
    item = detail.get("item") if isinstance(detail.get("item"), dict) else {}
    status = item.get("status")
    if status and status != "open":
        # A mailbox would resolve a finished ask again; say who finished it instead.
        by = resolved_by(detail.get("events") if isinstance(detail.get("events"), list) else [])
        ctx.say(f"already {status} (by {by}) {args.id}" if by else f"already {status} {args.id}")
        return 0
    res = client.resolve(args.id, verdict, args.note)
    done = res.get("item") if isinstance(res.get("item"), dict) else {}
    ctx.say(f"{word} {done.get('id') or args.id}")
    return 0


def _cmd_done(args: argparse.Namespace, ctx: _Ctx) -> int:
    if args.id.startswith("p_"):
        import relay_board
        result = relay_board.say(ctx.factory(autolaunch=False, timeout=DEFAULT_TIMEOUT),
                                {"post": args.id, "text": args.note or "Done"}, close=True)
        ctx.say("Closed " + result["id"])
        return 0
    return _resolve(args, ctx, "done", "done")


def _cmd_skip(args: argparse.Namespace, ctx: _Ctx) -> int:
    return _resolve(args, ctx, "declined", "skipped")


def _cmd_replies(args: argparse.Namespace, ctx: _Ctx) -> int:
    if not args.hook:
        client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
        return relay_replies.run(client, new=args.new, hook=False, session_id=None, out=ctx.out, err=ctx.err)
    # The 0.12 hook, now an alias of `hook replies --format plain`: never auto-launch, 2 s budget,
    # nothing on stdout on failure, always exit 0.
    import relay_hook
    return relay_hook.run_alias(new=args.new, stdin=ctx.stdin, out=ctx.out, err=ctx.err, client_factory=ctx.factory)


def _cmd_wait(args: argparse.Namespace, ctx: _Ctx) -> int:
    # Never auto-launch: the wait can outlive a quit Hook, and an unreachable source is retried.
    client = ctx.factory(autolaunch=False, timeout=DEFAULT_TIMEOUT)
    return relay_wait.run(client, args.id, timeout=args.timeout, interval=args.interval, after=args.after,
                          out=ctx.out, err=ctx.err, edit_keys=EditKeys(getattr(client, "env", ctx.env)))


def change_summary(revision: Any) -> str:
    """"changed: step 3, verify; added: step 4" from an amend result's revision, or ""."""
    revision = revision if isinstance(revision, dict) else {}

    def paths(key: str, field: str = "path") -> List[str]:
        entries = revision.get(key) if isinstance(revision.get(key), list) else []
        return [str(e.get(field)) for e in entries if isinstance(e, dict) and e.get(field) is not None]

    def steps(found: List[str]) -> List[str]:
        return [("step " if len(found) == 1 else "steps ") + ", ".join(found)] if found else []

    top = [str(t) for t in revision.get("top") or [] if isinstance(t, str)]
    moved = [f"step {e.get('from')} → {e.get('to')}" for e in revision.get("moved") or []
             if isinstance(e, dict)]
    parts = []
    for label, found in (("changed", steps(paths("changed")) + top), ("added", steps(paths("added"))),
                         ("removed", steps(paths("removed"))), ("moved", moved)):
        if found:
            parts.append(f"{label}: " + ", ".join(found))
    return "; ".join(parts)


def _cmd_amend(args: argparse.Namespace, ctx: _Ctx) -> int:
    instructable = _read_instructable(args.json_src, ctx.stdin)
    client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
    keys = EditKeys(getattr(client, "env", ctx.env))
    res = client.amend(args.id, args.reason, instructable, args.base, edit_keys=keys, refresh_docs=args.refresh_docs)
    print_notes(res, ctx.err)
    revision = res.get("revision") if isinstance(res.get("revision"), dict) else {}
    summary = change_summary(revision)
    ctx.say(f"corrected {args.id.strip()} → version {revision.get('rev', '?')}"
            + (f" ({summary})" if summary else "")
            + ". The owner must review it in Hook before acting.")
    if res.get("warning"):
        ctx.err.write(f"warning: {res['warning']}\n")
    return 0


def _cmd_append(args: argparse.Namespace, ctx: _Ctx) -> int:
    steps = _read_json(args.json_src, ctx.stdin)
    if not isinstance(steps, list) or not steps:
        raise RelayError("--json input must be a JSON array of steps (1 to 10)")
    client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
    keys = EditKeys(getattr(client, "env", ctx.env))
    res = client.append(args.id, args.note, steps, edit_keys=keys, refresh_docs=args.refresh_docs)
    print_notes(res, ctx.err)
    added = res.get("added") if isinstance(res.get("added"), list) else []
    count = len(added) or len(steps)
    ctx.say(f"added {count} {'step' if count == 1 else 'steps'} to {args.id.strip()} → version {res.get('rev', '?')}")
    if res.get("warning"):
        ctx.err.write(f"warning: {res['warning']}\n")
    return 0


class _UsageError(RelayError):
    exit_code = 2


def _write_new(path: str, data: bytes) -> None:
    """Writes `data` to a new file at `path`: never over an existing file, never through a link
    (O_EXCL). A failed write leaves no file behind."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        raise RelayError(f"{path} already exists; nothing was written") from None
    except OSError as exc:
        raise RelayError(f"can't write {path}: {exc.strerror}") from None
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
    except BaseException as exc:     # Ctrl-C too: never a partial file
        try:
            os.unlink(path)
        except OSError:
            pass
        if isinstance(exc, OSError):
            raise RelayError(f"can't write {path}: {exc.strerror}") from None
        raise


def _cmd_docs(args: argparse.Namespace, ctx: _Ctx) -> int:
    if args.json and args.docs_action is not None:
        raise _UsageError("--json goes with the list (docs <id> --json), not with get or release")
    client = ctx.factory(autolaunch=True, timeout=DEFAULT_TIMEOUT)
    ask_id = args.id.strip()
    if args.docs_action == "release":
        count = client.release_docs(ask_id)
        ctx.say(f"released {count} {'document' if count == 1 else 'documents'} of {ask_id}")
        return 0
    if args.docs_action == "get":
        found = client.read_doc(ask_id, args.n)
        data = found["text"].encode("utf-8")    # the exact bytes the Pond sent
        # Which document n named (a correction can renumber them): on stderr, never on piped stdout.
        read_line = f"read {found['field']} {session_text(found['path'], 500)}\n"
        if args.output is not None:
            _write_new(args.output, data)
            ctx.err.write(read_line)
            return 0
        if ctx.out.isatty():
            ctx.err.write(read_line)
            ctx.out.write(terminal_text(found["text"]))
            return 0
        buffer = getattr(ctx.out, "buffer", None)
        if buffer is None:
            ctx.out.write(data.decode("utf-8"))
            return 0
        ctx.out.flush()
        buffer.write(data)
        buffer.flush()
        return 0
    entries = client.docs(ask_id)
    if args.json:
        ctx.say(json.dumps(entries, ensure_ascii=False, indent=2))
        return 0
    if not entries:
        ctx.say(f"no documents in ask {ask_id}")
    for entry in entries:
        ctx.say(f"{entry['n']}  {entry['field']}  {session_text(entry['path'], 500)}  "
                f"{entry['bytes']} {'byte' if entry['bytes'] == 1 else 'bytes'}  {entry['sha256'][:12]}")
    return 0


def _cmd_host(args, ctx):
    import pond_enroll
    import getpass
    return pond_enroll.enroll(args.agent or getpass.getuser(), ctx.env, ctx.out)


COMMANDS: Dict[str, Callable[[argparse.Namespace, _Ctx], int]] = {
    "host": _cmd_host, "say": _cmd_say, "post": _cmd_post, "status": _cmd_status, "list": _cmd_list,
    "done": _cmd_done, "skip": _cmd_skip, "replies": _cmd_replies, "wait": _cmd_wait, "amend": _cmd_amend,
    "append": _cmd_append, "docs": _cmd_docs,
}


def _default_factory(env: Optional[Dict[str, str]]) -> Callable[..., Any]:
    no_autolaunch = (env if env is not None else os.environ).get("RELAY_NO_AUTOLAUNCH") == "1"

    def factory(**kw: Any) -> Client:
        if no_autolaunch:
            kw["autolaunch"] = False
        return Client(env=env, kind="cli", **kw)
    return factory


def main(argv: Optional[List[str]] = None, *, stdin: Any = None, stdout: Any = None, stderr: Any = None,
         env: Optional[Dict[str, str]] = None, client_factory: Optional[Callable[..., Any]] = None,
         prog: Optional[str] = None) -> int:
    prog = prog if prog is not None else invoked_name(sys.argv[0] if sys.argv else None)
    argv = sys.argv[1:] if argv is None else list(argv)
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr
    stdin = stdin if stdin is not None else sys.stdin
    factory = client_factory or _default_factory(env)
    if argv[:1] == ["hook"]:
        # A harness's hook: argument errors, failures and all exit 0 (relay_hook).
        import relay_hook
        return relay_hook.run(argv[1:], stdin=stdin, out=out, err=err, client_factory=factory, env=env)
    if argv[:1] == ["integrations"]:
        # Imported here, not at load, so `relay post` starts as fast as before.
        import relay_integrations
        return relay_integrations.main(argv[1:], env=env, out=out, err=err)
    parser = _parser(out, err, prog, pond=argv[:1] == ["pond"])
    try:
        args = parser.parse_args(argv)
    except _ParserExit as exc:
        return 0 if "--hook" in argv else exc.status   # a hook must never block the prompt
    if args.version:
        out.write(f"{prog} {VERSION}\n")
        return 0
    if not args.command:
        parser.print_usage(err)
        return 2
    if args.command == "pond":
        import pond_install
        return pond_install.run(args, stdin, out, err, env)
    ctx = _Ctx(stdin, out, err, factory, env)
    try:
        return COMMANDS[args.command](args, ctx)
    except PondTooOld as exc:
        err.write(f"{prog}: {exc.error}\n")
        return exc.exit_code
    except Refused as exc:
        err.write(f"refused: {exc.error}\n")
        for detail in exc.details:
            err.write(f"  {detail}\n")
        return exc.exit_code
    except RelayError as exc:
        err.write(f"{prog}: {exc}\n")
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
