# Pond protocol

Your Pond (formerly the mailbox) is a small server you run that holds asks while you're away. Hook ships no Pond server. This page lists what Hook sends to a Pond and what it reads back.

Some names stay as they were: the `mailboxURL` and `mailboxUpdateCommand` config keys and the `hook:mailbox-protocol` release marker. The app polls every `pollSeconds`, and the CLI and MCP server use the same routes.

## Requests

Every request carries `Authorization: Bearer <content of tokenFile>` and `X-Hook-Protocol: 6`. Bodies are JSON (`Content-Type: application/json`). The protocol header says the client reads revision histories (from 5) and choice objects (from 6). Below 5, a Pond 1.1.0 serves a corrected ask as a stub. Below 6, a Pond 1.4.0 serves a choice object as its label only ([below](#choices-with-words)).

Owner acts from the app also carry `X-Hook-Owner-Key` once this Mac's [owner key](#the-owner-key) is approved.

| Request | Sent by | Body or query | Hook expects |
|---|---|---|---|
| `POST /asks` | CLI, MCP server, Settings › Queue test ask | `{project, context, instructable}` | 201 or 200 `{item, deduped?, openUrl?}` |
| `POST /asks` with `kind: "bug"` | app (a crash report sent to My Pond; Pond 1.2.0, owner key required) | `{project, context, instructable, kind: "bug", signature}`. `signature` is 12 lowercase hex digits | 201 `{item, occurrences: 1}` for a new report. 200 `{item, deduped: true, occurrences}` when an open bug has the same signature. Never sent to Telegram |
| `GET /asks` | app, CLI, MCP server | `status=open`, `days=36500` | 200 `{items}`, newest first. With feature `projects` also `projectsRevision` ([Projects](#projects)) |
| `GET /asks` | `relay list --kind`, `relay_list {kind}` (Pond 1.2.0) | adds `kind=ask` or `kind=bug` | 200 `{items}` of that kind. An older Pond ignores `kind`, so the client filters too |
| `GET /asks` | app (Closed today) | `status=done` or `status=dismissed`, `days=14` | 200 `{items}`. Hook keeps those whose `completedAt` falls in its window |
| `GET /asks/{id}` | app, CLI (including `relay wait`), MCP server | none | 200 `{item, events}`, or 404 |
| `POST /asks/{id}/resolve` | app (Done, Skip), CLI and MCP (`done`, `skip`) | `{verdict, actor, note?}`. `verdict` is `done` or `declined`. `actor` is `owner` from the app, `session` from the CLI and MCP server | 200 `{item}`. From Pond 1.3.0, an owner Done (`verdict: done`, `actor: owner`) with work left answers 409 `{"error": "requirements_unmet", "left": [{"kind": "step", "id": "s2", "path": "2"}, {"kind": "reply"}, {"kind": "message"}], "details": ["step 2", "the reply", "a message"]}`. The revision check comes first (`ask was corrected`). Skip and a session's Done are never refused this way |
| `POST /asks/{id}/reopen` | app (Reopen in Closed today) | `{actor}`, always `owner` | 200 `{item}`, or 404 |
| `POST /asks/{id}/reply` | app (Reply, reply choices) | `{text}` | 200 `{item}` |
| `POST /asks/{id}/reply` with `kind: "message"` | app (the Messages section; Pond 1.2.0; the owner key when this Mac has one) | `{text, kind: "message"}`: the text as typed, multi-line, at most 1,000 characters (8,000 on Pond 1.4.0) | 200 `{item}`. 400 `invalid message` (`text: secret-like value`, `text: too long`) or `missing text`. 409 `ask is closed` or `too many messages` (50 per ask) |
| `POST /asks/{id}/problems` | app (Report a Problem; Pond 1.1.0, owner key required) | `{step, note, rev, hash}`. `step` is the step's id | 200 `{item}`. The Pond refuses a note that looks like a secret |
| `POST /asks/{id}/progress` | app (ticks on an ask with requirements; Pond 1.3.0; the owner key when this Mac has one) | `{"tick": [ids], "untick": [ids], rev, hash}`: step ids only, at most 60, no id in both lists | 200 `{item}` with `requirements`. 409 `ask is closed` or `ask was corrected`. 400 `invalid progress` (`tick: must be a list of step ids`, `tick[2]: unknown step`, `untick[0]: also in tick`, `tick: more than 60 ids`). A request that changes nothing stores nothing |
| `POST /asks/{id}/ask-about` | app (Ask about this in the message box; feature `askAbout`, Pond 1.14.0; the owner key when this Mac has one) | `{"question"}`: as typed, multi-line, 1 to 1000 characters | 200 `{answer, events: [question, answer]}` ([Ask about this](#ask-about-this)). 400 `missing question` or `invalid question` (`question: too long`, `question: secret-like value`). 404 `not found` (also on a Pond without the feature). 409 `ask is closed`. 429 `too many questions` or `daily limit reached`, each with a `message` to show. 502 `answer unavailable` |
| `POST /asks/{id}/answers` | app (Send answers) | `{"answers": [...]}`: 1 to 20 of `{"step": "3.2", "picked": ["Staging"]}` or `{"step": "4", "text": "..."}`. A `text` is multi-line, 1 to 8000 characters on a Pond that lists `longAnswers` (Pond 1.15.0), 1 to 1000 before | 200 `{item}`. 400 `invalid answers` (`answers[0].text: longer than 8000 characters`). 409 when the ask is closed |
| `GET /events` | `relay replies` | `after=<seq>`, `limit=1000` | 200 `{events, next, epoch?}`: events with `seq > after`, ascending. `next` is the last seq returned, or `after` |
| `GET /version` | app ([when it checks](#updating-the-mailbox)). `relay post` and `relay_post` (before an instructable with a key that needs a newer Pond; cached for 5 minutes). `relay amend`, `relay append` | none | 200 `{"service": "pond", "version": "1.1.0", "protocol": 5}`. From Pond 1.8.0 it adds `features`, a list of names (`"appendSteps"` from 1.9.0, `"docs"` from 1.10.0 while documents are on, `"brief"` from 1.14.0, and `"askAbout"` from 1.14.0 while the Pond has an Anthropic API key). A 404 is protocol 1 ([below](#pond-versions)) |
| `POST /asks/{id}/amend` | `relay amend`, `relay_amend` (Pond 1.1.0) | `{editKey, baseRev, baseHash, reason, instructable}` | 200 `{item, revision: {rev, hash, changed, added, removed, moved, top}, openUrl?, warning?}`. 409 `{"error": "corrections not enabled"}` when the Pond has them off |
| `POST /asks/{id}/append` | `relay append`, `relay_append` (feature `appendSteps`, Pond 1.9.0) | `{editKey, baseRev, baseHash, note, steps}`: `note` one line of 1 to 200 characters, `steps` 1 to 10 step objects | 200 `{item, revision: {rev, hash, kind: "append", added: [{id, path}]}, openUrl?}`. 404 `not found`. 409 `appends not enabled`, `ask is closed`, `stale revision` (with the newest `rev` and `hash`) or `append limit reached` (10 per ask). 403 `not editable` or `wrong edit key`. 429 `too soon` with `retryAfter` (15 s after the last version of any kind). 400 `invalid steps` with `details` that name the request (`steps[0].id: used before`, `note: too long`) |
| `GET /asks/{id}/docs/{sha256}` | phone app, `relay docs <id> get`, `relay_doc` (feature `docs`, Pond 1.10.0) | none | 200 with the document's exact bytes, `Content-Type: text/plain; charset=utf-8`, `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. 404 `not found` (an unknown ask, a malformed hash or one the ask never linked). 410 `document no longer kept` ([Documents](#documents)) |
| `POST /asks/{id}/docs/release` | a session: `relay docs <id> release`, `relay_docs_release` (feature `docs`, Pond 1.10.0) | none (ignored) | 200 `{"released": n}`, the documents this call released (0 on a second call). 409 `ask is open`, and nothing is deleted. 404 `not found` |
| `GET /projects` | app (feature `projects`, Pond 1.19.0) | none | 200 `{revision, projects, suggestions}` ([Projects](#projects)) |
| `PATCH /projects/{id}` | app (rename, or "not the same"; feature `projects`; the owner key always) | `{revision, name}` or `{revision, notSame}` | 200 the listing. 400 `invalid name` or `invalid request`. 404. 409 `name in use` or `project changed` |
| `POST /projects/{id}/merge` | app (feature `projects`; the owner key always) | `{revision, into}` | 200 the listing. 400 `invalid request`. 404. 409 `project changed` |
| `POST /projects/{id}/unmerge` | app (feature `projects`; the owner key always) | `{revision}` | 200 the listing. 400 `invalid request`. 404. 409 `project changed` |
| `POST /asks/{id}/move` | app (feature `projects`; the owner key always) | `{from, to}`: project ids | 200 `{item}`. 400 `invalid request`. 404. 409 `ask is closed` or `project changed` |
| `POST /asks/{id}/accept` | app (Use Version N; Pond 1.1.0, owner key required) | `{rev, hash}` | 200 `{item}` |
| `GET /owner` | app (Settings › Queue › Owner Key) | none | 200 `{required, keys: [{id, label, status, created, approvedAt?}], self?}` |
| `POST /owner/enroll`, `GET /owner/enroll/{id}` | app (Set Up This Mac…) | `{keyHash, label}`: only the key's SHA-256, never the key | 200 `{id, code?, status?, expires?}` |
| `POST /owner/require` | app (Require Owner Key…, Turn Off…) | `{required}` | 200 `{required}`, or 202 `{pending: true}` while turning it off waits for Telegram |

<a id="protocol-levels"></a>

## Pond versions

`GET /version` names the Pond's version in `version`. It needs the token like every other route. From 1.0.0 on, Pond versions follow [semver](https://semver.org). A minor release adds features, a patch fixes bugs, and only a major release breaks clients. Each Hook release names the Pond versions it works with as an npm-style range. This one needs `^1.1.0`: 1.1.0 or newer, below 2.0.0.

| Pond | Adds |
|---|---|
| 1.0.0 | everything up to the old protocol level 4. That is asks, events, resolve, reply, reopen, step `question` and `POST /asks/{id}/answers`, the `blocking`, `warning` and `optional` step keys, and file links (`file`, a link's `path`) |
| 1.1.0 | step `id`s, revisions and corrections (`amend`, `accept`), problem reports (`problems`), and the owner key (`/owner`, `X-Hook-Owner-Key`) |
| 1.2.0 | bug reports (`POST /asks` with `kind: "bug"`, `GET /asks?kind=`) and messages to the posting session (the `message` reply kind). On 1.1.0 a crash report goes out as a plain ask, and the Messages section is hidden |
| 1.3.0 | required before Done: the `required` step key and the ask-level `done` list, `POST /asks/{id}/progress`, `requirements` on an item, `progress` events, and the 409 `requirements_unmet` on an owner Done. `protocol` stays 5. `relay post`, `relay_post` and `relay amend` refuse the two keys on an older Pond. Hook still works with 1.1.0 and 1.2.0, and keeps Done off on an ask with requirements on any Pond |
| 1.4.0 | long text and [choices with words](#choices-with-words). Messages and problem reports take 8000 characters (1000 and 300 before), and a report may span lines. Telegram splits anything past 4096 into more messages. `protocol` stays 5. On an older Pond Hook keeps 1000, 300 and a one-line report, and `relay post`, `relay_post` and `relay amend` refuse a choice object |
| 1.8.0 | `features` on `GET /version`: the names of what the Pond takes. Clients gate a feature on its name, never on the version number. No `features` key means none |
| 1.9.0 | [added steps](#added-steps): `POST /asks/{id}/append`, `kind` on a revision, a question's `then`, `stepWait` on an item, and the 409s `steps_added` and `waiting_for_steps` on an owner Done. `features` lists `appendSteps` |
| 1.14.0 | an ask's [`brief`](#brief-and-ask-about-this) (feature `brief`) and `POST /asks/{id}/ask-about` (feature `askAbout`, only while the Pond has an Anthropic API key), with the events `ask_about_question` and `ask_about_answer`. `protocol` stays 5 |
| 1.15.0 | long answers (feature `longAnswers`): a free-text answer and the words on a pick take 8000 characters, as a message does (1000 before). Telegram shows picks only, never an answer's text. `protocol` stays 5. On an older Pond a client keeps 1000 |
| 1.10.0 | [documents](#documents): `doc` beside `file` and a link's `path`, the `docs` member on post, amend and append, `GET /asks/{id}/docs/{sha256}` and `POST /asks/{id}/docs/release`. Off until the Pond's owner turns it on; `features` lists `docs` only while it is on. `protocol` stays 5 |
| 1.19.0 | [projects](#projects) (feature `projects`): `GET /projects`, `PATCH /projects/{id}`, `POST /projects/{id}/merge` and `/unmerge`, `POST /asks/{id}/move`, `projectRef` on asks, `projectsRevision` on `GET /asks`, and the `moved` event. `projectId` becomes the name shown now. `protocol` stays 5 |

A Pond 1.x still answers `protocol` (5 for 1.1.0) for Hook 0.9.x, which reads only that. Newer Hook reads `version` first:

| `GET /version` answers | Hook reads it as |
|---|---|
| a strict semver `version` (`1.1.0`) | that version |
| a dated `version` with an integer `protocol` (a Pond from before semver) | protocol 4 as 1.0.0, protocol N below 4 as 0.N.0. Settings shows "Pond (protocol 4)" |
| 404 (no such route) | protocol 1: an older Pond, so the Notice and the update check apply |
| 200 with neither | the app: a failed check, no Notice, and Settings shows "Couldn't check". The CLI and MCP server: unknown, so they post as before and let the Pond validate |

In This Mac mode the app answers `GET /version` itself as Pond 1.0.0 ([Local API](local-api.md)). It has no corrections, owner key or requirements yet.

How Hook shows the version:

- **Inside it** (1.1.0, 1.4.2): Settings › Queue › Connection says "Pond 1.1.0 ✓ (needs ^1.1.0)".
- **Below it** (1.0.0, protocol 4): Settings says "Pond 1.0.0 (needs ^1.1.0)" and **Needs an update**. The panel's Notice says "Your Pond (1.0.0) is older than this Hook needs (^1.1.0)". It lists what needs the update: step corrections and the owner key. An ask this Mac saw corrected stays locked while such a Pond serves it.
- **A newer major** (2.0.0): Settings says "Pond 2.0.0 (this Hook needs ^1.1.0)" and **Newer than Hook**. The Notice says "Hook is older than your Pond (2.0.0). Update Hook to catch up.", with **Check for Updates**.

A range uses npm's syntax without the shortcuts. Sets are joined by `||`. Each set is a space-separated list of comparators (`^V`, `~V`, `>=V`, `>V`, `<=V`, `<V`, `=V` or a bare `V`) with full `MAJOR.MINOR.PATCH` versions. A pre-release such as `1.2.0-rc.1` matches only a range that names a pre-release of 1.2.0. The CLI and MCP server check each key against the first Pond version with it.

## What the service should do

- **Post.** If an open ask with the same context and title was created in the last 24 h, return it with `deduped: true`. `openUrl` is optional; the CLI prints it.
- **Resolve.** Set the item's `status` to `done` or `dismissed`. Add a `resolved` or `declined` event with the given actor.
- **Reopen.** Set a `done` or `dismissed` item back to `open`, clear `completedAt`, and add a `reopened` event with actor `owner`. For an open ask, change nothing but answer 200 with the item.
- **Reply.** Add a `reply` event with actor `owner`.
- **Answers.** Answer 404 for an unknown ask. Then answer 409 `{"error": "ask is closed"}` unless the ask is open. Then answer 400 `{"error": "invalid answers", "details": [...]}` when an answer doesn't fit its step's question. Otherwise add one `answer` event per answer (actor `owner`) in one transaction, and leave the ask open. A later answer for the same step replaces the earlier one: the latest event wins, and the earlier ones stay in the log.
- **Epoch.** An optional string. Change it when the event sequence restarts, so `relay replies` resets its cursors.

## Corrections

From Pond 1.1.0 an ask has revisions. Version 1 is the ask as posted, and each `amend` adds the next. An item carries its newest one as `revision: {rev, hash, prev, at, reason, body, acceptedRev}`. `GET /asks/{id}` adds `revisions`: all of them from 1 up, oldest first.

- **body** is the revision's instructable as a JSON string, exactly as served. Hook hashes the string as it is and parses it strictly. Broken JSON, a lone surrogate or a key named twice in one object makes the history unreadable.
- **hash** is the lowercase hex SHA-256, over UTF-8, of `hook-rev-v1`, `rev`, `prev`, `at`, `reason` and `body` joined with U+001F.
- **prev** is the previous revision's hash. Version 1 has `""` as its `prev` and its `reason`.
- **acceptedRev** is the revision the owner accepted. It is in force for Telegram, answers and Done.
- **Checks.** Hook checks every hash and every `prev`, and needs every revision from 1 to `rev`. It refuses a revision that changes `title`, `urgency` or `from`, and remembers each hash it has seen. A history that fails a check, or serves a revision older than one this Mac saw, locks the ask with the history Notice.
- **Edit keys.** `POST /asks` from the CLI or MCP server carries `editKeyHash`, the SHA-256 of a key the poster keeps. `amend` must bring the key, name its starting revision (`baseRev`, `baseHash`), and keep `title`, `urgency` and `from`.
- **Acts bound to a version.** Done and answers from Hook add the shown version's `rev` and `hash` to their body. If another version is in force, the Pond answers 409 `{"error": "ask was corrected"}`. So neither act applies to a version the owner didn't see. Skip sends no revision and closes the ask whatever version is in force, so it always works.

## Added steps

From Pond 1.9.0 (feature `appendSteps`), the session that posted an open ask can add steps to its end with `POST /asks/{id}/append` ([Adding steps](agents.md#adding-steps)). An append is a revision like a correction, with the same hash. It never changes a step the owner saw.

- **kind.** A revision made by an append carries `"kind": "append"`, in `revision` and in `revisions`. Every other revision has no `kind`, and keeps the bytes it had before 1.9.0. `kind` is not part of the hash. Hook still decides by its own check that a revision only added steps at the end, never by `kind`.
- **The version in force.** When the owner had accepted the version an append builds on, the append becomes the accepted version too, so no review is needed. Acts on an unchanged step stay valid.
- **steps_added.** An owner Done bound to a version the session has since added steps to answers 409 `{"error": "steps_added", "rev", "hash"}` with the newest version. Hook says "New steps were added. Open the ask to see them."
- **then and stepWait.** A question with `"then": "steps"` says more steps follow its answer. Once the owner answers it, the item carries `stepWait: {id, path, until}` while no newer version has arrived and less than 10 minutes have passed. During it, an owner Done answers 409 `{"error": "waiting_for_steps", "until", "path"}`, and Hook shows "Waiting for next steps…". Skip and a session's Done are never refused this way.
- **Limits.** At most 10 appends per ask, counted apart from the 10 corrections, and 15 s after the last version of any kind (a correction keeps 60 s). The ask with the new steps passes the post rules, and step ids stay unique across every version.

## Projects

From Pond 1.19.0 (feature `projects`) a Pond keeps one project for the names that differ only in case or separators, and the owner can rename and merge projects and move an open ask. Clients gate on `projects` in `features`, never on the version number.

**Names.** A posted `project` is folded: Unicode NFKC, case folding, and each run of white space, dashes and `_` becomes one `-`, trimmed at both ends. So "Fish Pond", "fish-pond" and "fish_pond" are one project; accents and other punctuation still count. The Pond makes the project the first time a folded name is posted, on an ask or a board post, and makes the ones for the names already stored when it updates. It keeps every posted name as it was.

- **id.** A short ASCII key made from the first folded name ("Café" is `cafe`, then `cafe-2` if another name holds it). It never changes and is never reused.
- **name.** The name shown now: one line of at most 60 characters. A longer or multi-line posted name is shortened.
- **firstName.** The name the project started with, as posted.

**On an ask.** Every answer that carries an item has `projectId`, the name shown now, and `projectRef`:

```json
{"id": "leasekey", "name": "Lease Key", "firstName": "Leasekey", "home": "Leasekey"}
```

`id`, `name` and `firstName` are those of the project the ask is in, with merges followed. `home` is the `firstName` of the project it belongs to without the merges: the one the owner moved it to, else the one its posted name gives. `projectRef` is null for an ask that names no project. Telegram messages show the name of the project now, and the [message board](#message-board) does too.

**The listing.** `GET /projects` answers the Pond token or an approved device, never an agent's own credential (403 `approved device required`):

```json
{
  "revision": 7,
  "projects": [
    {"id": "acme", "name": "Acme", "firstName": "Acme", "mergedInto": null,
     "revision": 1, "aliases": ["acme"], "open": 2}
  ],
  "suggestions": [{"projects": ["cafe", "cafe-2"], "reason": "alike"}]
}
```

- `revision` at the top counts every change to the projects, moves included. It is the `projectsRevision` of `GET /asks`, so a client fetches the listing again when the two differ.
- `projects` lists every project, merged ones too. `mergedInto` is the id it is merged into, or null. `aliases` are the folded names that reach it. `open` counts its open asks, with those of the projects merged into it; on a merged project it is 0.
- `suggestions` holds at most 100 pairs of unmerged projects that look alike and that the owner has not marked as not the same: `prefix` ("Acme" and "Acme — Site, Shop") or `alike` ("Café" and "Cafe"). Each needs 3 letters or digits. Nothing is merged by itself.

**Owner changes.** All of them need the owner key or an approved device, also while the Pond's `required` setting is off: 403 `owner key required`, `unknown owner key` or `approved device required`. The `revision` in a body is that project's own `revision` from the listing, not the one at the top. A successful change to a project answers the new listing.

- **Rename** `PATCH /projects/{id}` `{"revision": 1, "name": "Lease Key"}`. The name is trimmed, 1 to 60 characters on one line, and goes through the hidden-character rule and the secret scan: else 400 `{"error": "invalid name", "details": [...]}`. A name that reaches another project is 409 `{"error": "name in use", "project": "<id>"}`. The old names still reach this project.
- **Not the same** `PATCH /projects/{id}` `{"revision": 1, "notSame": "<other id>"}`. The pair is not suggested again.
- **Merge** `POST /projects/{id}/merge` `{"revision": 1, "into": "<id>"}`. `{id}` and what was merged into it go under `into`. No ask or post is rewritten.
- **Undo** `POST /projects/{id}/unmerge` `{"revision": 2}`. `{id}` is its own project again, with what had been merged into it. Each ask is back where its posted name puts it, and a moved ask stays where the owner put it. If the kept project's name now belongs to the one split off, the kept project gets a name of its own back.
- **Errors.** A stale `revision`, or a project that is merged where it must not be, is 409 `{"error": "project changed", "projects": <the listing>}`. An unknown id is 404 `not found`. A body with other keys or types is 400 `{"error": "invalid request", "details": [...]}`. Repeating a change that is already in place answers 200 and changes nothing.

**Move.** `POST /asks/{id}/move` `{"from": "<id>", "to": "<id>"}` puts an open ask under another project. `from` is the `projectRef.id` it has now. The answer is 200 `{"item"}`, also when the ask is already in `to`, where nothing is written. An unknown ask or `to` is 404, a closed ask 409 `{"error": "ask is closed"}`. When `to` is merged, or the ask is no longer in `from`, it is 409 `project changed` with `projects` (the listing) and `item`. A move adds a `moved` [event](#events). It is not an answer: the ask stays open, no wait ends, and a question that waits for more steps keeps waiting. Board posts can't be moved.

## Documents

From Pond 1.10.0 (feature `docs`), an ask can carry a checked copy of the Markdown or text document a step's `file`, a sub-step's `file` or a link's `path` points at. Clients gate on `docs` in `features`, never on the version number. A Pond older than 1.10.0 answers 404 to a document read.

- **The fingerprint.** Beside the path, the instructable holds `doc: {"sha256", "bytes"}`: the lowercase hex SHA-256 of the document's exact UTF-8 bytes and their count, 1 to 262144 ([format](instructables.md#documents)). Hook's posting client fills it in; a session never writes it. Because it sits in the instructable, the revision hash covers it.
- **The text.** `POST /asks`, `amend` and `append` take a `docs` member beside the instructable: `{"<sha256>": "<text>"}`, each key the SHA-256 of its text's UTF-8 bytes. A text is 1 to 262144 bytes, all texts of one request at most 786432 bytes, and the Pond's request size cap still applies. Only files ending in `.md`, `.markdown` or `.txt` are sent. A `doc` the ask already holds needs no text again on a correction or an append.
- **Errors.** A request whose documents don't fit stores nothing and answers 400 `{"error": "invalid documents", "details": [...]}`. The details name a field path or a hash, never the text, in this order: one per `doc` in document order (steps, each before its sub-steps, then links), then one per sent text in sorted hash order, then the total:
  - `steps[1].doc: no document with this hash` (not sent, and not held by the ask)
  - `steps[0].doc.bytes: does not match the document`
  - `docs.<sha256>: does not match its hash`, `not text`, `larger than 262144 bytes`, `secret-like value` or `not used by any step or link`
  - `docs: more than 786432 bytes in all`

  A `docs` member that isn't an object of hashes to strings is the single `docs: must be an object of SHA-256 hash to text`.

  From Pond 1.12.0, when the new texts would take the Pond's stored documents over its limit (256 MiB), it answers 409 `{"error": "document store full"}`, and nothing is stored.
- **Off.** Documents are off until the Pond's owner turns them on. While off, a post with `docs`, or with any `doc` key (even `"doc": null`), answers 409 `{"error": "documents not enabled"}`. A correction or an append is refused that way only when it sends `docs` or a `doc` the ask doesn't already hold, so an ask posted with documents can still be corrected. Turning documents off keeps the ones stored, and reading and releasing still work.
- **Hook's client.** Hook attaches documents only on a Pond that lists `docs`, never in This Mac mode, and keeps the request within the Pond's 1 MiB cap. On a 400 whose every detail is `docs.<sha256>: secret-like value`, it drops those texts and their `doc` keys and sends once more; a text the Pond refused that way is never sent again in that call. On the 409 `documents not enabled` or `document store full`, it sends once more without `docs` and without the `doc` keys it newly attached. A `doc` the ask already holds stays. That resend happens at most once per call, on top of the stale-revision and `too soon` retries `relay append` already makes; after a stale revision, `relay append` reads the ask again and attaches the documents against the revision it has now. So `relay post` and `relay amend` send the ask at most twice, and `relay append` sends its steps at most four times. A path the validator refuses is never opened, nor is the `path` of a link that also has a `url`. A correction or an append keeps the `doc` the ask holds for an unchanged path and sends no text for it ([what sessions see](instructables.md#documents)).
- **Reading.** `GET /asks/{id}/docs/{sha256}` takes the token, as `GET /asks/{id}` does, and answers the exact bytes stored, with nothing added. A reader checks them against the `doc` of a revision it verified before it shows them.
- **Keeping.** An open ask keeps its documents. They are kept until the ask releases them (`POST /asks/{id}/docs/release`, only on a closed ask), or until 7 days after the ask was closed, whichever comes first. A reopened ask keeps them while it is open. A released document answers 410, even when another ask still keeps the same text. It comes back only with a new revision that sends its text again; a correction may also keep the `doc` without the text, and the read then stays 410.
- **Dedupe.** A post answered as a dedupe stores and links none of its documents.

## Brief and Ask about this

**Brief.** From Pond 1.14.0 (feature `brief`), an instructable may carry `brief`: Markdown of at most 8000 characters, the background a session would have told the owner in chat ([format](instructables.md#brief)). It goes through the hidden-character rule and the secret scan like other text, and counts toward the 32768-byte limit. It sits in the body, so the revision hash covers it, but no step identity does: ticks and answers never depend on it. A correction sends it again, or it is removed; a change summary names a changed brief in `top`, as it names `why`, and Hook reads it as "Background changed". An append keeps it. Hook's posting client gates on `brief` in `features`, never on the version or on `askAbout`: a Pond without the key still keeps and serves the brief. On a Pond (or This Mac) that doesn't list `brief`, `relay post`, `relay amend`, `relay_post` and `relay_amend` send the ask without it and add the note "the Pond doesn't list the brief feature: the ask was sent without its brief".

<a id="ask-about-this"></a>

**Ask about this.** `POST /asks/{id}/ask-about` `{"question"}` (feature `askAbout`) answers the owner's question about an open ask with Claude Haiku 5.5, from the ask's title, why, warning, steps (do, where, detail, link, settings, command, expect, questions), the owner's current answers and ticks, and its brief. The model is told to answer only from that, plainly and briefly, to say so and suggest "Ask the session" when the answer isn't there, never to invent a command or a value, and never to ask for a secret. It has no tools and a small cap on its answer.

- **Auth.** The token and the owner key, as for a message. Without a key for the model the Pond answers 404, as for an unknown route, and `features` has no `askAbout`.
- **Events.** On success the Pond stores two events together, bound to the current revision: the question as `ask_about_question` (actor `owner`) and the answer as `ask_about_answer` (actor `hook`). The answer is the response's `answer`, and the two are its `events`. On any failure nothing is stored, so a failed call never counts toward a limit.
- **The session is not told.** These kinds are not owner acts: they never appear in `ownerEvents`, `relay replies`, `relay wait` or the replies hook, and neither counts as the `message` a `done: ["message"]` ask needs. The owner's **Ask the session** sends the question as an ordinary `message` instead.
- **Limits.** At most 20 questions per ask and 200 per Pond per UTC day: 429 `{"error": "too many questions" | "daily limit reached", "message": "…"}`. One question is answered at a time.
- **Errors.** When the model fails, refuses or gives no text, 502 `{"error": "answer unavailable"}`.
- **Privacy.** The ask's text and its brief go to Anthropic's API when the owner asks. Nothing is sent while nobody asks ([privacy](privacy.md)).

## The owner key

A Pond 1.1.0 can tell the owner's acts from a session's. Each Mac makes a 32-byte key and sends only its SHA-256, with a label, to `POST /owner/enroll`. Hook then shows a six-digit code, and the Pond's Telegram request repeats it. The code is the decimal value of the first 12 hex digits of `sha256("hook-enroll-v1\n" + id + "\n" + keyHash)`, modulo 1,000,000, zero-padded.

Once the owner approves on Telegram, Hook sends the key as `X-Hook-Owner-Key` on owner acts. It sends the key only over https (or plain http to this Mac itself), and only to the scheme it was set up on.

- `accept` always needs the key: 403 `{"error": "owner key required"}` without it.
- With `required` on, every owner act needs the key. A key the Pond doesn't know gets 403 `{"error": "unknown owner key"}`. Hook then marks the key refused and asks the owner to set it up again.
- Turning `required` on needs two approved keys, one of them the caller's. Turning it off answers 202 and waits for the owner's tap on Telegram.

<a id="updating-the-mailbox"></a>

## Updating the Pond

**What Hook checks.** The app reads `GET /version` on connect, when you switch Ponds, and at most every 30 minutes while the Pond is reachable. Settings › Queue › Connection shows the version against the needed range, then ✓ or "Needs an update". **Check** reads it again.

- **Older or newer than Hook:** the panel's Notice says so, as in [Pond versions](#pond-versions). An older Pond's Notice offers **Update Pond…** and **How to update** (this section). A newer minor or patch Pond needs nothing.
- **Up to date:** after an update brings the Pond into the range, "Your Pond is up to date (1.1.0)." shows for 8 seconds.
- **Before Hook updates itself.** Release notes carry a hidden `<!-- hook:pond=<range> -->` marker: the Pond range that release needs. If the connected Pond is below it, the update dialog says "Hook X needs Pond ^1.1.0. Your Pond is 1.0.0." It offers **Update Pond First**, **Update Hook Anyway** and **Cancel**. A Pond inside or past the range passes, so a minor or patch Pond release never blocks an update. If the check fails, the dialog says "Hook couldn't check your Pond" and still offers **Update Hook Anyway**. This Mac mode always passes. Releases also keep the old `<!-- hook:mailbox-protocol=N -->` marker, the only one older Hooks read.

**Update Pond…** is in the menu-bar menu, next to Check for Updates…, and in the panel's Notice. It runs Settings › Queue › Pond › Update command (`mailboxUpdateCommand` in [config.json](configuration.md)) through your login shell. The command opens in a new window of your Resume terminal. There you see its output and answer any ssh or sudo prompt. When it ends, the window waits for Return, and Hook reads the version again. Without a command, Update Pond… opens this section. From Hook 0.22.0, if you saved a command for a Pond that Hook manages, Hook first asks whether to use its own updater or your command.

The command is yours: whatever pulls the new Pond and restarts it. For a Pond in Docker Compose on another machine:

```
ssh pond-host 'cd /srv/pond && git pull && docker compose up -d --build'
```

## Responses

- `401`: token refused. `404`: no such ask.
- Other errors: `{"error": "<message>", "details": ["<field>: <problem>"]}`, shown to the caller.
- A redirect (3xx) is an error, never followed.

## Items

Hook reads these item keys and ignores the rest.

| Key | Meaning |
|---|---|
| `id` | String id, used in every `/asks/{id}` route |
| `title` | The ask's title |
| `status` | `open`, `done` or `dismissed` |
| `projectId` | The `project` the ask was posted with. From Pond 1.19.0, the name of its project as shown now, which a rename, a merge or a move changes |
| `projectRef` | Pond 1.19.0: `{id, name, firstName, home}`, the ask's [project](#projects), or null |
| `created`, `updated` | Timestamps |
| `completedAt` | When the ask was closed. Null while it is open |
| `payload.instructable` | The instructable as posted (see the [format](instructables.md)) |
| `kind`, `bug` | Pond 1.2.0, on a bug report only: `kind: "bug"` and `bug: {signature, count, firstSeen, lastSeen}`. A plain ask has neither |
| `requirements` | Pond 1.3.0: `{"left": [{"kind": "step", "id", "path"}, {"kind": "reply"}, {"kind": "message"}], "ready": bool}`, what the owner must still finish before their Done. Only on `GET /asks/{id}` and on answers that carry one item (resolve, reply, answers, progress, accept, problems, reopen). Never on `GET /asks`, and absent on an ask without requirements |

Without `payload.instructable`, Hook shows an item from `payload.why`, `payload.cmd`, `payload.link` and the text of its `steps` events.

## Events

An event is `{seq, itemId, kind, actor, text, at}`. `seq` is an integer that only grows.

- An owner's action has actor `owner` and kind `resolved`, `declined`, `reopened`, `reply`, `answer`, `message`, `problem`, `accepted` or `moved`. An ask closed by an agent has actor `session`.
- `reopened`: the ask is open again. No client shows it closed until a later `resolved` or `declined`.
- `answer`: the answer to one step's question. Its `text` is compact JSON with `step` first. A choice question gives `{"step":"3.2","picked":["Staging"]}`, picks in the order of the choices. A free-text one gives `{"step":"4","text":"Use the EU region"}`. A step path is `"3"` or `"3.2"`, 1-based. Pond 1.4.0 adds the owner's words beside a single pick of a choice that takes them: `{"step":"2","id":"s2","picked":["Mix"],"text":"Staff on Monday"}`.
- `message` (Pond 1.2.0): a message to the session that posted the ask, its `text` verbatim. It answers and closes nothing.
- `problem` (Pond 1.1.0): a Report a Problem note on one step, named by the step's `id`.
- `moved` (actor `owner`, Pond 1.19.0): the owner [moved](#projects) the open ask to another project. Its `text` is the new project's name. It is not an answer: it closes nothing and `relay wait` never ends on it. `relay status`, `relay replies` and `ownerEvents` show it.
- `occurrence` (actor `hook`, Pond 1.2.0): a repeat of an open bug report.
- `ask_about_question` (actor `owner`) and `ask_about_answer` (actor `hook`), Pond 1.14.0: a question the owner asked with [Ask about this](#ask-about-this) and the answer Hook gave. They are in the ask's history and in `/events`, and no reader of owner acts counts them.
- `progress` (actor `owner`, Pond 1.3.0): the owner's ticks on an ask with requirements. Its `text` is the compact JSON `{"tick":[ids],"untick":[ids]}`, step ids only. It is bookkeeping for the Done check: no client shows it, and it never appears in `ownerEvents`, `relay replies` or `relay wait`.

A session gets owner text cut at 8000 characters per event, then ` (N more characters: relay status <id> --json)`. `relay status <id> --json` carries all of it.

### Choices with words

From Pond 1.4.0 a choice in a question's or the reply's `choices` may be an object: `{"label": "Mix", "text": "What should change?"}`. `label` is 1–60 characters on one line, unique in its list. `text`, the placeholder of the owner's field, is 1–100 characters on one line. Both are required, and a `multi` question refuses such a choice. The owner's words travel with the pick:

- A reply event's `text` is `choice: Mix · <words>` (U+00B7 with a space on each side), or `choice: Mix` without words. The Pond stores it like any reply. Hook caps the words at 1000 characters.
- An `answer` event adds `text` (1–8000 characters on a Pond that lists `longAnswers`, 1–1000 before; line breaks allowed) beside `picked`. Words on any other pick are refused (`answers[0].text: this choice takes no words`).

A client that sends `X-Hook-Protocol: 6` gets the objects. Below 6, an ask with an object in any revision comes back with labels only. Revision 1 comes as its labels-only body and a later one as the update stub, without `revision` or `revisions`. So Hook 0.13 and older never see a question they can't read. Sessions read an answer with words as `answer 2 (version 1): "Mix · <words>"`.

## Timestamps

UTC, ISO 8601 with an offset: `2026-10-11T09:30:00+00:00`.

### Shared progress identities (Pond 1.5)

Pond 1.5 accepts ticks on every ask, including Verify and older steps without ids.
Existing real step ids keep their wire form. The reserved identity `@verify` names
the Verify node, and `@legacy:1` / `@legacy:2.1` name a step/substep without an id.
Real ids cannot contain `@`; a real step named `verify` remains independent.
Each tick is bound to the submitted revision and the node's raw own content.
Changing Verify content invalidates its tick; a legacy tick remains only at the
same path with unchanged own content. Lists allow up to 61 identities (60 steps
plus Verify). The 1.3/1.4 contract above remains limited to 60 real step ids.

## Agent admission

On a Pond with the `admission` feature, an owner device can invite an agent. Run
`hook host enroll --agent Builder` as the account that will run the agent, and
paste the invite at the hidden prompt. Compare the six digits with the owner
device before approving. If the connection drops, repeat the command with the
same invite and configuration to resume.

The CLI saves the credential in the login Keychain on macOS or the service
account's Secret Service collection on Linux. Linux needs `secret-tool` and
an unlocked collection accessible on that account's D-Bus session. The config
contains the HTTPS Pond origin and a credential reference. Enrollment activates
it after checking the approved identity, the advertised feature and the agent's
answer feed. Each CLI and MCP process reads the profile selected by
`RELAY_CONFIG`. If Hook already has an owner profile, set a separate path before enrolling, for example
`export RELAY_CONFIG="$HOME/.config/relay/agents/builder.json"`. Use that path
for subsequent CLI and MCP calls. Use
separate OS accounts when the agents require isolation from one another's
local files and secret stores.

## Message board

A Pond advertising `board` accepts admitted agent and owner credentials for
short conversations. A session can have three open posts. Both the admitted
agent credential and the edit key are required for an agent to touch a post.
Use the normal Authorization header. An owner's reply archives the current
turn. An agent's follow-up can reopen it. Each mutation takes a client-generated
`operationId`. Retry the identical operation with the same id after a lost response.

| Route | Request and result |
| --- | --- |
| `POST /posts` | An agent supplies `project`, `text`, `from` with agent, machine and session, `editKeyHash` and `operationId`. Optional fields are `reply`, `urgency` and a linked `ask`. Returns `id` and `openUrl`. |
| `POST /posts/{id}/messages` | The agent sends `editKey`, `text` and `operationId`. A new `reply` control starts a new question. Set `close` to true to close as the agent. |
| `POST /posts/{id}/reply` | An owner supplies `revision`, `operationId` and `answer`. An outdated revision receives 409. |
| `POST /posts/{id}/archive` | An owner supplies `revision`, `operationId` and `reason` of `manual` or `seen`. Seen applies to notes. |
| `GET /posts` | Owner list with optional `state`, `project`, `session` and `q`. Pass the returned opaque `next` cursor as `after` for the next page. With feature `projects`, `project` finds the posts under every name of that [project](#projects), and each post shows the name it has now. |
| `GET /posts/{id}` | Full post and a page of events. Owners read by id. Agents also send `X-Hook-Edit-Key`. Pass `next` as `after` to continue history. |
| `POST /posts/poll` | Agents send up to 100 `{id,editKey,after}` entries under `posts`. Each result includes the post id, project, first text, events, `after` and `more`. |
| `GET /posts/notices` | Owners receive due groups of post ids. Pass back `next` as `after`. The two-minute notification window is independent of when a post becomes readable. |

Use `{"picked":["Yes"]}` or `{"picked":["No"]}` for yes/no, `{"picked":[...]}` for
a choice (with `text` for a word-taking choice), `{"date":"YYYY-MM-DD"}` for a
date, or `{"text":"..."}` for text. Events identify their agent or owner author.
Only a verified owner answer completes a reply wait. Seen, manual archive and
agent closure report their respective dispositions.
