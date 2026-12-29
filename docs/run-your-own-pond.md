# Run your own Pond

For an existing Compose installation, see [Adopt an existing Compose Pond](adopt-a-legacy-pond.md).

A Pond keeps your queue available to Hook on your Mac, your phone and your agents. You need a Hook build with `hook pond install`, a published signed Pond image with the `admission`, `longAnswers` and `managedInstall` features, and Hook clients that support **Join a Pond**. The first device to claim the invite becomes the administrator. Telegram is optional.

## Prepare the server

Use a Linux AMD64 or ARM64 host with Python 3.9 or later, Docker Engine, Docker Compose v2 or later, and storage for the queue, a working copy and backups. The SSH account needs access to the local Docker socket. Keep its SSH access available for recovery.

From your Mac, connect once with `ssh operator@pond.example`. Compare the host-key fingerprint with the server console before accepting it. Confirm that the account can run `docker version` and `docker compose version` without an interactive password prompt. The installer uses the same SSH configuration and requires a known host key. Choose an unused folder under the account’s home. The default is `~/pond`.

## Give the Pond an HTTPS address

Choose one HTTPS origin that the server, your Mac and your phone can reach. Use the same origin for pairing and future connections. The installer publishes the service on the server’s `127.0.0.1:8790`. You provide the HTTPS proxy.

**Public domain with Caddy.** Point your domain’s DNS records at the proxy. Allow incoming TCP ports 80 and 443 to Caddy. On the Pond host, add this site to the Caddyfile, substituting your domain, then validate and reload Caddy. Keep port 8790 private. [Caddy reverse proxy guide](https://caddyserver.com/docs/quick-starts/reverse-proxy)

```caddyfile
pond.example {
    reverse_proxy 127.0.0.1:8790
}
```

A proxy on another machine has its own loopback interface. Give it a private tunnel to the Pond host. For example, an SSH forward on the proxy can bind its local port 18790 to the Pond host’s loopback port 8790. Point the proxy upstream at `127.0.0.1:18790` and supervise that tunnel.

**Private HTTPS with Tailscale.** Connect the Pond host and both devices to your tailnet. Enable HTTPS certificates for the tailnet and allow these devices to reach the host. On the Pond host, run the following commands and use the HTTPS origin Serve prints. [Tailscale Serve reference](https://tailscale.com/docs/reference/tailscale-cli/serve)

```sh
tailscale serve --bg http://127.0.0.1:8790
tailscale serve status
```

If Hook installed the Pond, [Hook can do this for you](#a-private-address-on-your-tailnet).

For a LAN-only proxy, use a DNS name and a certificate trusted on every device. A phone on cellular needs a route into that network, such as Tailscale.

## A private address on your tailnet

If Hook installed your Pond, it can give the Pond a private HTTPS address on your Tailscale tailnet. Hook starts the official Tailscale container beside the Pond and turns on Tailscale Serve. Funnel stays off, so nothing on the public internet reaches the Pond. The Pond keeps listening on the server's `127.0.0.1:8790`, and your own proxy keeps working.

Being in your tailnet grants nothing. Every device still needs an invite, a six-digit code and your approval. The Pond never reads Tailscale's user headers. A Pond that Hook did not install keeps its own route. For that, use the manual steps above.

Each device that uses the address needs the Tailscale app, signed in to the same tailnet. Hook does not sign in to Tailscale for you at this stage. The Mac you set up from does not need Tailscale: when it has no route to the address, Hook checks the address from the Pond's server.

### Do this once in Tailscale

1. Have a Tailscale account and a tailnet. An existing one is fine.
2. In the admin console under **DNS**, turn on MagicDNS, then turn on **HTTPS Certificates**.
3. Under **Access controls**, add the tag and allow tailnet members to reach it on TCP 443. Add these lines to the policy. Do not add a Funnel attribute.

```json
"tagOwners": {"tag:pond": ["autogroup:admin"]},
"grants": [{"src": ["autogroup:member"], "dst": ["tag:pond"], "ip": ["tcp:443"]}]
```

If your policy already has a `tagOwners` or `grants` block, add these entries to it instead of a second block. With the default allow-all policy you only need the tag.

Certificate names go into public Certificate Transparency logs. The Pond's name will be public, and so will your tailnet's DNS name (the `tailnet-name` part of `pond.tailnet-name.ts.net`). To avoid a name that identifies you, rename the tailnet to a random name in the admin console before you turn on HTTPS Certificates. Renaming it later changes the address.

### Set it up

For a Pond that Hook already manages:

```sh
hook pond private on
```

For a new Pond:

```sh
hook pond install operator@pond.example --private
```

Hook shows three steps:

1. **Sign in.** The Pond joins your tailnet. Hook prints a Tailscale sign-in link on your terminal. Open it and sign in. With an auth key there is no link: Hook shows "Waiting for the Pond to join your tailnet." until the node joins.
2. **Approve.** If your tailnet requires device approval, approve the Pond in the admin console. Without device approval this step passes by itself.
3. **HTTPS.** Hook checks that the certificate is valid and that the address answers as this Pond. A new certificate can take up to 3 minutes. If this Mac is not on your tailnet, the Pond's server runs the check and Hook says "Checked from the Pond's server; this Mac is not on the tailnet."

If you stop or the command times out, run the same command again. It resumes where it stopped. Exit code 3 means Hook is still waiting on you, not that it failed. Exit code 1 means it failed, and 2 means the Pond is not managed by Hook or the options are wrong. With `install --private`, Hook prints the invite only after the HTTPS check passes. If this Mac has no route to the address and the check from the Pond's server could not run (for example, the Tailscale image lacks the tools), Hook ends with "Set up, not yet checked from this Mac" and exit code 3. The run stops before it commits or prints an invite. Run the same command again (`hook pond install … --private` or `hook pond private on`), or install the Tailscale app on this Mac and sign in to your tailnet first so Hook can check from here. `hook pond private status` is an optional check.

**Choose the node name.** The default name is `pond`. `--name NAME` changes it. Use lowercase letters, digits and hyphens, 2 to 31 characters, starting with a letter. Hook refuses a name that contains your SSH user, your SSH host or your Mac's name.

**Sign in with the browser or an auth key.** By default Hook adds `tag:pond` to the node, so the node's key does not expire. If you sign in through the browser with `--no-tag`, the node has no tag. Turn off key expiry for the Pond in the admin console, or it drops off the tailnet when the key expires.

To skip the browser, create an auth key in the admin console: one-use, tagged `tag:pond`, and pre-approved if your tailnet requires approval. Store it in your login Keychain. The command asks for the key at a hidden prompt:

```sh
security add-generic-password -a "$USER" -s hook-tailscale-authkey -U -w
```

Then pass the service name:

```sh
hook pond private on --auth-key-keychain hook-tailscale-authkey
```

Hook reads the key from the Keychain and sends it to the server over SSH, never as a command argument. The server deletes its copy once the node runs, or when Tailscale refuses the key. Hook has no field to paste a key into.

### Commands and options

| Command | What it does |
|---|---|
| `hook pond private on` | Sets up the private address. |
| `hook pond private status` | Shows the three steps and whether the address works. Exits 0 when ready, 3 when setup is unfinished, 1 when the address answers as a different Pond or the private connection is off. |
| `hook pond private off` | Removes the private address. |
| `hook pond install HOST --private` | Installs a new Pond that uses only the private address. |

Options for `on`:

- `--name NAME` sets the node name (default `pond`). If a private connection already uses another name, Hook refuses with "The private connection already uses the name … Turn it off first to change it". Run `hook pond private off`, then `on` with the new name. Tailscale may still give it a suffix such as `pond-1` while an old device with that name is listed: Hook uses the name Tailscale assigned, and a rerun with the same `--name` still works. See [Turn it off](#turn-it-off).
- `--auth-key-keychain SERVICE` reads a one-use key from the Keychain item.
- `--no-tag` skips `tag:pond`. Use it when your tailnet refuses the tag.
- `--use-for-invites` makes new invites carry the private address. See below.
- `--wait SECONDS` sets how long Hook waits for you (default 900).
- `--json` prints one JSON object per line, for the Hook app.

`status` and `off` take `--json`. `off` also takes `--confirm`. `install --private` takes `--name`, `--auth-key-keychain` and `--no-tag`.

`install --private` cannot be combined with `--url` or `--telegram-owner-id`. Turn on Telegram after the private address works.

### A Pond that already has an address

`private on` adds the private address beside the existing one. New invites keep the old address unless you add `--use-for-invites`. Devices that already joined keep the address they have and keep working while that route exists. To move a device, join again with a new invite. Keep the old route until every device has moved.

### Limits

Behind Serve, every tailnet client reaches the Pond from the same address. Claim attempts share one rate limit for all of them. That suits a household Pond.

### Turn it off

```sh
hook pond private off
```

Hook logs the node out of your tailnet, then removes the Tailscale service, its config folder and its state volume. Tailscale keeps the logged-out device listed for a while. If you turn the private connection on again while it is listed, the Pond can get a new name such as `pond-1`, and so a new address. To keep the name, remove the old device under **Machines** in the admin console first. Either way, devices must join again with a new invite.

If the private address is the Pond's only address, or if new invites use the private address, `off` needs `--confirm`, because devices using it lose the connection. If it was the only address, the Pond has no address afterwards. `hook pond status` and `hook pond update` say no managed Pond is configured until you run `hook pond private on` again or reinstall with `--url`.

For problems, see [Private connection](troubleshooting.md#private-connection).

## Install and join

On your Mac, substitute your SSH account and HTTPS origin. Add `--folder ~/your-folder` with the tilde **quoted** if you choose another remote folder, for example `--folder '~/services/pond'`. Its parent directory must already exist.

```sh
hook pond install operator@pond.example --url https://pond.example
```

Hook verifies the release’s platform, digest and signature, starts the Pond, and checks its authenticated version and HTTPS health. It then displays a one-use link and QR code on your terminal. Open **Join a Pond** on your first device and scan the code or paste the link within 15 minutes. Treat both as credentials. If the link expires before anyone joins, run the same install command to replace it.

Open `https://pond.example/health` on the phone on the network you intend to use. Check that HTTPS validates and the response says `"ok": true`. If the Mac connects but the phone cannot, check the phone’s DNS, VPN, access rules and certificate trust. Replacing an invite cannot repair an unreachable origin.

For a second device, create a device invite on an admitted device. Join on the new device, compare the six-digit code on both screens and approve on the existing device. Use **Devices** to revoke a lost device or retired agent.

## Enroll an agent and test a round trip

Create an agent invite on an admitted device. On the agent host, run the following as the account that runs the agent. Use a separate profile if that account also has an owner profile.

```sh
export RELAY_CONFIG="$HOME/.config/relay/agents/builder.json"
hook host enroll --agent Builder
```

Paste the invite at the hidden prompt. Compare the host’s six digits with the request on your device and approve. On Linux, the agent account needs `secret-tool` and an unlocked Secret Service collection. Have the agent post a test ask. Answer it on your phone, then check the answer from the same agent profile. This works with native admission and no Telegram bot.

## Optional Telegram

Before the first install, add a generic password in the Mac login Keychain. Use **Hook Pond Telegram** for the item name, the exact HTTPS origin for its account, and the bot token for its password. Append `--telegram-owner-id YOUR_NUMERIC_ID` to the install command. Hook reads the token from Keychain and transfers it over SSH to the protected server configuration.

## Update and rollback

```sh
hook pond status
hook pond update
hook pond rollback
```

Status reports the installed version, index digest, platform, health, admission mode, Telegram setting, last snapshot and operation. After the first claim, status also checks the enrolled credential on this Mac. A missing or revoked credential reports degraded status. Use `--json` for machine-readable output. In Hook’s Queue settings, a managed installation uses the bundled updater. An existing advanced update command takes precedence until you clear it. From Hook 0.22.0, Hook asks which of the two to use.

Update verifies and pulls the candidate before stopping the serving process. It snapshots the queue and credentials and probes a working copy with external writes held. A failed check before commit restores the previous verified service. If SSH drops, the command keeps asking for 5 minutes. After that, reconnect and run status. The operation is detached and can finish on the host. If the host itself restarted, rerun the interrupted command to recover.

Look up the snapshot ID with status. On the host, `backups/<id>/` contains the SQLite backup, protected data files and verification manifest. `recovery/<id>/` holds the matching Compose file, protected configuration and image and volume identities. Keep both directories private and copy them together to protected backup storage. Retain the recorded previous image and volume for rollback.

Rollback checks the previous snapshot and takes a fresh recovery copy before switching. If the queue or admission records changed since the update, the command keeps the current data and reports the recovery copy and time window. Reconcile new asks, answers, revocations and consumed invites on an isolated copy before authorizing any restore. Keep a service that cannot enforce the current revocations isolated.

## Recover access after losing your last device

SSH into the server and change to the managed installation folder. Generate a recovery invite from a private terminal.

```sh
docker compose exec -T mailbox python3 -m mailbox.admin admission invite --recovery
```

Open the returned link on your replacement device. If the device slots are full, list them with `docker compose exec -T mailbox python3 -m mailbox.admin admission devices`. Add `--replace DEVICE_ID` to the recovery command to select the lost device. After joining, review the admitted devices and revoke any remaining lost credentials.
