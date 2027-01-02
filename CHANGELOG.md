# Changelog

All notable changes to Hook (formerly Relay) are listed here. The format follows Keep a Changelog,
and versions follow Semantic Versioning.

## [0.24.1] - 2027-01-02

Hook 0.24.0 was never published. Everything planned for it is in this version.

### Added

- **A painted lake above your queue.** The old fishing scene is gone. The same old man now fishes on a misty lake, painted for dawn, day, sunset and night. Your fish, coins and buckets stay as they are. See [The lake and the fish](docs/using.md#the-lake-and-the-fish).
- **He dresses for the weather.** In rain he wears a yellow raincoat. In snow and in the cold he wears a jacket, a scarf and gloves, and a small fire burns beside him. Weather is off until you turn it on in Settings › Panel › **Weather**.
- **A plain look, if the lake is too much.** Settings › Panel › **Look** › **Plain** turns Hook into a normal Mac panel: no lake, no wood, no fish and no coins. The panel changes at once, and an open ask keeps what you typed. Your fish are still counted, so they are there when you switch back. See [The plain look](docs/using.md#the-plain-look).
- **A trophy room for everything you finished.** Each project you finish hangs there as a fish on a board, with what it landed. The more it landed, the finer the wood. The room is inside the fishing house, with a window on the lake and a warm stove, and your last three trophies hang beside the old man. **Show all** under Finished projects leads there, and so does the menu below the scene. See [The trophy room](docs/using.md#the-trophy-room).
- **Finished projects stay within reach.** A project whose asks are all closed now stands under **Finished projects** at the end of the queue. Until now it disappeared with its last ask. See [Finished projects](docs/using.md#finished-projects).
- **Every project has a log.** Click a project's sign to see everything you did and skipped there, with the fish of each ask. You can reopen an ask from the log. It goes back three months at first, and further if you want.
- **Three heaters for the pier.** The market's **Gear** tab now sells a Pot-Belly Stove (50 coins), a Ruby Lamp (100) and a Copper Canopy (180). They are only for looks and change no fish and no price. The small fire, the Ember Bowl, is always yours.
- **The document window shows pictures from Obsidian notes.** `![[picture.png]]` shows the picture, `[[Note]]` links to the note next to the document, and a click on a picture opens it in its default app. A missing picture now says so.

The heaters change how Hook saves your game, and an older Hook can't use the new file. If you go back to one, it leaves the file alone but shows no fish and 0 coins. They return when you update again.

### Changed

- **A quiet ring while Hook updates.** The hook in the menu bar turns into a small ring that fills with the download. Until now, words appeared there and moved the icons beside it. The percentage is in the right-click menu and in Settings › General › Updates. You see the ring from your next update on.
- **The place on a step is a small tag.** The blue sign across the card is gone: the pin and the place stand on a small tag under the title. The step's number is always beside its title, and the villager has no window frame any more. A step in a box doesn't repeat the box's own place.
- **Steps and answers use the full width.** The old man no longer stands beside a finished step or in the answer box, so your words have more room.
- **You sell your fish at a shop counter.** The fish you choose lie on the ice, and one large **Deliver** button shows the coins they bring. After a sale the coins lie on the counter, and your purse counts up.
- **A quick chore pays 1 coin.** An ask with at most five steps and nothing to answer now always gives a small fish, and a small fish sells for 1 coin instead of 4. Bigger fish sell for the same as before, and the fish you already have keep their price.
- **Settings has a calmer sidebar.** The symbols have one colour instead of coloured tiles, and Hook's connection stands above them over a thin line.
- **Nothing is written over the scene any more.** After a catch, a line such as "Perch landed in Harbour's bucket" covered part of it. You still see the fish, and the bucket still counts it.

### Fixed

- **An answer keeps its words.** You picked a choice, wrote something in its field and sent it with the step's own **Send**. The next **Send** could then send the choice again, without your words. This happened in Hook 0.22.0 and 0.23.0.
- **Asks that waited more than two weeks land their fish.** When such an ask was done, it brought no fish and never showed under **Recently closed**. Now it does both.
- **The queue keeps its place when an ask comes in above.** At the top of the list, a new ask, or one that Undo brought back, could end up out of view above the edge. Now you see it. If you had scrolled down, the rows slid away while you read. Now they stay where they are.
- **The "new asks" notification always leads to the queue.** If the market was open when you clicked it, the queue stayed hidden behind the market.
- **Hook gives its memory back.** Folding the scene or opening a step left memory in use until you quit Hook, more than 20 MB in our tests. Now it doesn't, and Hook also frees memory a few seconds after you close the panel.
- **`hook pond update` survives a lost connection.** It asks again for up to 5 minutes. Until now one dropped SSH connection ended the command, although the update continued on the host.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.23.0] - 2026-12-29

**Renaming, merging and moving need Pond 1.19.0 or newer.** Update Hook on every Mac first, then your Pond. The rest works with the Pond you have.

### Added

- **Mark an answer now, send it later.** **Mark** ticks a question's step and opens the next one, and the session hears nothing yet. **Send 2** at the bottom sends everything that waits. Hold ⌥ to send one answer at once. Marked answers survive a restart. See [Answer an ask](docs/using.md#answer-an-ask).
- **Rename a project.** Click ⋯ on the project's sign and choose **Rename…**. Agents can still post to the old name.
- **Merge two projects** from the same menu. You choose which name stays, and their asks and buckets come together. **Undo Merge** takes them apart again, at any time.
- **Move an ask to another project.** Right-click it in the queue and choose **Move to…**. You have 10 seconds to undo. The session that asked can see the move.
- **Settings › Projects** lists all your projects and their other names. It also shows names that look alike, so that you can merge them or say that they are not the same.

You need this Mac's [owner key](docs/using.md#the-owner-key) to change projects. No fish or coins get lost. See [Projects](docs/using.md#projects).

### Changed

- **The open step is one card.** The title, the place, the instruction, the command and what you should see lie together. The place has a blue sign of its own under the title, so you find it at a glance.
- **Report moves into the step's ⋯ menu.** Mark as Done, Copy Command and the new Copy Step as Text are there too.
- **Answers look like the rest of the boathouse.** Choices are wooden planks, and your pick turns to brass. Where a step said "Not sent", a small letter now shows that its answer still waits.
- **No more bucket below the last step.** It showed up when an ask was ready for Done. The bucket is still on the project's sign, on the project's page and at the bottom when you catch a fish.
- In Settings, Projects is ⌘4. Notifications, Agents, Documents and Privacy move to ⌘5 to ⌘8.

### Fixed

- **Antigravity CLI gets all of Hook.** Until now it loaded only the posting guide, although Hook said that everything was set up. Hook repairs this by itself after the update.
- **Codex keeps your tool approvals.** If you chose Always allow for one of Hook's tools, Hook called your `config.toml` broken and stopped updating its part. Both now work together.
- **Weather warnings that have no region code now show**, such as coastal warnings for France. Hook finds them by the name of your region, or by their drawn area when it touches the square of about 10 km around your place. If you choose another place in the same region, Hook fetches the warnings again at once.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.22.0] - 2026-12-24

**Update Hook on every Mac before you update any Pond to 1.19.0.** From that version on, a Pond keeps the names of your projects. An older Hook still works with it, but does not group your asks by project.

### Added

- **A new look for an open ask.** The title, the reason, the fish you get and your progress share one wooden board. A step with sub-steps is a wooden box, and the step you are on is one card. The board and each closed box show how many steps are done, such as 3/8, with a mark for each step or one bar when there are more than ten. The top bar shows the count too.
- **Done plays the catch.** The fish of the ask flies into the bucket, and then the panel moves on. It takes 1.3 seconds. Any click or key skips it, and **Undo** or ⌘Z takes the Done back.
- **Two settings for this in Settings › Panel.** **Catches and rewards** shows the fish with animation, without animation, or not at all; you catch the same fish either way. **Step count on closed steps** hides the count and the marks on closed boxes.
- **Fold the game scene** with the arrow button below it, or with ⌃⌘S.
- **See how an update is going.** The menu bar shows the download, the check and the installation. If an update stops halfway, Hook says so and offers **Try Again** and **Show Log**.

### Changed

- **Asks are grouped by project, however the name is written.** "Print Shop" and "print-shop" are now one project, on any Pond and on This Mac. Your project filter and folded groups carry over.
- **Their buckets join too.** Every fish keeps its kind, size and price. A joined bucket can hold more than its size, for example 11 of 8. Nothing is lost: new fish go to the keep net at half price until you sell some, as with any full bucket.
- **Weather warnings are more up to date.** With **Real** weather, Hook asks for them every 5 minutes instead of every 15, and shows none that it fetched more than 10 minutes ago. If you choose another place, choose its warning region again. See [Privacy](docs/privacy.md#weather).
- **The weather card is smaller.** It shows the temperature, the place and the time. Turn on wind, relative humidity or the condition in Settings › Panel › **Weather card**.
- The queue shows the fish an ask gives and its price, such as "Medium perch · sells for 8 coins".
- Links in a step look like buttons, and the copy button of a command is an icon.
- While Done waits for a session's next steps, it shows until what time. **Skip** still works.
- The panel shows no scroll bar and no longer bounces at its ends.
- The game scene is a little taller where there is room, and clouds now color the water.
- **Update Pond…** offers Hook's own updater first on a Pond that Hook manages. A command you saved runs only if you choose it.
- If the `hook` command points to a developer copy, Hook asks before an update switches it to the release. Your files and branches stay.

### Fixed

- A failed copy during an update could leave your Mac without a working Hook. The new copy is now checked before the old one is replaced, and the old one comes back if the swap fails.
- Opening a project, or going back from one, could open an ask you didn't click.
- The notice about a corrected ask goes away as soon as you accept the correction.
- If someone else closes an ask just before your Done is sent, Hook tells you that there is no fish this time.
- **The fisherman walks on the pier.** He gets up from his seat and walks along the planks. Before, his feet were below the deck.
- **Rain and snow fall over the whole scene.** Before, the right side stayed dry. Every place now has rain rings on its own water, more of them in heavy rain, and a storm makes the water choppy.
- **The sky stays where it is when he walks.** Clouds, stars, the sun and the moon no longer slide along with the scenery.
- **Clouds hide the sun, the moon and the stars.** Before, they showed through a closed sky as grey shapes.
- **The text on a step's card is easier to read.** Everything starts at the same edge as the title, the text under it has one size, and a long setting name no longer breaks into three lines beside its value.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.21.1] - 2026-12-21

Hook 0.21.0 was never published. This release has everything planned for it.

### Added

- The fishing game grows a market and a gear cabinet. Choose Market from the menu in the fisherman scene and walk to the stall: a price board shows what each fish sells for, Deliver pays coins, and a cash book keeps every sale and purchase, with a few seconds to undo. The Gear tab sells bigger buckets, and a fish that lands on a full bucket goes to the keep net. The world now runs open water, Willow pier, Fishing house, Market.
- Weather behind the fisherman scene: Settings › Panel › Weather is **Off** by default, **Random** makes up weather on your Mac, and **Real** follows a place you pick. Real shows the forecast, the real sunrise and sunset, and warnings from MeteoAlarm and the national weather service that issued them. Only a point rounded to about 10 km is stored or sent. See [Privacy](docs/privacy.md#weather).
- A new Settings window with a sidebar, search, and back and forward buttons (⌘[ and ⌘]). Every setting works as before.
- A private address for a Pond that Hook installed: `hook pond private on` gives it an HTTPS address on your Tailscale tailnet, and Settings › Queue › Pond has a **Private connection** row. Funnel stays off, and every device still needs an invite, a code and your approval. See [Run your own Pond](docs/run-your-own-pond.md#a-private-address-on-your-tailnet).

### Fixed

- The selected ask in the queue stays on one you can see. It no longer lands on an ask inside a collapsed group, and it no longer jumps when that ask closes elsewhere.
- Queue rows wrap at the largest text size instead of cutting the text.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.20.2] - 2026-12-02

### Added

- `hook pond adopt` moves an existing single-service Compose Pond to a signed managed release in a maintenance window: `prepare`, `inspect`, `fence`, `open`, `abort` and `attach`. It snapshots the idle original volume, restores it into a candidate, verifies both copies, and keeps a private recovery journal. Before `open`, `abort` restores the original service. `attach` saves the local management receipt on the Mac's existing profile. See [Adopt an existing Compose Pond](docs/adopt-a-legacy-pond.md).

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.20.1] - 2026-11-30

### Fixed

- Running the bundled CLI, MCP server or Python helpers could create bytecode files inside Hook.app and invalidate its signature. These tools now leave the signed app contents intact.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.20.0] - 2026-11-28

### Added

- Moving an existing Mac to its own Pond key: Settings › Queue › Owner Key shows this Mac's **Approved key ID**, and on a Pond armed for the Mac migration (Pond 1.17.0, feature `macMigration`), **Adopt this Mac key** moves the Mac from the shared credential to its own approved key. Hook first checks both credentials with the Pond and reads the queue with the Mac key alone, and only then changes the saved connection. The Pond's operator arms and finalizes the migration over SSH (the Pond's README, "Adopt the existing Mac on an upgraded Pond").

### Changed

- The conformance vectors stamped with the Pond's version name Pond 1.17.0.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.19.0] - 2026-11-27

### Added

- An ask's `brief`: Markdown of up to 8000 characters with what the session would have said in chat (the why, the context, the links it used). `relay post`, `relay amend` and the MCP tools send it to a Pond that lists `brief` (Pond 1.14.0), and send the ask without it, with a note, to an older one. The schema, the skill and the tool descriptions say how to write one.
- The protocol for **Ask about this**: `POST /asks/{id}/ask-about` on a Pond that lists `askAbout` answers the owner's question about an ask with Claude Haiku 5.5, from the ask and its brief, and stores the events `ask_about_question` and `ask_about_answer`, which never wake a session. The ask's text and brief go to Anthropic's API only when the owner asks ([privacy](docs/privacy.md#ask-about-this)).
- A step's `fields`, a settings table of label and value rows for form settings and config values: `relay post`, `relay amend`, `relay append` and the MCP tools send it to a Pond that lists `fields`, send each row as a sub-step to an older one with a note, and hint when a `detail` lists three or more settings.
- Join a Pond from a pasted invite link, a scanned QR code or a `hook://` link. The Mac keeps its device key in the Keychain. Settings › Queue › **Devices** shows the devices and agents waiting to join: compare the code, approve with Touch ID or your password, and revoke one after you confirm. Needs a Pond that lists `admission` (Pond 1.16.0); older Ponds keep the pairing they have.
- `hook host enroll` lets a CLI or MCP agent join a Pond with an invite, under its own credential, kept in the macOS Keychain or the Linux Secret Service. Each enrolled agent has its own edit keys and event cursors.
- `hook pond install`, `status`, `update` and `rollback` install and keep a managed Pond on a Linux host over SSH. They pick a stable signed Pond release in Hook's range, check its digest and signature before use, take a checked snapshot before an update, and keep a recovery copy on rollback. Settings › Queue takes the SSH host and folder and runs the bundled updater; an unmanaged Pond gets a link to the operator guide.
- Hook on the Mac shows a step's `fields` as a settings table, with Copy on a copyable row. Accepting a correction that adds or changes a copyable row needs Touch ID, as a command does.
- An ask's brief shows under its why as **Background**, collapsed. On a Pond that lists `askAbout`, the Messages box switches between **Message the session** and **Ask about this**; an answer offers **Ask the session** to send the same question on.
- A fishing scene at the top of the queue: Willow pier and the fishing house, lit by your Mac's clock. Settings › Panel › **Animate the scene** keeps it still, as Reduce Motion does.
- The DMG opens a branded window: Hook on the left, Applications on the right, drag to install.

### Changed

- The Mac ask's main button reads **Send** while the ask holds step answers, a reply or a message you haven't sent. One press sends them in that order and keeps the ask open; it never closes the ask. With nothing left to send it reads **Done**, which closes the ask. ⌘↩ presses whichever it shows, and in the list it opens an ask with unsent changes and sends them. The "You have an unsent answer" warning, Send & Done and Discard & Done are gone. A command or settings step without a question still needs a tick; one that asks for its output is done once that answer is sent. The protocol, the events a session reads and the conformance vectors are unchanged ([Answer an ask](docs/using.md#answer-an-ask)).
- The owner's answers take up to 8000 characters on a Pond that lists `longAnswers` (Pond 1.15.0), as messages do: a free-text answer and the words on a pick. An older Pond keeps 1000. Sessions read a long answer as they read a long message, cut at 8000 characters with the rest named (`relay status <id> --json`). The answers and choice conformance vectors test 8000 accepted and 8001 refused.
- An approval that already reaches the owner through its own prompt (a Telegram bot such as an SSH lease or cert request, a 2FA push, a system dialog) is no longer a Hook ask: the agent instructions and the instructables skill say to mention it in one chat line at most, and `relay post` refuses an ask whose every required step only says to approve, confirm, tap or accept such a prompt.
- An ask is the whole walkthrough: `relay_post`, `relay_amend`, `relay_append` and `relay post --help` list the rules (every click a sub-step with its link, settings in `fields`, a secret's creation steps before its Keychain command), the instructables skill shows a before and after, and Hook hints when a step says to create a key, token, rule, account, webhook or app on a website with no sub-steps and no link.
- When an ask has something unsent, the footer button reads **Send**: it sends the step answers, the reply and the message, in that order, and keeps the ask open. With nothing left to send it reads **Done**. The unsent warning and its Send & Done and Discard & Done buttons are gone.
- Answers take more than one line: Return sends, Option-Return adds a line. A long or multi-line answer shows as a block with Copy, and the status line says how many lines it has. An answer over the Pond's limit shows a counter and stays unsent until it fits, instead of failing after Send.
- Typing in a large ask stays fast: a keystroke redraws only its own question.

### Fixed

- A key Hook can read only after you allow it in macOS (for example after a rebuild) is no longer shown as "Not set up": Settings › Queue and a Notice offer **Allow Keychain Access**, and Hook checks the key works quietly before it calls it approved. A key that belongs to another copy of Hook says so.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.18.0] - 2026-11-21

### Added

- Settings › Queue › Owner Key › **Devices…** lists your devices with when each was set up and last used, and revokes one. A Mac without a working key, or one whose setup stopped at "too many keys", asks you to confirm the revoke on Telegram with a code. Needs a Pond that lists `ownerRevokeRequest` and `ownerKeyDates`; older Ponds show names only.
- Documents on the Pond, in the protocol: a step's `file` or a link's `path` can carry `doc`, the fingerprint of the document it points at, and a Pond that lists `docs` (Pond 1.10.0) keeps a checked copy of the text for the phone. Sessions never write `doc`. Hook checks it as the Pond does, and a correction that changes only a document needs Touch ID to accept, like a changed file.
- `relay post`, `relay amend`, `relay append` and the MCP tools copy the Markdown or text file a step or link points at to a Pond that lists `docs`, and print a note for each one they couldn't copy (`notes` in the MCP results). A correction keeps the copy the owner saw unless you pass `--refresh-docs` (`refreshDocs: true`).
- `relay docs <id>` lists the documents an ask carries on the Pond, `relay docs <id> get <n>` reads one checked against its fingerprint, and `relay docs <id> release` releases them once the ask is closed (MCP `relay_docs`, `relay_doc`, `relay_docs_release`), so an agent that takes work over can read the plan.

### Changed

- The agent instructions and the instructables skill keep quick actions in chat while the owner is there (a tap, a glance, one short step on a device in front of them), and status notes such as "I'm waiting for you to do X" are never asks. Hook is for actions done later or away from the chat, credentials, unreachable machines, and decisions or checklists that need follow-up.
- A long Notice folds to a short line with Details. Open, it shows the whole text at full width, with its buttons on their own row, so a wide button no longer squeezes the text into a narrow column.
- The Notice for a review key Hook can't read says in plain words what happened and what it locks. Try Again asks macOS for the key again. Start Over… (formerly Reset Review Records…) first says what you lose, then asks for Touch ID.
- Owner key setup explains the Pond's refusals: when the Pond has no free slot, it says to revoke a device you no longer use, then set up again.

### Fixed

- A reply, message or other owner act that fails on a slow network is retried automatically instead of showing an error, and is never sent twice. Sends wait up to 30 seconds, and a failed request logs its timing in `hook.log`.
- Hook says when macOS Local Network privacy may be keeping it from a Pond on your network, with a button to the setting.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.17.0] - 2026-11-20

### Changed

- A Hook that runs from a clone of `xooxoxxo/hook` and isn't a developer's build (the config has no `"updateMode": "developer"`) moves to the release download at its next update: Check for Updates downloads the release, checks it against `SHA256SUMS` and installs it to `~/.local/share/hook/current`, with no git or compiler. The clone is left as it is. Settings › General › Updates says so beforehand. The app's source is moving out of the public repo, so its clones won't build the app.
- A clone of `xooxoxxo/hook-app`, the app's new source repo, updates like a developer checkout: it moves to the release tag and rebuilds.
- Includes the fixes of 0.16.1.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.16.1] - 2026-11-16

### Fixed

- Pond connections wait briefly for the network to become ready at startup. The whole request is limited to 12 seconds, including connection waiting and slow responses. Failed owner actions are not replayed by Hook.
- A failed Pond connection no longer claims that the whole Internet is offline. Bounded, redacted error codes help diagnose failures without recording endpoints or credentials.
- Mac builds include a Local Network usage explanation, and release verification rejects apps without it.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.16.0] - 2026-11-16

### Added

- Each release has a signed, notarized `Hook-<version>.dmg`: drag Hook to Applications and open it. At its first launch Hook installs the `relay` command, MCP server and skill from inside the app, sets up your agents and opens setup, with no Terminal step. Opened from the disk image or a temporary copy macOS made, Hook first asks to be moved to Applications, and offers to move itself when it can.
- Hook can live in /Applications: the config records the place (`appPath`), and updates replace the app there. `install.sh --app <path>` sets it.
- Agents can add steps to the end of an open ask they posted, after your answer, with `relay append` or the `relay_append` MCP tool. Nothing you saw changes, so there is no review. It needs a Pond that lists `appendSteps` (Pond 1.9.0). `relay status --json` and `relay_status` list the additions in `appends`.
- Steps an agent adds after your answer show under a divider ("Added after your answer · 14:02"), the queue card gets a "+N steps" tag, and one notification says how many arrived. While an agent says more steps follow, Done waits up to 10 minutes and the ask shows "Waiting for next steps…". Skip always works.
- A question can say more steps follow its answer (`"then": "steps"`). The agent rules tell sessions to add next steps to the same ask instead of posting a new one.

### Changed

- The release's `SHA256SUMS` lists the zip and the DMG. The CLI, MCP server and installer are sealed inside Hook.app too.
- Settings › Queue: “Pair an iPhone” is now “Pair a phone”. The same code sets up Hook on Android.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.15.5] - 2026-11-13

### Added

- Every queue group (project or urgency) collapses: click anywhere on its header. ⌥-click collapses or expands every group, and Collapse All and Expand All are in the queue menu and a group header's context menu. Recently closed keeps its own state. Groups stay collapsed across launches.
- A collapsed group shows its newest ask under its name. Section counts are pills.
- Settings › Documents › Viewer: pick a theme (System, Paper, Sepia, Night), your own colours for the background, text, headings, links and code, and a reading width (Full, Wide, Narrow). Open viewer windows change at once.
- While a viewer, Settings or crash report window is open, Hook shows a Dock icon, so ⌘-Tab and ⌘-` bring it back. The menu-bar menu lists open documents.

### Changed

- Section headers no longer have a chevron; the whole header row toggles.
- Settings: Documents and Privacy have their own tabs (⌘6, ⌘7); General is shorter.
- Review… on the crash bar opens Send a Crash Report in its own window, like Settings, instead of a sheet on the panel. Closing the window keeps the bar.

### Fixed

- The queue no longer enters an AppKit layout loop when undo expires while a section header is hovered and the panel regains focus.
- Clicking the Recently closed arrow did nothing.
- The first click on an ask in the panel opens it while another app has focus. Before, it only focused the panel.
- The document viewer fills its window and reflows as you resize it. Tables wrap between words and scroll sideways only when they can't fit.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.15.4] - 2026-11-09

### Fixed

- Reports on Verify show the reported indicator after Pond saves them. A numbered step named verify keeps its own report. Reporting on Verify needs a Pond with the matching fix.

### Changed

- Keep simple approval-only requests in chat. Use Hook for owner actions and checklists.

<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.15.2] - 2026-11-06

### Added
- Portable `RelayCore` and `RelayUI` libraries support macOS 14 and iOS 17. Mac-only
  filesystem, Keychain, integration and window capabilities stay in separate modules.
- Settings can show a short-lived phone setup code after authentication and manage
  independently approved device keys, including revocation.
- Pond 1.5 shared progress keeps ticks and unticks consistent between devices, with
  revision validation and protection against stale reads and source replacement.

- An opt-in synthetic Codex session-delivery proof covering idle turns, active steering, duplicate suppression and runtime restart; it does not attach existing desktop chats.
- A `hook://` URL scheme next to `relay://`. `hook://show` and `hook://i/<uuid>` bring Hook
  forward; `relay://` links still work. Copy Link uses the local HTTP address so another app
  claiming `hook://` cannot intercept copied ask links.
- A notification about asks (one new ask, "N new asks", or the away summary) shows the fish on
  the hook, in the app icon's colours, as its thumbnail on the right. macOS always shows the app
  icon on the left, so the fish is what tells an ask from Hook's other notices, which carry no
  image. The image comes from `Resources/Notification/ask-fish.svg` through
  `scripts/menubar-glyphs.sh`, and the gallery shows it (`notification-fish`).

### Changed
- Closed-ask links use a quiet system notification without focusing the panel, with compact
  inline feedback when notifications are unavailable.
- Ask-wide warnings appear above steps; explicit step warnings appear without blocking
  and remain visible when completed instructions are revisited. Ask-wide posting needs Pond 1.6.0.
- Keep quick, low-risk clarifications in chat. The skill and agent rules still route owner
  actions, consequential decisions, merge approvals and release approvals through Hook.
- Panel controls accept the first click while another app has focus, including the group
  and filter menu. The click no longer only focuses the panel.
- `relay post`, `relay_post` and `relay amend` refuse a step that only points at Hook's own
  controls ("Pick an answer below", "Reply with …", "Press Done after answering") and a `verify`
  that only restates the reply or Done ("Look at the reply you sent"). The reply box, the
  questions and the Done and Skip buttons already show. A step with `code`, `url`, `file`, a
  question or sub-steps, or a `where` that names another app, passes. Rules:
  `lint_hook_controls` in `clients/relay_lint.py`, with new shared vectors.
- The instructables skill and docs say so near the top, and `verify` is optional: only for a real
  check in the world. The examples no longer point at Hook's controls.
- Settings › Queue › Send a test ask no longer has a "Press Done" verify step.
- `relay post`, `relay_post` and `relay amend` refuse a `do` that is more than the owner's one
  action: three or more actions ("Install X, create Y and add Z"), two in more than 60 characters,
  or any `do` over 60 characters. A short click path ("Open Settings and click Save") passes, and
  `verify` gets only the length check. Rules: `lint_do_title` in `clients/relay_lint.py`, with new
  shared vectors.
- The instructables skill and docs say `do` is the owner's one action in a few words, with what a
  command does in `detail` and what to see in `expect`. The examples that listed several actions
  in one `do` are shorter, and so are the Codex, Cursor and Warp owner steps and the CLAUDE.md
  migration ask's `verify`.
- The rules file Hook writes into each agent (`~/.claude/rules/hook.md`, `AGENTS.md` and the
  others) now says to correct a wrong or missing step in an open ask in place with `relay_amend`
  (`relay amend`), keeping every step's `id`, instead of closing it and posting a new one, which
  loses the owner's ticks and answers. `relay done` is for when the need is gone.

### Fixed
- Updating Hook now updates Claude Code's installed plugin too, not only the local marketplace
  folder: after `claude plugin marketplace update hook` it runs
  `claude plugin update hook@hook --scope user`, so Claude Code stops running an old copy of the
  skill. If `claude` is missing or a command fails, the new files stay in place, the sync says
  so and doesn't fail, and the next sync runs the commands again. Before, a failed refresh left
  the plugin folder marked "edited by you".
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.15.1] - 2026-11-05

### Fixed
- The app icon fills the icon shape on macOS 26 and later, instead of sitting small inside a grey
  system frame. The icon is now an Icon Composer icon with full-bleed art, compiled into
  Assets.car, so the system masks it to its own shape. macOS 14 and 15 show the same art as a
  rounded tile.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.15.0] - 2026-11-04

### Added
- Hook has its own app icon: the chrome hook and the lime worm on a purple sunburst. At 16 and
  32 px, where the full art blurs, a flat version with only the hook and the worm takes its
  place. It shows in Finder, Spotlight, notifications, About and the setup window.
- The menu bar shows Hook's own glyph: an outline hook while nothing new is waiting, and a filled
  fish on the hook while an ask you haven't seen is waiting. The fish replaces the red dot. Both
  are template images, so macOS tints them for a light or dark bar, and the item keeps one width.

### Changed
- VoiceOver reads "new ask" on the menu-bar item while the fish shows.
- The product guide describes the hook and the fish instead of the old badge.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.14.0] - 2026-11-04

### Added
- A choice that needs words (an instructable choice `{"label": "Mix", "text": "What should change?"}`)
  gets its own text box right under the selected row. Send delivers the choice and the words
  together, as `choice: Mix · <words>`. Needs Pond 1.4.0; plain string choices are unchanged.
- Messages and problem reports take up to 8000 characters on Pond 1.4.0 (Telegram splits past
  4096). The counter shows past 80 % of the limit, and a paste over it is kept and says how much
  to trim. An older Pond keeps 1000 and 300.
- Markdown front matter shows as one quiet strip above the document: tags as chips, created and
  status inline, the other keys behind "N more". Malformed front matter stays collapsed and raw.
- Every quit logs its cause. A quit you didn't ask for (not a logout or an update) shows the crash
  bar at the next launch, "Hook was closed: <cause>", and offers to send the log.
- Settings › General › Privacy › Save Diagnostics… writes one redacted file to attach to an issue.
- MetricKit's crash, hang, CPU and disk-write diagnostics go to hook.log.

### Changed
- Report a problem sits at the bottom right of an expanded step and opens inline in the step; the
  step header is title and chevron again.
- The "?" help buttons are small outlined glyphs, centred on their label's line.
- `relay integrations migrate claude-md --dry-run` prints the change it would make. docs/using.md
  and docs/security.md are up to date (This Mac mode does check GitHub for updates and issues).

### Fixed
- After an update Hook no longer freezes at launch behind the Keychain prompt. No Keychain call
  runs on the main thread: the panel, the local server and the queue come up at once, and asks
  stay locked as "Waiting for Keychain access" until you answer the prompt.
- The panel's Send for step answers sent nothing.
- The current step's badge in dark mode, a Done in the first seconds after launch, stale retries
  after a 409, and the queue rebuilding every requirement on each change.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.13.1] - 2026-11-04

### Fixed
- On macOS 27 Hook quit the moment it checked notification permission: when Settings opened, and
  when it offered a crash report at launch, which turned one crash into a loop on every launch. The
  system now answers that check on a background queue, and Hook's callback no longer assumes the
  main thread.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.13.0] - 2026-11-04

### Added
- Agent integrations. Hook sets itself up in every coding agent it finds on the Mac: its MCP
  server, the instructables skill, one instructions text and, where the agent has one, the
  replies hook, each the agent's own way (its CLI, a plugin, a file Hook owns, one key, or a
  marked block). 18 agents: Claude Code, Codex, Gemini CLI, Antigravity CLI, Copilot CLI,
  VS Code Copilot, Cursor, OpenCode, Zed, pi, Devin, Factory Droid, Kiro, Amp, Cline, Goose,
  Junie and Warp. Antigravity CLI, VS Code Copilot, Devin, Factory Droid, Kiro, Amp, Cline,
  Goose, Junie and Warp are set up from their docs and fixture tests and are not tested on a Mac
  yet. Every config names a stable path, so an update changes content, never config. The
  agent table is data, `integration/harnesses.json`, and each release carries its bundle in
  `support/integration`. See [docs/agents.md](docs/agents.md).
- `relay integrations status|sync|reinstall|accept|diff|remove|migrate|set` (also
  `hook integrations`). A manifest, `~/.config/relay/integrations.json`, records every file, key
  and block Hook wrote with its hash, so status tells installed, outdated and edited apart and
  remove takes out exactly what Hook wrote. A file you edited is never overwritten without
  `--force`, which saves a `.bak` first; a file that doesn't parse is never rewritten.
- It runs at the end of every install and update, 30 s after the app launches when something
  changed, and daily. New agents are set up automatically unless Settings › Agents › Set up new
  agents automatically is off.
- Steps only you can do (trust Hook's hook in Codex, reload Cursor, add Hook's rule to Warp, the
  CLAUDE.md section) arrive once each as an ask. A sync you didn't start sends the files you
  edited as one ask, Keep mine or Use Hook's per file.
- `relay hook replies --format claude|gemini|kiro|cursor|copilot|plain`: the replies hook in
  the shape each agent's hook reads, per prompt with a cursor per session, or at session start
  with the last 24 h. It never launches Hook and always exits 0.
- Settings › Agents: the agents on this Mac in a list, and the selected one's pieces, each with
  its state, "?" and a folder button. A piece marked Edited by you has a Fix… menu: Keep Mine,
  Show Difference and Use Hook's. Reinstall All and the automatic setup checkbox are below. The
  setup window's agents page lists them too.
- The skill and the instructions tell agents without a per-prompt hook to call `relay_list` at
  the start of a session and `relay_status {id}` before waiting.
- Required steps before Done (needs Pond 1.3.0):
  - The keys: `required: true` on a step or sub-step, and the ask-level `done` list of
    `steps`, `reply` and `message`. `relay post`, `relay_post` and `relay amend` refuse them on
    an older Pond and in This Mac mode, and lint the ones nothing could finish
    (`clients/lint-vectors.json` gains `required-*` and `done-*` cases).
  - Done stays disabled until every required item is finished; Skip always works.
  - Required items are marked by a badge on the step number and a tinted row, which clear the
    moment the item is finished.
  - Telegram shows no Done button while something is left.
  - `relay status` prints "Left before Done: step 2, the reply, a message" or "Ready for Done",
    and `--json` and `relay_status` carry `requirements`.
  - The skill explains when to use `required` (finishing) and when `blocking` (order). See
    [docs/instructables.md](docs/instructables.md#before-done).

### Changed
- `relay amend` and `relay_amend` now run the same lint and Pond-version check as
  `relay post` on the corrected instructable, before anything is sent.
- `ownerEvents` in `relay status --json` and `relay_status` lists only the owner's acts, so the
  Pond's `progress` events (the owner's ticks) never show there.
- Claude Code moves to the Hook plugin (`hook@hook`, carrying the skill and the replies hook)
  and the rules file `~/.claude/rules/hook.md`. They replace the CLAUDE.md section you pasted
  and the replies hook in `~/.claude/settings.json`, which the first sync removes once the
  plugin's hook runs: a section a Hook release shipped at once, an edited one only after you
  answer its ask. The MCP server stays a user-scope `relay` server, so tool names and
  permission lists don't change. See [docs/claude-code.md](docs/claude-code.md).
- The Connect tab is now Agents. `install.sh` no longer runs `claude mcp add` or links the
  skill, and `--uninstall` runs `relay integrations remove --all` first.
- `relay replies --new --hook` is now the 0.12 name of `relay hook replies --format plain`, with
  the same output.
- The MCP tools and the `relay` command moved from docs/claude-code.md to docs/agents.md.

### Removed
- `docs/claude-md-section.md`, and Settings › Connect › Copy CLAUDE.md section. The release
  zip's `support/docs` folder goes with it.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.12.0] - 2026-11-03

### Added
- Crash reports. Hook marks each run in `run-state.json` and, when the last one ended badly,
  docks a bar above the status bar: "Hook quit unexpectedly", with Not Now and Review…. Review…
  opens Send a Crash Report, a sheet with exactly what a send delivers: the Hook and macOS
  versions, the CPU type, the exception and Hook's own frames from the macOS crash file, the
  source and Pond version, and the last 40 lines of the activity log, redacted again, with each
  redacted value tinted. The crash file itself is never attached. Each crash is raised once, by a
  12-character signature, and one notification points to the bar when notifications are allowed.
- Send to GitHub (the default): one unauthenticated search for the signature, then a prefilled
  issue in your browser for you to submit (template `crash.md`, label `crash`), the open issue
  with a comment on the clipboard, or "Fixed in 0.x. Update Hook." when a newer release closed
  it. A long report is trimmed to fit the link and also copied in full. Only an issue filed by
  the repo's owner, a member or a collaborator, or one labeled `crash-confirmed` by a triager,
  counts as an existing issue, so an issue someone else opens with a copied signature can't
  capture the report; only links to the Hook repo's issue pages are opened.
- Send to My Pond, once your Pond and this Mac's owner key are set up: the report goes to your
  own Pond, owner-signed. On Pond 1.2.0 it is a Hook bug, with no Telegram message, and a repeat
  of the same crash adds an occurrence; an older Pond gets a plain ask.
- Settings › General › Privacy: Crash reports (Ask Each Time, Send Automatically, Off), Send to
  (GitHub, My Pond) and the activity log's size with a Finder button. `config.json` gains
  `crashReports` and `crashReportTarget`. Off shows and sends nothing.
- The activity log, `~/Library/Logs/Hook/hook.log`: one line per typed event, so ask contents,
  tokens, the owner key and Pond addresses can't reach it, with error messages redacted. It
  records the screens opened, actions by name, and failed Pond requests with their HTTP status
  and route template (a repeat of the same failure once, until a request works). It
  rolls to `hook.1.log` at 512 KB and is mirrored to the system log. The new
  [docs/privacy.md](docs/privacy.md) and a SECURITY.md section say what it and a report hold.
- Report on a step: an open step with code or a tick ends with a Report button, and the step's
  and the card's context menus have Report a Problem…. The note box docks above the bottom bar;
  Return sends, Esc cancels. A reported step shows only a filled icon, with a tooltip, until the
  session corrects it. Without an approved owner key, Send reads Set Up Owner Key… and the note
  waits for the key. Not on closed asks or This Mac.
- Messages (Pond 1.2.0): an open ask has a Messages section after the replies, for a side note
  to the session that posted it, like typing in its chat. It answers and closes nothing, and only
  that session sees it. ⌘↩ sends; ⌘L focuses it on an ask without a reply prompt; a card's
  Message Session… opens the ask with the field focused. Not on This Mac.
- Clients for Pond 1.2.0: `relay wait` wakes on an owner message and prints it quoted, the
  replies hook shows messages only to the posting session, and `relay status` and `relay_status`
  list them (`messages: [{text, at, verified}]`). Only a message signed with the owner key is
  `verified`; one written with the shared Pond token prints as `unverified message (not from the
  owner's key)`, never as an owner message. `relay list --kind ask|bug` and `relay_list {kind}`
  list one kind, a bug with its count; on a 1.1.0 Pond the client filters by kind itself. The
  skill says a message is the owner typing in chat, never an answer, and that sessions act only on
  verified ones and report the rest to the owner.
- Debug builds have a Crash Now menu item, for testing the crash path.
- `relay post` and `relay_post` refuse an ask that leaves a value to copy inside a step's `do`
  (a URL, an IP or host:port, a path, a `key=value`, a backticked or quoted command, a long id
  like `qwen2.5:14b-instruct`), with the same field-error output as the Pond's validation:
  `steps[3].do: "…" is a value to copy: put it in code (or a URL in url)`. Each value goes in its
  own sub-step's `code`, a page in `url`. The rules are `clients/relay_lint.py`; other clients
  test their copies against `clients/lint-vectors.json`.

### Changed
- The status bar starts with the profile, This Mac or your Pond by its context ("Personal"), and
  a menu to switch between them. Beside it is one quiet word: "Pond" in green when the Pond is
  fine, nothing on This Mac when all is fine, and otherwise the state (Offline, Not ready,
  Connecting…, Updating…) in its colour.
- The queue header reads "Queue". The waiting count stays in the menu-bar tooltip and VoiceOver.
- Settings: a row's secondary action (Show config.json, Check for Updates…, Show in Finder, Open
  Login Items, Update Pond…, Check, Presence Settings…) is a small icon button on the value's
  line, with a tooltip, instead of a button under the value.
- The update check asks `api.github.com/repos/xooxoxxo/hook`, the repo's name since the rename.
- The updater's log moved to `~/Library/Logs/Hook/update.log`, next to the activity log; Hook
  moves the old `~/Library/Logs/Relay/update.log` once.
- Hook still needs Pond `^1.1.0`. Crash reports filed as bugs and Messages need Pond 1.2.0;
  below it, a report goes as a plain ask and Messages stay hidden.

### Correction to 0.11.0
- Report a Problem shipped without a way to reach it in the UI; 0.12 adds it.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.11.0] - 2026-11-03

### Added
- Hook reviews step corrections. Every revision of an ask is hashed; Hook checks the whole chain,
  pins every hash it has seen, and renders only from a revision whose hash checked out. A
  correction locks the whole ask until you accept it here: no copy (button, ⌘C or text
  selection), no links or files, no Done, answers, replies or ticks. Skip always works.
- The review is one cumulative diff from the version you last accepted on this Mac (the full
  content when this Mac never showed the ask), with every reason the session gave and "Look
  closer" flags for new hosts, `sudo`, pipes into a shell, decoding, `eval` and non-ASCII code.
  Accepting a changed command, link or file asks for Touch ID (or your password).
- Acceptances, seen marks and pins live in `reviews.json`, each record sealed with a key in the
  Keychain item "Hook review seal". A Keychain that refuses the key keeps corrected asks locked,
  and so does a seal item that is there while `reviews.json` is gone; Reset Review Records… in
  the Notice (Touch ID) starts the records and owner keys again. Hook uses a seal item only when
  `reviews.json` names it (an HMAC under the seal key), and an owner key only when its record
  carries an HMAC under that seal; a process running as you that can read the seal, or rewrite
  `reviews.json` too, can still plant both: see "Keychain items" in SECURITY.md.
- Steps keep their ticks and answers across a correction by their stable ids; changed steps lose
  their tick and show Changed or New until ticked.
- Report a Problem: a one-line note about one step goes to the posting session as a quoted
  report. It needs this Mac's owner key. (Correction: it shipped without a way to reach it in
  the UI; 0.12 adds it.)
- The owner key: Settings › Queue › Owner Key › Set Up This Mac… makes a key for this Mac in the
  Keychain ("Hook owner key") and shows a six-digit code; approve the Pond's Telegram request
  only when it shows the same code. The Pond stores only the key's hash. Hook sends it on owner
  acts, only over https (or plain http to this Mac itself) and only to the scheme it was set up
  on; Settings says "Not used on this address" when the Pond URL is on another. Accepting a
  correction always needs it; Require the owner key, offered once two Macs are approved, stops
  sessions and scripts from answering, pressing Done or reopening as you.
- SECURITY.md has a threat model and the residual risks, including the Keychain limits of
  ad-hoc signed builds until a Developer ID release.
- A history that changed on the Pond (a rollback, a missing revision, a revision that changes
  the title, urgency or origin, or a Pond older than 1.1.0 serving a corrected ask) shows a red
  Notice and stops every act but Skip, until you trust the Pond's history again (Touch ID).

### Changed
- Hook needs Pond `^1.1.0` (1.1.0 or newer, below 2.0.0) for step ids, corrections and the owner
  key. An older Pond keeps working for everything else, with a Notice that names the versions;
  This Mac mode counts as Pond 1.0.0 and has neither yet. Settings › Queue › Connection shows the
  Pond against the range ("Pond 1.1.0 ✓ (needs ^1.1.0)").
- `relay amend` and `relay_amend` now reach a review in Hook. A Pond that has corrections
  switched off still answers "The Pond doesn't take corrections yet."
- The update dialog reads the release's Pond range: it asks for a Pond update only when your
  Pond is below it, never for a minor or patch Pond release. The Pond Notices name both
  versions ("Your Pond (1.0.0) is older than this Hook needs (^1.1.0).").

### Fixed
- Notices that only report something ("This ask is no longer open.", "Settings changed, so the
  queue reloaded.", "Your Pond is up to date") now clear on their own after 8 seconds, or as soon as you open an ask.
  Notices that need you still wait for ✕ or their action.
<!-- hook:pond=^1.1.0 -->
<!-- hook:mailbox-protocol=5 -->

## [0.10.0] - 2026-10-29

### Added
- Prebuilt releases: a `v*` tag builds a universal Hook.app and publishes `Hook-<version>.zip`
  (the app plus the CLI, clients, MCP server, skill and installer) and `SHA256SUMS` on the
  GitHub release. Signed with the repository's identity when it has one, else ad-hoc;
  notarized when an Apple API key is set. `scripts/make-signing-cert.sh` makes a self-signed
  identity and prints the two secrets to store; it uploads nothing.
- `scripts/install.sh --prebuilt` installs the release download it came with.
- Settings › General › Updates shows whether Hook is a release download or a developer
  checkout, and what Check for Updates does with it.

- Session clients: `relay amend` and the MCP tool `relay_amend` correct an open ask you posted, with
  a reason. Each post keeps a per-ask edit key in a private folder; the Pond stores only its hash,
  and a key is only ever sent to the Pond it was made for. Correcting needs a Pond that supports
  it (1.1.0 or newer), and Hook's review of a corrected ask comes in the next release, so for
  now amend refuses with a clear message on every Pond.
- Pond versions follow semver, and the clients check features against npm-style ranges (`^1.1.0`)
  instead of protocol levels; an older Pond that reports only a level still works.

### Changed
- `scripts/get.sh` downloads the newest release zip with curl and checks it against
  `SHA256SUMS`, instead of cloning and compiling: no git and no Command Line Tools needed. It
  installs to `~/.local/share/hook/<version>`, links `~/.local/share/hook/current` to it and
  keeps the version before. Old versions are removed only once the new one installs; a failed
  install links `current` back to the version before.
- Check for Updates on a release download downloads the new release, refuses a zip that
  doesn't match `SHA256SUMS`, and installs it in the background. A developer checkout still
  moves to the release tag and rebuilds.
- An install from a clone moves to the release download: the `relay` and `hook` links, the MCP
  server and the skill go to `~/.local/share/hook/current`, and the clone is left in place
  with a note that it can be deleted. A developer's clone (changes, a local branch other than
  `main`, or `HOOK_DEV=1`) is left alone and builds from source as before. A build with
  `HOOK_DEV=1` is recorded in the config (`"updateMode": "developer"`), so the clone's later
  updates rebuild there too; `HOOK_DEV=0` switches it to the release download.
<!-- hook:pond=^1.0.0 -->
<!-- hook:mailbox-protocol=4 -->

## [0.9.4] - 2026-10-29

### Fixed
- Installing or updating stopped with "build.sh: no viewer resources at …/.build/out/Products/Release/…"
  on Macs whose Swift uses the newer build system, which puts resource bundles elsewhere. The
  build now takes the viewer's files from the source tree, where they are kept unchanged.

## [0.9.3] - 2026-10-29

### Added
- A one-line install: `scripts/get.sh` (piped from GitHub into `bash`, as the README shows)
  clones Hook to `~/.local/share/hook`, or updates the clone you already installed from,
  checks out the newest release and runs `scripts/install.sh`. Installer options go after
  `bash -s --`. It refuses a folder that isn't a clone of Hook or has local changes.

### Changed
- **Run Setup Again…** moved from the menu-bar menu to the About window. About Hook now opens
  Hook's own About window: the icon, version, the GitHub link, Support Hook and Run Setup
  Again…. Before setup, the menu still has **Set Up Hook…**.

### Fixed
- Deleting Hook.app and installing again shows the setup window again, filled in from the
  config you kept, so you only confirm it. Before, setup showed only for a new config.
- An update could leave the old Hook running: when it didn't quit within 5 s, the installer
  replaced the app anyway and `open` only brought the old copy forward, so `relay --version`
  said the new version while the old app ran. The installer (and so Check for Updates) now
  force-quits a copy that doesn't quit, and after starting Hook checks that no copy older
  than the install is running: it force-quits one and starts Hook again, once, then fails
  with a message. Another app called Hook is never touched.

## [0.9.2] - 2026-10-27

### Changed
- The mailbox is now called the Pond: the server you run that holds asks while you're away.
  Settings › Queue, Set Up Hook, the menu-bar menu (**Update Pond…**), the panel's notices and
  status bar, the update dialog, the `relay` CLI and MCP server messages, the skill and the docs
  all say Pond. What stays: the config keys (`source: "mailbox"`, `mailboxURL`, `tokenFile`,
  `mailboxUpdateCommand`), the `/health` `"source": "mailbox"` and `/version`
  `"service": "mailbox"` values, `install.sh --mailbox` and its `mailbox-url` / `mailbox-token`
  files, the `hook:mailbox-protocol=N` release-notes marker, and `docs/mailbox-protocol.md`
  (now titled "Pond protocol"; its `#updating-the-mailbox` link still works), so existing
  configs, servers and links keep working unchanged.

### Fixed
- A two-button notice no longer gets clipped: a Notice always takes the height of its whole
  text and buttons, also with larger text, and the list starts below it. Its text is no longer
  cut at three lines.

## [0.9.1] - 2026-10-27

### Added
- Optional steps: a step or sub-step with `optional: true` says "Optional" on its row, and you
  can tick it done without doing it. An optional question keeps its tick, so you can mark it done
  without answering (⌘T ticks it too); it isn't counted in "N questions unanswered" and never
  holds a blocking step back. Mailbox protocol level 4 adds the key; a step can't be both optional
  and blocking. An optional step makes its sub-steps optional too: ticking it finishes the whole
  step, and none of its sub-steps may be blocking.
- File links: a step or sub-step may carry `file`, and a link may carry `path` instead of `url`:
  an absolute local path (`/…` or `~/…`) to a document to read. Hook keeps them in the step and
  link model; mailbox protocol level 4 adds them with `optional`.
- File rows: a step's `file` and a link's `path` show as a row with the file's icon, name and
  folder, **Open**, and a ⋯ menu with Open With (default app first, then Other…), Reveal in
  Finder and Copy Path. A file from an ask sent on another Mac shows "On <Mac>" with Copy Path
  only; a missing one shows "File not found" once you press Open. Hook touches a file only when
  you press a button.
- A built-in document viewer: Open shows `.md` and `.markdown` rendered, and `.txt` in
  monospace, in a small window titled with the file name (⌘F find, ⌘G next, ⌘W close), with a
  stylesheet from Hook's own colours in light and dark. It renders with vendored marked 18.0.14
  and DOMPurify 3.4.16 (see THIRD_PARTY_NOTICES.md) and never goes online: page scripts are off,
  every load but the page and images from the document's folder is blocked, web links open in
  the browser, and a link to another Markdown or text file in the folder opens it in the viewer.
  Hook.app grows by about 0.5 MB.
- Settings › General › Documents › **Open documents in**: Hook's viewer (the default), the
  file's default app, or an app you choose (config.json `openDocumentsIn`).
- A step's `detail` renders inline Markdown (bold, italic, code, web links) and keeps its line
  breaks. Links other than http(s) stay plain text.
- Writers can set `optional`, `file` and a link's `path`: the instructable schema, the
  `relay post` and `relay_post` descriptions, the skill and the format docs describe them. The
  skill asks for a Markdown file instead of a whole document pasted into an ask.
- Hook checks your mailbox's protocol level (`GET /version`; a mailbox without it is level 1)
  when it connects, when you switch mailboxes and at most every 30 minutes. A mailbox older than
  Hook gets a Notice naming what won't work ("per-step answers", "blocking steps", "optional
  steps", "file links"), with Update Mailbox… and How to update; a newer one gets "Hook is older
  than your mailbox" with Check for Updates. Settings › Queue › Connection shows the mailbox's
  version and level, ✓ or "Needs an update", and Check.
- Update Mailbox…, in the menu-bar menu next to Check for Updates… and in the Notice: runs
  `mailboxUpdateCommand` (Settings › Queue › Mailbox › Update command) in a new window of your
  Resume terminal through your login shell, then reads the mailbox's version again when the
  command ends. Without a command it opens the update guide; a command that can't be run (a line
  break or a control character) gets its own Notice.
- Before Hook updates itself, it reads the release's `<!-- hook:mailbox-protocol=N -->` marker:
  when the connected mailbox is below level N, the dialog says so and offers Update Mailbox First,
  Update Hook Anyway and Cancel. When the mailbox can't be checked, the dialog says so and still
  lets you update. This Mac mode always passes.
- `relay post` and `relay_post` read the mailbox's level (cached for 5 minutes) before posting an
  instructable with `question` (level 2), `blocking` / `warning` (level 3) or `optional`, `file`
  or a link's `path` (level 4), and refuse with
  "This mailbox speaks protocol M; `<key>` needs N." when the mailbox reports a lower level
  ("Hook speaks protocol M…" in This Mac mode). A mailbox without `/version` gets the post as
  before and validates it.
- Writers can set `blocking` and `warning` on steps: the instructable schema, the `relay post`
  and `relay_post` descriptions, the skill and the format docs describe them. `warning` may span
  lines.
- This Mac mode's local API answers `GET /version` with the app's own level.

### Security
- File rows open only documents, by the exact type identifier the click reads from the file:
  Markdown, plain text, CSV, JSON, log (`public.log` and `com.apple.log`), YAML, PDF, PNG, JPEG,
  HEIC, GIF, TIFF, MP3, MPEG-4 audio (`.m4a` too, as `com.apple.m4a-audio`) and video, QuickTime,
  and the Office and iWork types below. A type that only
  conforms to text, an image or a spreadsheet is refused: RTF, SVG, `.ics`, `.vcf`, `.odp`,
  `.xlw`, `.xltx` and `.potx` among them. Apps, scripts, installers, disk images, folders,
  packages, HTML and XML, and location files (`.webloc`, `.inetloc`, `.fileloc`) show "Hook
  doesn't open this kind of file" with only Reveal in Finder and Copy Path. The rule is the same
  for Hook's viewer, the default app, a chosen app and Open With, which lists apps only for
  documents.
- Showing a file row never touches the file: no stat, attributes or icon from the path (the
  icon comes from the extension). Pressing a button checks the file first, off the main thread.
  Paths are made canonical before they show, and network paths (`/net`, `/Network`, `/home`,
  also behind `/private`, `/var/automount` or `/System/Volumes/Data`, stacked or not) and hidden roots (`/.vol`, `/.nofollow`) are
  never opened, even from an ask posted before the validator refused them, and neither is a path
  whose first folder name isn't plain ASCII. A click walks the path by descriptors: it opens `/`,
  then each folder relative to the one before without following a link (a link is read and its
  target walked, one hop at a time), and opens the file the same way. Before it touches a step, the
  kernel mount table must show no network or non-local mount there (an SMB, NFS, autofs or macFUSE
  mount stops it, even one marked local), and every folder and the file must be on a local file
  system (APFS, HFS+, FAT, exFAT, or `/dev`). A pipe or device is never opened, and a file Hook
  can't read says "File not found".
- The validator refuses a `file` or link `path` with a `.` or `..` segment, one whose first
  folder starts with `.` (such as `/.vol` or `/.nofollow`), or one under `/net`, `/Network` or
  `/home` in any case, also behind `//`, `/private`, `/var/automount`, `/private/var/automount`
  or `/System/Volumes/Data`, however those prefixes are stacked (`/private/private/net/…` too),
  and one whose first folder name isn't plain ASCII (case folding turns `/ſystem` or a Kelvin
  sign into an ASCII name on disk).
- Office files open only from an explicit list: Word, Excel and PowerPoint documents and shows
  (`.doc`, `.docx`, `.xls`, `.xlsx`, `.ppt`, `.pptx`, `.pps`, `.ppsx`) and Pages, Numbers and
  Keynote. Macro-enabled files, add-ins (`.xla`, `.xll`, `.xlam`, `.ppam`), binary workbooks
  (`.xlsb`) and templates (`.dotm`, `.xlt`, `.pot`) are refused.
- A file with any execute bit set is refused at the click, whatever its name. Terminal, iTerm2,
  Ghostty, kitty, WezTerm, Warp, Alacritty, Hyper, Tabby, Rio, Wave, Contour, cool-retro-term,
  Script Editor, Automator and Python Launcher are left out of Open With and can't be chosen under
  Open documents in, and so is any app Script Editor or Automator saved (a bundle id under
  `com.apple.ScriptEditor.id.` or `com.apple.automator.`, or an `applet`, `droplet`,
  `Application Stub` or `Automator Application Stub` executable).
- Every route opens the file the click checked, never the path again: Open, the default app, a
  chosen app, Open With and Other… take the resolved file, and the viewer renders the bytes it
  read from the descriptor the check opened, as does a link to another document in the viewer.
  The file's type comes from its canonical name.
- Opening never falls back to something the check didn't choose. When the viewer's read fails
  for any reason but the size, Hook beeps and opens nothing. Every app route names its app: the
  default app comes from the type the check read from the file, is refused when it is a terminal
  or script runner, and gets the file directly (never a bare system open). Right before anything
  opens, Hook checks the path still names the checked file (same device and inode, no symlink
  anywhere in it); a file swapped after the click is refused. See SECURITY.md for the one gap
  left: another app is handed a path.
- The viewer's images go through the same check and read as a document (local disks, no
  execute bit, the exact list), and only PNG, JPEG, GIF and HEIC load: SVG and WebP don't. An
  image's first bytes must match its type (the PNG, JPEG or GIF signature, or an HEIC `ftyp`
  box with a `heic`, `heix`, `mif1` or `msf1` brand), so WebP or another format renamed `.png`
  doesn't load.
- The viewer's images and links to other documents are checked before anything is touched: the
  decoded path may not have an empty, `.` or `..` segment, and must stay inside the document's
  folder and off the network; only then is it resolved, one step at a time, with the same rules
  as a file row.
- From a mailbox, an ask that doesn't name its host counts as from another machine: its file
  rows offer only Copy Path. In This Mac mode it counts as here.
- A link in a step's detail shows its full address as a tooltip; only http(s) links are
  clickable.

### Fixed

- The menu-bar icon no longer disappears behind the notch after an update or restart. macOS put
  an icon with no saved position at the far left of a crowded menu bar; Hook now starts it near
  the right, and a spot you ⌘-drag it to still wins.
- Opening the This Mac queue no longer reads "locked" for a lock that is only held for a moment:
  a process Hook (or anything in it) spawns shares the lock file until it starts, so the queue's
  open now tries the lock again for up to half a second before it says Hook is already running.

## [0.9.0] - 2026-10-27

### Added
- Blocking steps: a step or sub-step marked `blocking` carries a tinted warning box (its own
  `warning` text, or a default line), and the steps after it stay locked ("Finish step 2
  first") until it is done: they can't be opened, ticked or answered, and ⌘T and ⇧⌘T skip them.
- Resume Session, in a card's context menu and the ask's ⋯ menu: opens a new terminal window in
  the session's folder and runs `claude --resume` there, through your login shell. It is enabled
  only for sessions on this Mac; elsewhere it is dimmed with "Session is on <host>". Copy Resume
  Command stays, and is now also offered for closed asks.
- Settings › General › Sessions › Terminal (`terminal` in config.json): Automatic or any
  installed terminal among iTerm2, Ghostty, kitty, WezTerm, Warp and Alacritty. Automatic picks
  the first installed of Ghostty, iTerm2, WezTerm, kitty, Warp and Alacritty, else Terminal,
  and the picker names it ("Automatic (Ghostty)"). Ghostty 1.3 and later is driven by
  AppleScript, so it asks once for Automation permission; without it, Hook opens a new Ghostty
  instance instead.
- Answered rows: a sent reply folds to "You replied: … · time" with Change, which brings the
  question back with the last reply filled in; earlier replies sit under History. A sent step
  answer folds the same way ("You chose: …"), with Cancel beside Send while you change it.
  Nothing about editing is stored.
- Set Up Hook, a seven-page first-run window with progress dots and a full-width Continue:
  Welcome, where asks come from (with a connection test), connecting your agents (register the
  MCP server, install the skill, add the replies hook to `~/.claude/settings.json`, keys kept in
  order, with a `.bak` copy that never overwrites an older one, copy the CLAUDE.md section),
  notifications, the shortcut and login item, a test ask, and Done, with Support Hook. Pages
  push in, and the welcome icon bounces, unless Reduce Motion is on. install.sh writes
  `onboarding: "pending"` only into a config it creates, so existing installs never see it;
  finishing or closing the window removes the key. The menu has Run Setup Again….

### Changed
- Steps are one grouped list that opens like an accordion: the current step is open, done steps
  fold to a ✓ and their title, and upcoming ones show only their title; click one to open it.
- Step questions and reply choices are option rows, one per option with a checkmark on the
  picked one (a checkbox on each in a multi pick), instead of radio buttons and segmented
  pickers.
- The bottom bar is Skip and Done only: "Send N answers" is gone, as every question and the
  reply has its own Send (⌘S still sends every unsent answer).
- Done never sends or drops an unsent reply, pick or answer silently: the bar warns "You have
  an unsent answer" (or "unsent reply") with Send & Done (⌘↩) and Discard & Done, and Esc goes
  back to editing. Done from the queue (⌘↩ or a card's menu) on such an ask opens it with the
  warning up instead of closing it.

## [0.8.0] - 2026-10-27

Relay is now Hook.

### Changed

- The app is called Hook everywhere you see it: the app bundle (`~/Applications/Hook.app`, process `Hook`), menus, windows, Welcome, Settings, notifications, the menu-bar label and tooltips, alerts, the "Handed to Hook" link page, log prefixes, CLI and MCP messages, the schema title, the installer and the docs.
- `scripts/install.sh` quits a running Hook or Relay, installs Hook.app, and only then unregisters and removes `~/Applications/Relay.app`. An existing Relay.app counts as installed, so an update keeps a login item you turned off. `--uninstall` removes both apps. The installer checks the bundle id, so it never quits, replaces or removes another app called Hook.
- The CLI opens the app by its bundle id when it isn't running, so it finds Hook.app, or Relay.app before the installer has run, and never opens another app called Hook.
- The update check accepts a checkout whose origin is `github.com/xooxoxxo/relay` or `github.com/xooxoxxo/hook`, so the GitHub repo can be renamed without breaking updates.

### Added

- A `hook` command: the installer links `~/.local/bin/hook` to the same CLI when that path is free, and leaves someone else's `hook` alone. The CLI prints the name it was run as, so `hook --version` prints `hook 0.8.0`.

### Kept

These names stay, because installs, permissions and sessions depend on them:

- The bundle id `io.github.xooxoxxo.relay`, so settings, notification permission and the single-instance check carry over. The LaunchAgent labels stay too.
- `~/.config/relay`, `~/Library/Application Support/Relay`, `~/Library/Logs/Relay` and `~/.local/state/relay/away`, so the config, token, queue and away flag carry over.
- The `relay://` URL scheme (another app already owns `hook://`).
- The `relay` command, the MCP server `relay` and its tools `relay_post`, `relay_status` and `relay_list`, which CLAUDE.md files, skills and permission lists name, and the `RELAY_*` environment variables.
- The local API: the `/health` reply's `"app": "relay"`, the server proof and the `X-Relay-*` headers.

### Fixed

- ⌘T scrolls the current step clear of the bottom bars when they are taller than usual: when the "N questions unanswered" caption wraps onto its own line, or when the Undo bar shows. The panel now measures the bars instead of assuming their designed height.

## [0.7.1] - 2026-10-27

### Added

- The instructable format documents `question` on steps and sub-steps in the JSON Schema, the format docs, `relay post --help`, the MCP `relay_post` description and the instructables skill. Sessions now bundle related questions into one ask and act on partial answers. `verify` has its own schema definition, which never asks.
- The MCP `relay_status` description covers `answers` and `unanswered`.

## [0.7.0] - 2026-10-27

### Added

- Steps and sub-steps can ask a question: one pick from up to 6 choices, several picks, or free text. Answer each in the ask and send them with Send answers (⌘S); the ask stays open. While answers are unsent, ⌘↩ becomes Send & Done.
- An answered step shows "You chose …" or "You answered …". An edited answer shows "Not sent" until you send it. A caption counts the questions still unanswered, and Done stays available.
- A closed ask shows its answers read-only until you reopen it.
- `relay wait` wakes on answers. It then waits until 10 seconds pass without a new one, so a burst of answers wakes a session once. It prints one line per answer, then "answered X of Y; open: …".
- `relay status`, `relay replies`, the prompt hook and the MCP server's `relay_status` (`answers`, `unanswered`) report answers.
- The mailbox protocol adds `POST /asks/{id}/answers` and the `answer` event.

### Changed

- Queue cards count answered questions in "N of M" once the ask's detail is loaded.

## [0.6.6] - 2026-10-26

### Changed

- Clicking the menu-bar icon hides the panel whenever it is on screen, focused or not. The keyboard shortcut still brings a visible but unfocused panel to the front.

## [0.6.5] - 2026-10-26

### Added

- Update from the menu: Relay checks GitHub for a newer release once a day (or on Check for Updates…), and "Update Relay to X.Y.Z…" rebuilds it from your checkout and restarts it. A checkout with local changes is left alone, with the reason shown. The log is in ~/Library/Logs/Relay/update.log.

## [0.6.4] - 2026-10-26

### Changed

- The menu-bar icon shows a dot only for new asks that arrived while the panel was closed; opening the panel clears it. The count badge and its setting are gone.

### Fixed

- The "session closed this ask" notice goes away when you leave that ask, instead of staying on the queue.

## [0.6.3] - 2026-10-20

### Changed

- New asks play a sound by default (Settings › Notifications › Play a sound).

### Fixed

- Settings: each help "?" sits right after its label instead of in a column at the far edge.

## [0.6.2] - 2026-10-20

### Fixed

- The queue scrolls more smoothly and Relay uses less memory and CPU: a check that finds nothing new no longer redraws the panel, and moving through the list redraws only the cards that changed.

## [0.6.1] - 2026-10-20

### Changed

- The queue shows one card per ask again, as in 0.5: the project badge, project and age on top, a bold title over up to two lines, and a short line such as "Choose 1 of 3" or "2 of 7". Grouping, the filter, keys and sub-steps stay as in 0.6.0.

### Fixed

- Relay no longer crashes a few seconds after launch when the queue is short and an ask was closed in the last 24 hours.
- Opening Relay while it is quitting, or opening two copies at once, no longer leaves no Relay running.
- Relay quits when stopped with `kill` or `launchctl` (as an update does) while a Done or Skip is held, instead of hanging.

## [0.6.0] - 2026-10-20

### Added

- Steps can have indented, tickable sub-steps (`substeps`).
- Group the queue by project or by urgency, and filter it to one project (⌃⌘G, ⌃⌘P, ⌃⌘A). Both are remembered on this Mac, and a filtered-out "now" ask still notifies and slides in.
- After Done or Skip, the panel opens the next ask; Settings › Panel › After Done or Skip (config `afterClose`) can go back to the queue instead.
- A Panel tab in Settings: edge, display, Re-dock Now, slide-in and After Done or Skip.
- Keys for ticking (⌘T, ⇧⌘T), the previous and next ask (⌘↑, ⌘↓), copying the current code (⇧⌘C), opening its link (⇧⌘O), copying an ask's link (⇧⌘L), the reply field (⌘L), choices (1–6) and docking (⌃⌘←, ⌃⌘→).
- The menu-bar menu has Show/Hide Relay with the shortcut, the queue status, a Panel submenu with the displays, and About Relay. The icon's tooltip always says what is waiting.
- Opening a second copy of Relay brings the running one forward (`relay://show`).

### Changed

- A new native look for the panel, Settings and Welcome: stock controls, more space, and a panel with square corners flush with the screen edge.
- "Closed today" is now "Recently closed": the last 24 hours, following the project filter.
- Ticks are kept per step and checked against the step's text, so an edited or re-posted ask never shows a tick on the wrong step. Existing ticks carry over.
- Mailbox settings are saved with Connect, which checks the connection once; Revert drops the edits.
- Welcome has two pages: where asks come from, then the shortcut, notifications, Claude Code and login.
- Relay asks for notification permission before its first notification instead of at launch, and removes a notification once its ask closes.
- A link or notification for an ask that is no longer open shows the list with a note instead of doing nothing.

### Fixed

- Editing unrelated settings no longer re-docks the panel; the shortcut or icon re-docks a panel that is out of place instead of hiding it.
- Changing the mailbox check interval no longer reloads the queue.
- Config edits are still picked up after the config folder was replaced.
- Error messages in the panel and Settings show as one line, with hidden characters revealed.

## [0.5.1] - 2026-10-16

### Fixed

- Away mode counts a Screen Sharing session as away: Touch ID can't be reached
  from a remote screen, and remote input used to look like you were at the Mac.

## [0.5.0] - 2026-10-16

### Added

- Away mode: Relay marks you away when the screen locks, the displays sleep, you
  switch users or the Mac sits idle (Automatic, 5 to 60 minutes), or when you set
  it by hand. While away, the panel doesn't slide in and no notifications show;
  on return, one notification says how many asks arrived. The status menu shows
  the state and has a Presence submenu, the icon fades, and
  `$HOME/.local/state/relay/away` exists so other tools can tell.
  New config keys `presence` and `awayAfterMinutes`.
- Docking: drag the panel to the left or right edge of any display; it stays pinned there
  through display changes, sleep and wake.

## [0.4.0] - 2026-10-16

### Added

- A step `detail` field (at most 1500 characters, line breaks allowed) for longer
  instructions, shown as wrapped text under the step's action.
- Code blocks with `lang` `text`, or no `lang`, wrap long lines; other languages keep
  their lines and scroll sideways. Copy still copies the exact text.

## [0.3.1] - 2026-10-15

### Changed

- The page an Open in Relay link opens is redesigned and closes its own tab where
  the browser allows it.

## [0.3.0] - 2026-10-15

### Added

- Undo: after Done or Skip, a 10-second Undo bar (or ⌘Z) brings the ask back before
  the answer is sent.
- A "Closed today" group in the sidebar, with Reopen.
- The Claude Code session id is recorded with each ask (`CLAUDE_CODE_SESSION_ID`,
  falling back to `CLAUDE_SESSION_ID`), and the project folder from
  `CLAUDE_PROJECT_DIR`.
- A From row in the ask view (folder · Mac · short session id) with a copyable
  command that resumes the session in Claude Code.
- The mailbox `POST /asks/{id}/reopen` route and the `reopened` owner event, shown by
  `relay status`, `relay replies`, `relay wait` and `relay_status`.

## [0.2.0] - 2026-10-15

First public release.

### Added

- Two queue modes: "This Mac only", where Relay keeps the queue itself and nothing
  leaves the Mac, and Mailbox, where Relay polls a mailbox service you run.
- The menu-bar app: a sidebar for open asks with Copy buttons, tickable steps, and
  Done, Skip and Reply; a red badge with the open count; a global shortcut; and
  Settings with General, Queue, Notifications and Connect tabs.
- Notifications by urgency, with an optional sound and a slide-in sidebar for "now"
  asks.
- The `relay` CLI: `post`, `status`, `list`, `done`, `skip`, `replies` and `wait`.
- An optional Claude Code hook that shows new owner answers in the next prompt.
- The MCP server (`relay_post`, `relay_status`, `relay_list`) and the
  `instructables` skill for Claude Code.
- An installer that builds the app, links the CLI and skill, registers the MCP
  server, and updates or uninstalls in place.
- Security hardening: a loopback-only API with a 256-bit token, refusal of browser
  requests, a server proof before any client sends the token, private file
  permissions, and secret-like strings rejected in asks.
