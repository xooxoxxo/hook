# Conformance suite

One set of JSON test vectors that every Hook implementation runs: the Swift core in this repo, other client cores, and the Pond server. If two implementations pass the same vectors, they agree on the wire format, the instructable rules and the revision hashes.

Every vector is synthetic. The asks, names, keys, hashes and paths in them are made up for the tests. None comes from a real queue. Examples use `https://pond.example.test`.

## Layout

- `data/`: pure data rules. An input and the expected result: validation errors, cleaned output, hashes, version ranges.
- `wire/`: transcripts recorded from the Pond over loopback. A request and the exact response.
- `manifest.json`: lists every file, who runs it, and where copies of it live.

The files in this folder are the canonical ones. Some are also copied elsewhere in the repo (for example `Tests/RelayCoreTests/Fixtures/`, which SwiftPM bundles as test resources). Change the file here, copy it over each path in its `copies`, and run:

```bash
python3 scripts/check-conformance.py
```

It exits 1 and names the file when a copy differs, when a file here is not in the manifest, or when a manifest path is missing. CI runs it.

## The Pond's copies

Most vectors are recorded from the Pond, in the public [Pond repo](https://github.com/xooxoxxo/pond). Its generators are `mailbox/tests/gen_*.py`, and it keeps its own copy of each file it generates in `mailbox/tests/`, under the file's basename. The 29 manifest paths in `SHARED` in `scripts/check-pond-sync.py` must hold the same bytes in both repos. `POND_ONLY` lists the vector files only the Pond's tests read. The Pond runs the same check as `mailbox/tests/conformance_sync.py`, with the same two lists.

```bash
python3 scripts/check-pond-sync.py --pond ../pond
```

It exits 1 and names the file on a missing copy, a one-byte difference, a manifest path with no file, an empty intersection, a shared file `SHARED` does not list, or a Pond vector in neither list. Manifest files the Pond has no copy of are left to `check-conformance.py`.

Each CI checks out the other repo at a pinned commit: here `POND_REF` in `.github/workflows/ci.yml`, in the Pond `HOOK_REF` in its `.github/workflows/ci.yml`. Neither needs credentials. The Pond's CI sets `HOOK_CONFORMANCE_REQUIRED=1` and fails if a sync test is skipped.

To change a shared fixture:

1. In a Pond branch, change the generator, run it, and commit the new files in `mailbox/tests/`.
2. In a Hook branch, copy each changed file to its path here and over its `copies`, and run `python3 scripts/check-conformance.py`.
3. Before moving either pin, compare the two PR head commits: check out both, then run `python3 scripts/check-pond-sync.py --pond <Pond checkout>` here and `python3 mailbox/tests/conformance_sync.py --hook <Hook checkout>/conformance` in the Pond. Both must report 30 matching files.
4. In the same two PRs, set each pin to the other PR's commit that holds the new fixtures: `POND_REF` here, `HOOK_REF` in the Pond. It need not be the latest head, because the check reads only the fixture files. Commit the fixtures first and the pin after, so each CI checks against the other's candidate. Write both commits in both PR descriptions. Don't force-push a PR whose commit the other repo pins; if you must, update that pin.
5. After both merge, move each pin to the other repo's merged commit (for a squash or merge commit, the commit on `main`) and check again.

A new shared file goes into `SHARED` in both repos in the same pair of PRs; a new Pond-only vector goes into `POND_ONLY` in both.

## Roles

A role says what an implementation does with a file's cases.

- `reader`: reads what the Pond serves (items, revisions, versions) and must reach the expected result.
- `actor`: acts as the owner (answers, ticks, enrolment) and must send exactly the expected request.
- `writer`: builds or checks an instructable before it is posted, as the CLI and MCP server do.
- `server`: the Pond. It must give the expected response.

An implementation runs every file, and every case, whose roles include one it plays.

## Manifest

```json
{"suite": 1, "files": [
  {"path": "data/revision-vectors.json", "pond": "1.1.0", "feature": "corrections",
   "roles": ["reader", "actor", "writer", "server"],
   "kinds": {"hash": ["reader"], "enrollCode": ["actor"], "assign": ["server"]},
   "copies": ["Tests/RelayCoreTests/Fixtures/revision-vectors.json"]}
]}
```

- `suite`: the manifest's format version.
- `path`: the file, relative to this folder.
- `pond`: the first Pond version whose behaviour the file covers. A client that talks to an older Pond skips it. A file's own `pond` header names the Pond it was recorded on, which can be newer than this value; a client uses the manifest's `pond` to decide whether to run the file.
- `feature`: a short name for what the file covers. Where a file covers a named Pond feature, `feature` is that feature's name exactly as the Pond and the clients spell it (`corrections`, `messages`, `requirements`, `longText`, `sharedProgress`, `bugs`, `answers`, `blocking`, `optional`). Other files use one plain lowercase word.
- `roles`: the roles that run the file.
- `kinds`: only on a file whose cases carry a `kind` field with different roles. It maps each `kind` to its roles. Every `kind` in the file must be listed.
- `copies`: other paths in this repo that must hold the same bytes. Empty when there are none.

A case may carry `"clients": ["android"]`. Then only the named clients run it, and the others skip it.

## Transcript format

Each case in a `wire/` file is:

```
{name, note, request: {method, path, ownerKey, protocol, body}, response: {status, body}, binds?}
```

- `ownerKey` true sends an approved `X-Hook-Owner-Key`.
- `protocol` is the `X-Hook-Protocol` sent, or null for none (an older client).
- `binds` names a string the response carries, such as `{"ask1": "item.id", "hash1": "revision.hash"}`. Later paths and bodies use it as `{ask1}` or `{hash1}`.
- In responses every bound string is its `{name}` and every ISO-8601 timestamp is `{time}`. Everything else is exactly what the Pond answers.

Each wire file repeats this in its own `format` key.

## Admission transcript

`wire/admission-vectors.json` starts with a synthetic v2 invite in `firstInvite`. Run the cases in order on one fresh Pond. Each request specifies the method, path, JSON body and bearer. A null bearer omits the Authorization header. Named bearers identify synthetic credentials. Each response specifies the HTTP status and JSON body. IDs are fixed, dates are Unix seconds and comparison codes are six-character strings. The cases cover first-device claim, rejection, approval, and revocation.

## Phone transcripts

`wire/phone-setup-vectors.json`, `wire/phone-acts-vectors.json` and `wire/phone-errors-vectors.json` record what a phone client does as the owner. The cases in each file run in order against one fresh Pond. Each case is:

```
{name, note, act: {kind, args}, request: {method, path, ownerKey, token?, protocol, body}, response: {status, body}, outcome, binds?}
```

`act` is what the phone was asked to do. `request` is exactly what it must send for that act. `args` holds exactly the keys below, no others. Ids are the transcript's own placeholders (`{ask1}`, `{enroll1}`), as in request paths.

| kind | args | request it must produce |
|---|---|---|
| `version` | `{}` | `GET /version` |
| `enroll` | `{"keyHash": "<64 hex>", "label": "Android"}` | `POST /owner/enroll` body `{keyHash, label}`, no owner key header |
| `enrollment` | `{"id": "{enroll1}"}` | `GET /owner/enroll/{enroll1}`, no owner key header |
| `ownerStatus` | `{}` | `GET /owner`, owner key header when the client has an approved key |
| `list` | `{}` | `GET /asks?status=open&days=36500` |
| `detail` | `{"id": "{ask1}"}` | `GET /asks/{ask1}` |
| `progress` | `{"id", "tick": [..], "untick": [..], "rev": n or null, "hash": "…" or null}` | `POST /asks/{id}/progress` body `{tick, untick}` plus `rev`, `hash` when not null |
| `answers` | `{"id", "answers": [..], "rev", "hash"}` | `POST /asks/{id}/answers` body `{answers}` plus `rev`, `hash` when not null |
| `reply` | `{"id", "text"}` | `POST /asks/{id}/reply` body `{text}` |
| `message` | `{"id", "text"}` | `POST /asks/{id}/reply` body `{text, "kind": "message"}` |
| `done` | `{"id", "rev", "hash"}` | `POST /asks/{id}/resolve` body `{"verdict": "done", "actor": "owner"}` plus `rev`, `hash` when not null |
| `skip` | `{"id"}` | `POST /asks/{id}/resolve` body `{"verdict": "declined", "actor": "owner"}`, never `rev` or `hash` |

The request fields:

- `method`, and `path` with the query string when the route has one.
- `ownerKey`: `true` sends the approved `X-Hook-Owner-Key`, `false` sends none, `"unknown"` sends a key the Pond never approved.
- `token`: `"ok"` or `"wrong"`. `"wrong"` sends a wrong Pond token. Absent means ok.
- `protocol`: the `X-Hook-Protocol` sent. Always 6.
- `body`: the JSON body. `rev` and `hash` in a body and in `act.args` are the real values the Pond accepts.

`outcome` is what the client must make of the response:

| response | outcome |
|---|---|
| any 2xx | `ok` |
| 401 | `unauthorized` |
| 404 | `notFound` |
| 403 "owner key required" | `ownerKeyRequired` |
| 403 "unknown owner key" | `ownerKeyRefused` |
| 409 "ask was corrected" | `corrected` |
| 409 "requirements_unmet" | `requirementsUnmet` |
| 409 "ask is closed" | `askClosed` |
| 409 "too many messages" | `tooManyMessages` |
| any other 4xx | `invalid` |

`binds` works as in other transcripts, and a number in its path indexes a list (`{"ask1": "items.0.id"}`). In responses every bound id is its `{name}` and every timestamp is `{time}`, except a revision's `at`: it stays as recorded, because the revision hash covers it.

## History, progress and strict JSON

These three `data/` files hold cases a reader checks against what the Pond serves. Each file repeats its case shape in its own `format` key.

`data/history-vectors.json`: each case is `{name, note, detail: {item, events, revisions}, pins, expect: {ok, problem?, current?: {rev, hash}, acceptedOnPond?}}`. `detail` is `GET /asks/{id}` as the Pond serves it to protocol 6. `pins` maps a revision number to a hash the client saw before. The client checks the whole revision history: every revision from 1 to the newest, each hash, each link to the previous one, each body, the fixed fields (title, urgency, sender), and then the pins. A tampered case breaks exactly one of these, and `problem` names it: `badHash:<rev>`, `badChain:<rev>`, `unreadable:<rev>`, `missing`, `fixedFieldChanged:<rev>` or `rolledBack`. A passing case gives the current revision and `acceptedOnPond`.

`data/progress-vectors.json`: each case is `{name, note, detail, ticked}`. `ticked` is the sorted list of steps that count as ticked, folded from the item's progress and owner events against the accepted revision (or the posted instructable when there are no revisions). Some cases add or edit an event the Pond never serves, to test that a client filters it out; their note says so.

`data/strictjson-vectors.json`: each case is `{name, note, text | hex, parses, body, problem?, pond?}`. `text` is the exact UTF-8 text, or `hex` the raw bytes when they are not UTF-8. `parses` says whether a strict JSON parser accepts it: a key named twice in one object, with keys compared after unescaping (for example `"a"` and `"\u0061"`), and a lone surrogate escape, are refused. `body` says whether it is a valid revision body: strict JSON, a top-level object and a valid instructable. When `body` is false, `problem` is `duplicateKey` for otherwise valid JSON that names a key twice, else `invalid`. `pond`, where present, is the Pond's own answer where it differs from the protocol document.

## Vectors the Swift core is the reference for

Six `data/` files cover logic that lives only in the clients. Their inputs are written by hand. Their expectations are what the Swift core answers, recorded by `Tests/RelayCoreTests/ConformanceTests.swift`: `HOOK_CONFORMANCE_RECORD=1 swift test --filter ConformanceTests` writes them into the files, and without the variable the same test fails on any difference. A recorded value is read against the source before it is committed. Each file repeats its case shape in its own `format` key. Hidden characters in these files are written as JSON `\u` escapes.

`data/pairing-vectors.json`: each case is `{name, note, payload | pad, expect: {ok, failure?, url?, context?, sourceKey?}}`. `payload` is a setup code's JSON text as pasted or scanned. `pad: {bytes: N}` stands for the payload `{"v":1,"url":"https://pond.example.test","token":"synthetic-token-for-tests","context":""}` with `x` added inside the empty `context` string until the whole payload is exactly N UTF-8 bytes; its `expect` leaves out `context` and `sourceKey`, which hold the padding. A good code gives the canonical `url` (https, lowercase host, no port 443, no trailing slash), the `context` and the `sourceKey`. A refused one gives `failure`: `tooLarge`, `malformed`, `version`, `destination` or `credentials`. Every token is `synthetic-token-for-tests`, and no `expect` holds a token.

`data/reviewgate-vectors.json`: the header holds two instructables, `first` and `other`. Each case is `{name, note, record, history, pond, served, expect: {state, locked, shown?, problem?, action}}`. `record` is the device's review record (`accepted`, `seen`, `pins`, and `firstBody` naming the header body whose hash it keeps), or null. `history` is `{kind: "none"}`, `{kind: "ok", stamps, current, acceptedOnPond}` or `{kind: "problem", problem}`, with the problem names of `history-vectors.json`. `pond` is the Pond's version, `"protocol <n>"` for an old Pond, or null before the version check. `served` names the header body the Pond served without revisions. `state` is `legacy`, `current`, `pending` (with the rev `shown`, or null) or `historyChanged` (with its `problem`); `action` is `review`, `trustHistory` or null. Hashes are short synthetic strings: the gate compares them and never recomputes one.

`data/flow-vectors.json`: each case is `{name, note, instructable, events, ticks, expect: {current, done, total, tickable, locked, left, ready, delta?}}`. The instructable is an open ask's payload, `events` its events (`{seq, kind, actor, text?, rev?}`) and `ticks` the device's ticked paths. `expect` gives the current step, the "N of M" count, the paths a tick applies to, the paths a blocking step locks, and what Done still waits for (`left`, `ready`). Where a case gives `delta: {before, after}`, the expectation adds the shared-progress identities ticked and unticked between those paths: a step's id, `@verify`, or `@legacy:<path>` for a step without one.

`data/lookcloser-vectors.json`: each case is `{name, note, old?, new, cwd?, flags: [{kind, location, text}]}`: the review's Look closer flags for what `new` added or changed since `old`, or for all of `new` on a first view. `kind` is `pipeToShell`, `sudo`, `rmRf`, `decode`, `eval`, `nonASCII`, `newHost` or `absolutePathOutsideCwd`. An empty list is the no-match result, which the review shows as "No pattern matched. These checks are incomplete."

`data/stub-vectors.json`: each case is `{name, note, instructable, clients?, expect: {stub, reason?}}`. `stub` true means the client shows the ask only as an update stub, with Skip. `reason` is `pondStub` (the Pond's own stub, recognised by its exact `why` and single step), `unknownKey:<path>` (the first key in document order the client doesn't know, such as `steps[2].substeps[0].shell`) or `unknownDone:<value>`. The known keys are:

- ask: `v title why warning urgency steps verify reply done links from`
- step, sub-step and verify: `do where detail code lang expect url substeps question blocking warning optional required id file`; step and sub-step, with the `docs` feature: also `doc`
- question: `prompt choices multi then`; choice object: `label text`
- reply: `prompt choices`; link: `label url path`, with the `docs` feature also `doc`; from: `session host cwd`
- `done` values: `steps reply message`

The first unknown key in document order decides. Its path joins object keys with dots and writes a list item's 0-based index in square brackets right after the list's key: `shell`, `steps[2].shell`, `steps[0].question.choices[1].tone`, `from.pid`. Unknown keys are checked before unknown `done` values, wherever each appears.

The Swift core has no unknown-key check yet, so those cases, and the cases there only to contrast with them, carry `"clients": ["android"]` and a hand-written `expect`.

`data/display-vectors.json`: each case is `{name, kind, …}`, with the fields of its kind: `reveal`, `revealLine` and `copyText` (hidden characters shown as `⟨U+XXXX⟩`), `linkTitle` and `stepTitle` (how a link and a step URL are titled), `replyWire` and `replyParse` (a choice reply's text and how it is read back), `counter` (the length counter and its trim line), `deepLink` (the ask a `hook://` URL opens) and `sourceKey` (the namespace for a Pond's per-source state on a device). The file's `format` key gives each kind's fields.

## Hand-written rules

`data/append-vectors.json` covers steps an agent adds to the end of its own open ask (the `appendSteps` feature). No implementation is its reference: the cases and their expectations are written by hand in `scripts/gen-append-vectors.py`, which fills in only the canonical bodies and revision hashes, and stops when its own small copy of the rule (or of the amendment id numbering) disagrees with the table. Change the table, run `python3 scripts/gen-append-vectors.py > conformance/data/append-vectors.json`, and copy the file over its `copies`. A `check` case asks whether one body is an append of another. A `chain` case asks whether a device takes a revision history as current, pending or changed, and whether the Pond moves its accepted revision. An `append` case gives what an append call returns: the new body and the ids it added, or the error. The file's `format` key gives the rule and each kind's fields.

`data/doc-stub-vectors.json` has the case shape of `data/stub-vectors.json`, for a reader that takes the `docs` feature (Pond 1.10.0). A reader without the feature skips it, and `doc` stays an unknown key for it. With the feature, `doc` is known on a step, a sub-step and a link, never on `verify`, when it is `null`, or when it is exactly `{"sha256": <64 lowercase hex>, "bytes": <a whole number from 1 to 262144>}` beside a `file` (step, sub-step) or a `path` (link) that is present and not `null`. Any other `doc` is an unknown key at the `doc` itself (`unknownKey:steps[0].doc`, never a path inside it), so the ask is an update stub. `93.0` is not a whole number here, as the Pond reads JSON. No implementation is its reference yet: its cases and their expectations are written by hand, every one with `"clients": ["android"]`, and each expectation agrees with the Pond's own check of that `doc`.

## Settings tables

`data/fields-vectors.json` covers a step's `fields` (the `fields` feature, Pond 1.13.0), recorded from the Pond's `gen_fields_vectors.py`. Its `instructable` cases have the shape of `doc-vectors.json`. Its `canonical`, `hash` and `amend` cases have the shapes of `revision-vectors.json`: the rows are part of the body and its hash, and a changed row names `fields` in the step's `changed` list.

`data/fields-stub-vectors.json` has the case shape of `data/stub-vectors.json`, for a reader that takes the `fields` feature. With it, `fields` is known on a step and a sub-step, never on `verify`, when it is `null` or a list of 1 to 20 objects that each hold a string `label`, a string `value` and, optionally, a boolean `copy`. Any other `fields` is an unknown key at the `fields` itself (`unknownKey:steps[0].fields`). A reader without the feature skips the file. Its cases are written by hand, every one with `"clients": ["android"]`.

## Documents

`data/doc-vectors.json` and `wire/doc-wire-vectors.json` cover documents on the Pond (the `docs` feature, Pond 1.10.0). Both are recorded from the Pond.

`data/doc-vectors.json` has the shape of `instructable-vectors.json`: each case is `{name, kind: "instructable", input, valid, errors, cleaned, pyBytes}`, for a `doc` on a step, a sub-step, a link and in the places it may not go. `errors` are in the Pond's order.

`wire/doc-wire-vectors.json` runs in order against one fresh Pond, as a session and a reader see it. Its cases differ from the transcript format above: `request.token` is true for the Pond token and false for none (no case uses the owner key), and `response.headers` holds `Content-Type`, plus `Cache-Control` and `X-Content-Type-Options` where the Pond sends them. A document read answers text, not JSON: `body` is the text and `bodyBase64` its exact bytes. The file's `format` key says the rest.

## Projects

`wire/projects-wire-vectors.json` covers projects on the Pond (the `projects` feature, Pond 1.19.0), recorded from the Pond's `gen_projects_wire.py`. It runs in order against one fresh Pond, and its cases differ from the transcript format above: each is `{name, kind, request: {method, path, body}, status, body}`, with no `note`, `binds` or `format` key. Every request sends the Pond token and `X-Hook-Protocol: 6`, and every one but the `owner key required` case also sends an approved owner key. Ask ids in paths and bodies are the Pond's own fixed ids, so nothing is bound. In bodies every timestamp is `{time}`, except a revision's `at`. `kind` is `ask` (an answer whose item carries `projectRef`: after a rename, a merge and a move, and a detail with a `moved` event), `projects` (the listing, from `GET /projects` and from a rename or a merge) or `error` (invalid name, a secret-like name, name in use, project changed, ask is closed, owner key required).

`data/project-fold-vectors.json` covers how project names are folded, keyed and compared (the same feature), recorded from the Pond. Each case has a `name` and a `kind`: a `key` case is `{input, key}`, the folded form of a name; a `slug` case is `{input, slug}`, the project key made from it; a `similar` case is `{a, b, why}`, what makes two names alike enough to suggest a merge. `slug` and `similar` cases carry `"clients": ["pond"]`, so a client runs only the `key` cases.
