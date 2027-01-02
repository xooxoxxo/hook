# Using Hook

Hook lives in the menu bar. Its panel docks to the edge of a display and shows your asks.

## First run

A new install opens **Set Up Hook**, seven short pages:

1. Welcome.
2. Where asks come from: This Mac or a Pond. Hook tests the Pond when you press Continue.
3. Your agents. **Set Up All** gives each coding agent on this Mac Hook's MCP server, the instructables skill and Hook's instructions. Agents that support it also get the replies hook. For Claude Code that is the Hook plugin and `~/.claude/rules/hook.md`, so you paste nothing into CLAUDE.md. A file you edited stays as it is. To do this later, use Settings › Agents or `relay integrations sync` ([Agents](agents.md)).
4. Notifications.
5. The shortcut and Start at login.
6. A test ask.
7. Done.

Close the window to skip the rest; it is all in Settings. Once a source is set, setup doesn't return by itself. To run it again, choose **About Hook** › **Run Setup Again…** in the menu. Updates never show setup. Installing Hook.app again after you deleted it does, filled in from your config.

## Menu bar

- Click the hook icon, or press ⌃⌥⌘R anywhere, to show the panel. The same click or key focuses an open panel, and hides a focused one. Change or turn off the shortcut in Settings › General.
- A fish shows on the hook while an ask that arrived with the panel hidden is still unseen.
- A small ring shows in the hook's place while Hook or your Pond updates. See [Update Hook](#update-hook).
- Hover the icon to see how many asks wait, how many are "now", and the shortcut.
- Right-click the icon for the menu. It has Show or Hide Hook, the queue status, your presence, Refresh and Panel (dock left or right, pick a display, Re-dock Now). Then come Settings…, About Hook, Check for Updates…, Update Pond… (on a Pond) and Quit Hook.
- Hook asks for notification permission before its first notification, or when you allow it in setup or Settings.

## The panel

Drag the panel by its top bar to the left or right edge of any display, where it snaps flush and full height. ⌃⌘← and ⌃⌘→ do the same on the current display, and a double-click on the top bar puts it back. After a display change, sleep or wake, the panel returns. If its display is gone, the panel uses the same edge of the main display until the display returns.

A "now" ask slides the hidden panel in on that ask, without taking focus from your app. Click ✕ to slide it out. This doesn't happen while you're away.

## The queue

- Each ask is a **card**: the project's badge and name, the urgency (Now or Today), the age ("3h") and the title. It also says what the ask wants ("Choose 1 of 3", "Reply"). Once you tick something, it shows your progress ("2 of 7").
- **Group by** Project (the default) or Urgency, from the filter button in the header. By project, each project is a section with its open count, and projects with a "now" ask come first.
- **Filter** to one project from the same button or a card's context menu (Show Only …). The project shows under the header with a ✕, plus "2 more in other projects" when others wait. This Mac remembers the grouping and filter.
- **Recently closed** lists asks closed in the last 24 hours, each with **Reopen**. It follows the filter.
- **Finished projects**, at the end, lists the projects where nothing waits any more. See [Finished projects](#finished-projects).
- The count of waiting asks is in the menu-bar tooltip, and VoiceOver reads it with the **Queue** header.
- **The status bar** at the bottom starts with the profile: **This Mac**, or your Pond named by its `context` ("Personal"). Click it to switch queues, or for **Queue Settings…** and **Set Up a Pond…**. The Pond is listed once its URL and token file are saved. Switching saves `source` to the config, so it is off while `config.json` can't be saved.
- Next to the profile is one word for the connection. **Pond** in green means all is fine; on This Mac, no word means the same. Otherwise it names the state in its colour: **Offline**, **Not ready**, **Connecting…**, **Updating…** or a config problem. Click it for details.

## Projects

In the queue, each project has a sign with its name. Click its **⋯** to change the project. On the project's own page, which a click on the sign opens, the same buttons are under the title.

- **Rename…** changes the name everywhere. Type the new name and press Return. Agents can still post to the old one. If another project has the name already, Hook offers to merge the two.
- **Merge With…** brings two projects together. Pick the other one, then choose which name to keep. Their asks and buckets join. If the bucket is then too full, new fish go to the keep net.
- **Undo Merge** takes them apart again, at any time. Each ask goes back to the project it was posted to, but an ask you moved stays where you put it.
- **Move to…** puts one open ask into another project. Right-click the ask in the queue. **Undo** shows for 10 seconds, and a small tag says where the ask came from until you restart Hook. The session that posted it can see the move. It doesn't count as an answer.
- **Settings › Projects** lists every project with its key, its open asks and its other names, and has the same actions. **Look alike** shows names that could be one project: choose **Merge…** or **Not the Same**. Hook never merges them by itself. Only names that differ in capitals, spaces, dashes or `_` are one project from the start.

These actions need Hook 0.23.0, a Pond 1.19.0 or newer, a connection to it and this Mac's [owner key](#the-owner-key). Without one of them, they are dimmed and say why. This Mac's own queue has no such actions.

Update Hook on every Mac before you merge. A Mac with Hook 0.21.1 or older puts new fish into the project you kept, and an undo doesn't move them back.

## Finished projects

When a project's last ask is closed, the project moves to **Finished projects** at the end of the queue. Click that sign to open the list. It shows the five projects that finished last. **Show all** opens [the trophy room](#the-trophy-room), where all of them hang; in the [plain look](#the-plain-look) it adds the rest to the list. Hook remembers whether you left the list open. A new ask moves the project back to its usual place.

Click a project to open its page:

- **At the top** are the asks that wait. If there are none, it says **Nothing waiting in Harbour**, and when the last ask was done.
- **The bucket** shows how many fish the project landed and how full it is.
- **The log** lists what you did and skipped, newest first. **Done** and **Skipped** show only one of the two. A done ask shows its fish and where the fish is now: in the bucket, in the keep net or delivered. A skipped ask shows only a shadow. Click an ask to read it again, or use its **⋯** menu to reopen it or copy its link.

A project with open asks has the same page: click its sign. **Open Project**, in the menu of the filter button, lists all of them, the finished ones below a line.

The log goes back three months, and further if a fish in the bucket is older. **Show asks older than 3 months** loads more. On This Mac, closed asks stay only as long as Settings › Queue › **Keep closed asks for** says.

If Hook can't reach your Pond, the page still shows the fish, and **Try Again** loads the rest.

Hook 0.23.0 and older have no Finished projects. There, a project leaves the queue with its last ask.

## The trophy room

Every project you ever finished hangs in the trophy room: its fish on a wooden board, over a plate with its name. Click **Show all** under Finished projects, or choose **Trophy room** in the menu below the scene.

The room is inside the fishing house, with a window on the lake. Your last three finished projects hang on the wall beside the old man, and all of them hang below the scene. If you come from the house, he walks to the door first, which takes about five seconds. You don't have to wait for him: the boards below are there at once. It is dry inside, so he takes off his raincoat or jacket.

- **The plate** says what the project landed, such as "41 landed · 96 XP". Without any fish, it says when the project was finished.
- **The board** is pine at first, oak from 10 landed fish and walnut with brass corners from 25.
- **Click a trophy** to open the project's page. **Trophies**, at the top left, goes back to the same spot on the wall.
- **When a new ask comes in**, the fish leaves its board and the plate says how many asks wait. It hangs again when the last one is closed.
- **From ten projects on**, choose the order at the top: **Newest**, **Most landed** or **A to Z**.

Esc or ⌘[ leaves the room. An ask that was open stays open under it, with what you typed.

The plain look has no trophy room, and neither have Hook 0.23.0 and older.

## Work through an ask

- **Steps** are one list. Tick each step as you go. The current step is open, done steps fold to a ✓, and later steps show only their title. Click any step to open it. **Sub-steps** ("2a", "2b") have their own ticks; ticking the parent ticks them all.
- **Blocking steps** have a tinted warning box. Later steps stay locked ("Finish step 2 first") until it is done.
- **Optional steps** say **Optional**. You can tick one without doing it. A ticked optional question counts as done without an answer, and the unanswered count leaves it out.
- **Required steps** have a mark on the step number and a tinted row. An ask can also require your reply or a message. **Done** stays off until every marked item is finished, and each mark clears as you finish it. **Skip** always works. Telegram shows no Done button until then either. Required steps need a Pond 1.3.0 or newer, not This Mac.
- Step text can use **bold**, *italic*, `code` and web links, and keeps its line breaks.
- **Copy** copies exactly the code shown, with no newline at the end, so a paste never runs by itself.
- **The ⋯ menu** of an open step has **Mark as Done**, **Copy Command**, **Copy Step as Text** and **Report a Problem…**. It shows only what fits the step. A right-click on the open step opens the same menu.
- **From** shows the folder, Mac and short session id of the asking session, with a command that resumes it in Claude Code.
- Drafts, ticks and scroll position survive going back, switching asks and hiding the panel. Ticks also survive a relaunch.

## Open files from an ask

A step, or a link under **Links**, can point to a document on your Mac. Its row shows the file's icon, name and folder, an **Open** button and a ⋯ menu with **Open With**, **Reveal in Finder** and **Copy Path**. Open With lists the apps for that kind of file, default first, and **Other…**. It never lists a terminal, Script Editor, Automator, Python Launcher, or an app saved from Script Editor or Automator.

**Open** shows Markdown (`.md`, `.markdown`) rendered, and `.txt` as plain text, in Hook's own viewer. The viewer window has ⌘F to find, ⌘G for the next match and ⌘W to close. The text fills the window and reflows as you resize it; tables wrap between words and scroll sideways only when they can't fit. It never goes online: scripts don't run, web links open in your browser, and pictures load only from the document's folder and the folders in it. Click a picture to open it in its default app. Other files open in their default app, or in the app set in Settings › Documents › **Open documents in**.

Links from Obsidian notes work too. `![[picture.png]]` shows the picture, and `![[picture.png|300]]` sets its width. `[[Note]]` opens `Note.md` when it lies in the document's folder. If a picture isn't there, the window says **Picture not found**. Hook 0.23.0 and older show these links as plain text.

While a viewer window or Settings is open, Hook shows a Dock icon, so ⌘-Tab and ⌘-` bring the window back after you switch away. The menu-bar menu also lists each open document under **Show Hook**. The Dock icon goes away once the last of those windows closes and you switch to another app.

Settings › Documents › **Viewer** sets the viewer's look: a theme (System follows light and dark; Paper, Sepia and Night keep their colours), your own colour for the background, text, headings, links and code background, and the reading width (Full fills the window; Wide and Narrow centre a shorter line). The sample below the rows shows the result, and open viewer windows change at once. **Reset to Theme** drops your colours.

Hook judges a file by its type, and opens only these:

- Text: Markdown, plain text (`.txt`), CSV, JSON, logs (`.log`) and YAML.
- PDF and images: PDF, PNG, JPEG, HEIC, GIF and TIFF.
- Audio and video: MP3, M4A, MP4 and QuickTime movies.
- Office: Word, Excel and PowerPoint documents and shows (`.doc`, `.docx`, `.xls`, `.xlsx`, `.ppt`, `.pptx`, `.pps`, `.ppsx`).
- Pages, Numbers and Keynote.

Some rows offer less:

- Any other file says **Hook doesn't open this kind of file** and offers only Reveal in Finder and Copy Path. That covers apps, scripts, installers, folders, web pages, SVG, RTF, calendar and contact files, templates and executable files.
- A file from another Mac says **On <Mac>** and offers only Copy Path. So does a Pond ask that doesn't name its machine (**From another machine**).
- Hook never opens network paths (`/net`, `/Network`, `/home` in any spelling, or any SMB, NFS, WebDAV or FUSE volume). The same goes for hidden roots such as `/.vol`, and paths whose first folder name isn't plain ASCII.

Hook touches the file only when you press a button, and says **File not found** if it is missing or unreadable. It opens the file it checked, in an app chosen for that type. If the file is replaced after the check, or a folder on its path is a link, Hook beeps and opens nothing.

## Answer an ask

- **Send, Done or Skip.** The main button at the bottom reads **Send** while the ask holds something you haven't sent: step answers, a reply, or a message to the session. One press sends them in that order and keeps the ask open. Send never closes an ask. Once nothing is left to send, the button reads **Done**, and Done closes the ask. Done stays off until the required items are finished, and while the bar says **Waiting for next steps…**. **Skip** closes it unfinished. Skip and the main button are off while a send is out. A card's context menu names Send or Done, whichever ⌘↩ would do.
- **For example,** step 1 asks for a region and step 2, a required step, asks you to run a command. The ask also wants a reply. Pick **Staging**, type "Go ahead" as your reply, type "I'll check the logs" in Messages and press **Send**. The session gets Staging as the answer to step 1, then your reply to the ask, then your note as a message. Step 2 opens, and **Done** stays off until you tick it. Then press **Done** to close the ask.
- **What finishes a step.** A question step is done once its answer is sent. A marked answer ticks it on this Mac only: **Done** and the shared progress wait for the sent answer. A command or settings step that asks for its output is done once you send that output. Any other step needs a tick once you've done it: **Copy** only copies.
- **If a send fails,** the reason shows and the button still reads **Send**. What went through stays sent. Press **Send** again for the rest.
- **A double click** on Send doesn't press Done as well: a Done right after a Send is ignored. Press Done again.
- **A reply** is text or one of the offered choices, with its own **Send**.
- **Change a reply.** A sent reply folds to **You replied: … · time** with **Change**. Change brings your last reply back to edit. Sending again posts a new reply, and the agent may already have acted on the first. Earlier replies are under **History**.
- **Answer questions.** A step can ask you to pick one or more options, or type an answer. The bar counts unanswered questions.
- **Mark now, send later.** Press **Mark** and the step gets its tick, folds, and the next step opens. The session hears nothing yet. A small letter on the folded step shows that its answer still waits. The main button counts what waits, such as **Send 2**, and one press sends it all. ⌘S sends the step answers only. The ask's card in the queue shows the letter too.
- **Send one answer at once.** Hold ⌥ and **Mark** becomes **Send now**. It sends this answer only; the others keep waiting. In a text field, hold ⌥ a little longer or point at the button, because ⌥ also types special characters. A right-click on **Mark** offers **Send now** too.
- **When there is no Mark.** The button says **Send** when the answer can't wait: it is the last thing left in the ask, the session sends more steps after it, or later steps stay locked until it is done. **Send** also takes the answers you marked, and says how many.
- **Take a mark back.** Click the step's tick, or open the step and press **Change**. Nothing was sent, so nothing is recorded. A correction that changes the step takes the mark away too, and so does an answer to that step from Telegram or another device.
- **Marked answers survive a restart** of Hook; text you only typed doesn't. **Skip** closes the ask without sending them, and the Undo bar says how many. **Undo** or **Reopen** brings them back. If the session closes the ask first, the step says that the answer was not sent, and you can still read it there. [Privacy](privacy.md#marked-answers) says where they are kept.
- **Hook 0.22.0 and older have no Mark.** There, every answer goes out with **Send**, and a step that waits says "Not sent".
- **Change an answer.** A sent answer folds to **You chose: …** (or **You answered: …**) with its time and **Change**. You can change answers until the ask closes. After that they are read-only until you **Reopen** the ask.
- **A choice with a field.** With a Pond 1.4.0 or newer, a choice can have its own field ("What should change?"). Picking the choice opens the field. Send delivers the choice and your words together, up to 8,000 characters with a Pond 1.15.0 or newer (1,000 before). A free-text answer takes as many.
- **After Done or Skip**, the panel opens the next ask, or the queue if Settings › Panel says so. An Undo bar shows for 10 seconds. Hook sends the Done or Skip only after that. Send stays on the ask and has no Undo.
- **Resume Session**, in a card's context menu or an ask's ⋯ menu, opens a terminal in the session's folder and runs `claude --resume` for that session. It works only for sessions on this Mac; for another Mac, the item is dimmed and names it. If the terminal doesn't open, Hook copies the command and says why. Pick the terminal in Settings › General. Automatic uses the first installed of Ghostty, iTerm2, WezTerm, kitty, Warp and Alacritty, else Terminal.

## Talking to the session

On a Pond, you can send the session that posted an ask a note without opening its terminal. This doesn't work on This Mac.

- **Report a Problem.** Open the ⋯ menu of an open step with code or a tick, and choose **Report a Problem…**. The step's context menu and the card's context menu have it too. In Hook 0.22.0 and older, **Report** is at the step's bottom right. Type what went wrong under **Problem with step 2**, or paste the error. ⌘↩ sends and never presses Done.
- **What the session gets.** The report arrives as a quoted note about that step, never as an instruction. The step shows a filled report icon until the session corrects it. Closed asks don't offer reports.
- **A report needs the owner key.** Without this Mac's [owner key](#the-owner-key), Send opens the key setup and holds the note. The field says **Sends once the owner key is approved.** If the ask closes first, the note is dropped.
- **Messages.** With a Pond 1.2.0 or newer, an open ask has a **Messages** section after the replies. A message is a side note, like typing in the session's chat. It doesn't answer, close or change the ask, and you can't edit it once sent. The field's own ⌘↩ sends it, and so does the bar's **Send**. On an ask that wants a reply, the field is behind **Message the session**. **Message Session…** in a card's context menu opens the field. Only the session that posted the ask sees its messages.
- **Length.** With a Pond 1.4.0 or newer, a message or report takes up to 8,000 characters, and a report keeps its line breaks. An older Pond takes 1,000 characters for a message and 300 for a one-line report. A counter ("7 412 / 8 000") shows past 80 % of the limit. Hook never cuts text silently: a longer paste says **Trim 1 204 characters to send.** and Send stays off.
- The Pond refuses a report or message that looks like a secret. Neither goes into Hook's activity log.

## Crash reports

After Hook quits unexpectedly, the next launch shows a bar: **Hook quit unexpectedly** ("report ready, nothing sent"). If notifications are allowed, one notification points to it.

- **Not Now** drops the report, and Hook won't ask about that crash again.
- **Review…** opens **Send a Crash Report** in its own window, like Settings. It shows when Hook quit, **Send to** (GitHub, or My Pond once the owner key is set up) and **What's sent**, with redacted values tinted. You can copy that text, or show the macOS crash file in Finder (Hook never sends it). Cancel, or closing the window, keeps the bar.
- **GitHub** opens a prefilled issue in your browser for you to submit. For a known crash, it opens that issue and puts a comment on the clipboard. If a newer release fixed it, the window says "Fixed in 0.x. Update Hook." instead.
- **Send to Pond** files it on your Pond as a Hook bug, without a Telegram message. A Notice says "Sent to your Pond." or how often that crash was reported.

Settings › Privacy sets whether Hook asks each time, sends to your Pond automatically, or does nothing. [Privacy](privacy.md) lists what each report holds and sends.

## Corrected asks

A session can correct an open ask, such as a wrong port or a missing step, instead of posting a new one. This needs a Pond 1.1.0 or newer, not This Mac. Each correction is a new version. Every version is hashed and names the hash before it, and Hook remembers every hash it has seen on this Mac. So Hook checks the whole history before it shows anything.

- **The ask locks.** Until you review a correction, a bar replaces Done: **Corrected after you saw it** (or **Corrected before this Mac showed it**). Copy, links, files, answers, ticks and Done are off; **Skip always works.** The card says **Corrected**, and Telegram shows only "Corrected: review in Hook".
- **Review the changes.** **Show Changes** opens a diff from the version you last accepted on this Mac to the newest. If this Mac never showed the ask, you see all of it. **The session says:** lists the session's reasons. Changed, new and moved steps are marked, and unchanged ones are dimmed.
- **Look closer.** Hook flags lines worth a second look: a new host, `sudo`, `rm -rf`, a download piped into a shell, or decoded hidden content. It also flags `eval` and other generated code, characters that aren't plain ASCII, and paths outside the session's folder. These checks are incomplete. No flag never means safe.
- **Use Version N** accepts the version you reviewed. If it changes a command, link or file, Hook asks for Touch ID or your password. If a newer correction arrives during the review, **Show Version 4** brings it in, and the older version can't be accepted any more.
- **After you accept**, ticks and answers stay with their steps by step id, so a moved step keeps its tick. A changed step shows **Changed** and a new one **New**, both unticked.

**When the history changes.** Sometimes the Pond serves a history that doesn't match what this Mac saw: a version is missing, changed or older. A Pond older than 1.1.0 serving a corrected ask counts too. The ask then shows a red bar, **This ask's history changed on the Pond**, and only Skip works. This happens after a Pond restore, or when someone swapped the history. Skip the ask. Only after a restore you made, press **Trust the Pond's History Again…** (Touch ID).

**Review records.** Your accepted versions and the seen hashes live in `reviews.json` in Hook's Application Support folder. A Keychain key ("Hook review seal") seals the file. If macOS asks for your password so Hook can read it, choose Allow. If the Keychain refuses, or `reviews.json` is gone but the key isn't, corrected asks stay locked and a Notice says so. Its **Try Again** asks macOS for the key again. Its **Start Over…** (a confirmation, then Touch ID) makes a new key: every corrected ask needs a new review, and you set up the owner key again. See [SECURITY.md](../SECURITY.md#keychain-items).

## The owner key

The owner key lets the Pond tell your answers apart from a session's. Accepting a correction needs it. Once it is set up, Done, Skip, replies, answers and Reopen send it too. Each Mac makes its own key and keeps it in your Keychain ("Hook owner key"). The Pond stores only its hash, after you approve the Mac on Telegram. The key needs a Pond 1.1.0 or newer at an `https` URL.

1. Open Settings › Queue › **Owner Key** and press **Set Up This Mac…**.
2. Hook shows a six-digit code, and the Pond sends a request to your Telegram.
3. Check that the Hook message in Telegram shows the same code, then tap **Approve**. If the code differs, or you didn't start this, tap **Refuse**: someone is trying to act as you. The request expires after 10 minutes.
4. The row says **Approved**.

**Devices.** **Devices…** lists every device that can act as you: its name, when it was set up and when it was last used. This Mac is marked. Select one and press **Revoke…** to remove a device you no longer use. If this Mac has no working key, Telegram asks you to confirm the revoke: check that it shows the code Hook shows, then tap **Revoke**. If setup stops because the Pond has no free slot, **Choose a Device to Revoke…** opens the same list; after the revoke, set up this Mac again. With a Pond older than the one that lists `ownerRevokeRequest` and `ownerKeyDates`, the list shows names only, and only a Mac with a working key can revoke.

The key goes only over https, or plain http to this Mac itself, and only to the scheme it was set up on. Switching the Pond URL to http stops it. If the Pond stops accepting the key (revoked, or the Pond was reset), a Notice says so and the row offers **Set Up Again…**.

**Require the owner key.** With two Macs approved, this one among them, **Require Owner Key…** makes the Pond refuse owner acts without a key. Then sessions and scripts can't answer, press Done or reopen as you. Turning it off waits for your tap on Telegram.

## The lake and the fish

An old man fishes from a pier at the top of the queue, by day and by night. He is part of a small game around your asks. No ask depends on it.

- **Every ask gives a fish.** The more there is to do, the bigger the fish: small, medium, large or trophy. A quick chore, with at most five steps and nothing to answer, always gives a small fish, worth 1 coin. The queue names the fish and what it sells for, such as "Medium perch · sells for 8 coins".
- **Done lands it** in the project's bucket. **Skip** lets it go, and an ask that the session closes gives no fish.
- **The market** buys your fish. Open the menu below the scene and choose **Market**. Choose a fish, then how many with − and +, or **All**. **Deliver** sells them and shows the coins you get. You can undo a sale for 8 seconds. The **Gear** tab sells bigger buckets. When a bucket is full, new fish go to the keep net and sell for half, but at least 1 coin.
- **Heaters** are in the Gear tab too, under the buckets. They are only for looks. The Ember Bowl, a small fire, is always yours. You can undo a purchase for 8 seconds too.

To have less of it:

| To | Do this |
|---|---|
| Fold the scene away | Press ⌃⌘S, or the arrow button below the scene. The same brings it back |
| Keep the scene still | Turn off Settings › Panel › **Tiny Animations**. Reduce Motion in System Settings does it too |
| Show a catch without animation | Settings › Panel › **Catches and rewards** › **Show without animation** |
| Hide fish, prices and catches | Settings › Panel › **Catches and rewards** › **Hide** |
| Have none of it, not even the wood | Settings › Panel › **Look** › **Plain**. See [The plain look](#the-plain-look) |

Hidden fish are still caught and kept, so nothing is missing if you show them again.

The weather over the lake is off until you turn it on in Settings › Panel › **Weather**. [Privacy](privacy.md#weather) says what it sends. The old man dresses for it: a raincoat in rain, and a jacket, a scarf and gloves in snow or in dry weather at 5 °C or less.

The weather also decides when the heater in use stands on the pier:

| Weather | Ember Bowl | One you bought |
|---|---|---|
| **Off** | Never | Always |
| **Random** | In snow | In snow, and the day you buy it |
| **Real** | In snow, and at 5 °C or less | The same, and the day you buy it |

Hook 0.23.0 and older show an older scene, without his clothes for the weather and without heaters.

## The plain look

Settings › Panel › **Look** › **Plain** makes Hook a normal Mac panel, without the lake, the wood, the fish and the coins. **Fishing village** brings them back. The panel changes at once. An open ask stays open and keeps what you typed.

Some things are in another place:

| To | In the plain look |
|---|---|
| Go back from an ask | Click the arrow at the top left, or press Esc or ⌘[ |
| Look at one project | Click its name. You see what waits, then what you did and skipped. ✕ beside the name, Esc or ⌘[ goes back to the queue |
| Fold a project | Click the arrow beside its name |
| Rename or merge a project | Right-click its name and choose **Rename…** or **Merge With…** |
| Move an ask | Right-click it and choose the project under **Move to** |

**Done** moves on at once, without a catch. Hook still counts your fish, so they are there when you go back to the village. The market and the trophy room are closed until then.

Settings hides Tiny Animations, Catches and rewards, and Weather while Plain is on, and keeps what you chose. Hook gets no weather in this look, so it sends no place either.

Hook 0.23.0 and older have no plain look.

## Keys

| Where | Key | Action |
|---|---|---|
| Anywhere | ⌃⌥⌘R | Show, focus or hide the panel |
| Panel | Esc | Close a popover, stop editing, go back to the list, then hide |
| Panel | ⌘W | Hide Hook |
| Panel | ⌘R | Refresh |
| Panel | ⌘, | Settings |
| Panel | ⌘Z | Undo the latest Done or Skip (in a text field: undo typing) |
| Panel | ⌃⌘← / ⌃⌘→ | Dock on the left / right edge |
| Panel | ⌃⌘G | Switch grouping |
| Panel | ⌃⌘A | Show all projects |
| Panel | ⌃⌘S | Fold or show the [scene](#the-lake-and-the-fish). Nothing in the [plain look](#the-plain-look) |
| List | ↑ ↓ | Move the selection |
| List | Return | Open the selected ask |
| List | ⌘↩ / ⌘⌫ | Send or Done / Skip the selected ask; Send opens it and sends only its changes |
| List | ⇧⌘R | Reopen the selected closed ask |
| List, ask | ⇧⌘L | Copy the link to the ask |
| List, ask | ⌃⌘P | Show only this ask's project |
| Ask | Esc, ⌘[ | Back to the list |
| Ask | ⌘↑ / ⌘↓ | Previous / next ask |
| Ask | ⌘↩ | The main button: Send or Done |
| Ask | ⌘S | Send the step answers |
| Ask | Return / ⌥Return | Mark or Send the picked answer / send it now |
| Ask | ⌘⌫ | Skip (off while a send is out) |
| Ask | ⌘T / ⇧⌘T | Tick the current step or sub-step, or mark its answer / take the last tick or mark back |
| Ask | ⇧⌘C / ⇧⌘O | Copy the current step's code / open its link |
| Ask | ⌘L | Focus the reply field (Change on a sent reply); on an ask without a reply prompt, the Messages field |
| Ask | 1–6 | Pick a choice |
| Reply field | Return / ⌥Return | Send / new line |
| Answer field of a step | Return / ⌥Return | Mark or Send / new line |
| Report field | ⌘↩ / Return / Esc | Send / new line / cancel |
| Messages field | ⌘↩ / Return | Send / new line |
| Settings | ⌘1 … ⌘8 | General, Panel, Queue, Projects, Notifications, Agents, Documents, Privacy. Hook 0.22.0 and older have no Projects: ⌘1 … ⌘7 |

## Away mode

Hook marks you away when the screen locks, the displays sleep, you switch users or you connect over Screen Sharing. It also does after you leave the Mac idle for the time in Settings › General (10 minutes by default). You can pick Home or Away yourself from Presence in the menu.

While you're away, "now" asks don't slide the panel in and no notifications show. Your Pond still forwards asks wherever it sends them. The icon fades, the status bar's word starts with "Away", and the menu shows why and since when. When you're back, one notification counts the asks that arrived, for the urgencies on in Notifications. Click it to open the first of them.

Hook also keeps a [flag file](configuration.md#the-away-flag) for other tools.

## Update Hook

Hook checks GitHub for a release a minute after launch, then once a day. **Check for Updates…** in the menu checks now. When a release is out, choose "Update Hook to X.Y.Z…" at the top of the menu. Hook installs it, updates your agents' setup and restarts ([Update](install.md#update)).

Meanwhile a small ring stands in the hook's place in the menu bar and fills with the download. A dot in the ring means that an ask came in. The first line of the right-click menu says what is going on, such as "Downloading Hook 0.24.1 · 42%", and so does Settings › General › **Updates**. Hook 0.23.0 and older show words in the menu bar instead.

## Settings

Settings writes the [config file](configuration.md). Its tabs are General, Panel, Queue, Projects, Notifications, Agents, Documents, Privacy (⌘1 … ⌘8):

- **General:** shortcut, presence and away time, Start Hook when I log in, the terminal for Resume Session, appearance, version and updates.
- **Panel:** edge, display, Re-dock Now, whether "now" asks slide the panel in, and what follows Done or Skip. The [look](#the-plain-look), the [scene, the catches](#the-lake-and-the-fish) and the weather are here too.
- **Queue:** This Mac only or Pond, and how long closed asks stay. The Pond URL, token file, context and check interval, saved with the Connect button. The connection, whether the Pond's version suits this Hook, Send a Test Ask, and the [owner key](#the-owner-key).
- **Projects:** every project on your Pond, with its key, open asks and other names. Rename, merge and undo a merge here ([Projects](#projects)). From Hook 0.23.0.
- **Notifications:** which urgencies notify, sound, permission, and a test notification.
- **Agents:** the coding agents on this Mac and what Hook set up in each. That is the MCP server, the skill, the instructions and the replies hook. For Claude Code, the instructions are the Hook plugin and `~/.claude/rules/hook.md`. A piece you edited says **Edited by you** and stays until you choose. Here too: **Reinstall All**, and whether Hook sets up new agents by itself. `relay integrations` does the same in a terminal ([Agents](agents.md)).
- **Documents:** where a file row's Open goes, and the viewer's theme, colours and reading width.
- **Privacy:** crash reports and where they go, the activity log, and Save Diagnostics….

Each "?" button explains its row. A row's second action, such as Show in Finder, is a small icon button after the value; hover it for its name.
