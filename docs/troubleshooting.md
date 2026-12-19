# Troubleshooting

## Hook and agents

- **Hook isn't running, or `relay` exits 2.** Run `open -a Hook`, then `relay list` to check that Hook answers.
- **"Port 47823 is in use by another app".** Set `port` in `~/.config/relay/config.json` to a free port. Hook and the clients follow it.
- **An agent has no `relay_post`.** `relay integrations status` lists each agent and the state of each piece. `relay integrations sync` (or Settings › Agents › Reinstall All) sets up what's missing; then start a new session. In Claude Code, `claude mcp list` should show `relay`.
- **A piece says Edited by you.** Something changed a file Hook wrote, or another file sits where Hook's goes, so Hook leaves it alone. Its Fix… menu in Settings › Agents offers Keep Mine, Show Difference and Use Hook's (which saves a `.bak` first). Commands: [Edited files](agents.md#edited-files).
- **An agent says Needs you.** A step only you can do waits in your queue (Show Ask opens it), or a file is `blocked`. A blocked file doesn't parse, and Hook never rewrites it. `relay integrations status` names the file; fix it, then run `relay integrations sync`.
- **Codex shows no Hook lines.** Codex runs a new hook only after you trust it. Run `codex`, type `/hooks`, select the hook that runs `relay hook replies` and choose Trust. Once is enough.
- **Cursor doesn't list `relay_post`.** Cursor loads a local plugin only when a window loads. After Hook adds or updates its plugin, run Developer: Reload Window from the Command Palette (Command-Shift-P).

## The app

- **No notifications.** Turn them on in System Settings › Notifications › Hook.
- **The shortcut doesn't work.** Another app owns it. Pick a new one in Settings › General.
- **The Pond is unreachable.** The menu-bar icon dims and the status bar says **Offline**; click it for the reason. Check the Pond URL and token file in Settings › Queue, and that the Pond answers. `relay list` prints the error too.
- **An update failed.** Read `~/Library/Logs/Hook/update.log`. A zip that doesn't match its `SHA256SUMS` is refused and nothing changes. The version before stays in `~/.local/share/hook` ([go back](install.md#update)).

## Private connection

Run `hook pond private status` to see which step stops. These are the messages it prints.

- **"Finish signing in in your browser. Hook waits here." (`login`).** The Pond is waiting for a Tailscale sign-in. Open the link Hook printed, or run `hook pond private on` again for a new link.
- **"Your tailnet refused tag:pond. Add it in Access controls, or continue without the tag." (`tag-refused`).** The policy has no `tag:pond`, or you are not its tag owner. Add it under `tagOwners` ([guide](run-your-own-pond.md#a-private-address-on-your-tailnet)), or run again with `--no-tag` and turn off key expiry for the Pond.
- **"Tailscale rejected the auth key. Make a new one-use key and store it again." (`key-rejected`).** The key was used, expired, revoked or not tagged `tag:pond`. Create a new one-use key, store it in the Keychain with the same service name and run the command again.
- **"Approve “pond” in the Tailscale admin console." (`approval`).** Your tailnet requires device approval. Approve the Pond under Machines. The command continues by itself, or run it again.
- **"Turn on HTTPS Certificates in the admin console’s DNS page." (`https-off`).** MagicDNS or HTTPS Certificates is off, so the Pond has no certificate name. Turn both on under DNS. The command keeps waiting.
- **"Waiting for Tailscale to issue the certificate." (`cert-pending`).** Tailscale has not issued the certificate yet. Wait up to 3 minutes. If Hook ends with "Tailscale did not issue the certificate within 3 minutes. Check Again later.", wait a while and run the same command again ("Check Again" is the Hook app's button).
- **"Set up, not yet checked from this Mac." (`no-route`).** This Mac has no route to your tailnet, and the check from the Pond's server could not run, because the server's Tailscale image lacks the tools it needs. Hook stopped before committing or printing an invite. Run the same command again (`hook pond private on` or `hook pond install … --private`). If it stops here again, install the Tailscale app on this Mac and sign in to your tailnet, so Hook can check from here. `hook pond private status` is an optional check. When the server check works, Hook says "Checked from the Pond's server; this Mac is not on the tailnet." and goes on.
- **"Funnel is on for the Pond. Turn it off in the admin console." (`funnel-on`).** Funnel would make the Pond public. Remove the Funnel attribute for the Pond in the policy or the admin console.
- **"Hook stopped waiting. Check Again when the step above is done." (`timeout`).** The `--wait` time ran out while a step waited on you. Finish the step, then run the same command again. It resumes. The same problem value also covers two HTTPS failures. "The private address did not answer within 3 minutes. Check Again later." means the name did not answer yet: wait and run the command again. "The private address answered, but not as this Pond." means the name belongs to another node: run `hook pond private off`, then `hook pond private on --name OTHER`.
- **"Run hook pond private on again".** An earlier `hook pond private on` stopped halfway, so `off`, `update` and invites refuse to run. Run `hook pond private on` again with the same options. It finishes the setup, and then the other commands work again. If you ran it with other options, Hook names the ones you started with, for example "Run hook pond private on again with the options you started with: --no-tag, browser sign-in". Rerun with those (`--no-tag` or none, and `--auth-key-keychain` only for "with an auth key").

## Crashes and logs

- **Hook crashed.** At the next launch, the panel's **Review…** bar opens **Send a Crash Report**, which sends to GitHub or your Pond ([Privacy](privacy.md)). After Not Now, or with crash reports Off, send the macOS crash file by hand: the newest `Hook-*.ips` in `~/Library/Logs/DiagnosticReports/` (open it in Console). Read it first: unlike Hook's report, it isn't redacted.
- **Hook quits and you can't tell why.** Each quit in `hook.log` names its cause: `quit clean=true cause=signal sig=TERM pid=1 from="launchd"`. A quit you didn't ask for shows the crash bar at the next launch. Settings › Privacy › **Save Diagnostics…** saves the rest in one redacted file for an issue ([Privacy](privacy.md#save-diagnostics)).
- **Where the logs are.** The activity log is `~/Library/Logs/Hook/hook.log` (and `hook.1.log` before it); Settings › Privacy › Activity log shows it in Finder. It holds events and redacted errors, never ask contents. Each line also goes to the system log: `log show --predicate 'subsystem == "Hook"' --last 1h`. The updater writes `~/Library/Logs/Hook/update.log` (before 0.12, `~/Library/Logs/Relay/update.log`; Hook moves it once).
