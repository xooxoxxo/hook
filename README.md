<p align="center"><img src="site/img/brand/hook-tile-256.png" width="128" height="128" alt="Hook logo: a chrome hook with a lime worm"></p>

<h1 align="center">Hook</h1>

Hook (formerly Relay) is a macOS menu-bar inbox for your coding agents: Claude Code, Codex, Cursor and [more](docs/agents.md#the-agents). When a session needs a key, a decision or a manual step, it lands here as a checklist you tick off.

[![CI](https://github.com/xooxoxxo/hook/actions/workflows/ci.yml/badge.svg)](https://github.com/xooxoxxo/hook/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Homepage and product guide: [xooxoxxo.github.io/hook](https://xooxoxxo.github.io/hook/)

How an ask goes:

- Your session posts an ask: numbered steps with copy-paste commands.
- You follow it in the panel. **Send** passes your answers on, **Done** closes the ask, **Skip** closes it unfinished.
- The session carries on with your answer.

Every ask you finish gives you a fish: a small fishing scene sits above the queue. You can fold it away, keep it still or hide the catches in Settings › Panel. Or choose Plain there, for a normal Mac panel without any of it.

Runs entirely on your Mac by default. With an optional [Pond](docs/run-your-own-pond.md) (formerly called the mailbox), a small server you run, your Macs and agents share one queue, and Telegram can reach you when you are away.

For people who run coding agents on a Mac and want one place to answer what their sessions are waiting on.

## Quick start

You need macOS 14+ on Apple silicon or Intel, and Python 3.9+. Nothing is compiled on your Mac.

1. Download `Hook-<version>.dmg` from the [latest release](https://github.com/xooxoxxo/hook/releases/latest). It is signed and notarized by Apple.
2. Open it and drag Hook to Applications.
3. Open Hook from Applications. At its first launch it installs the `relay` command, MCP server and skill to `~/.local/share/hook`, sets up the agents it finds, and opens its setup window. Hook then looks for updates once a day, and installs one when you choose it.

Or install from Terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/xooxoxxo/hook/main/scripts/get.sh | bash
```

It downloads the latest release, checks it against the release's `SHA256SUMS`, and installs Hook.app to `~/Applications` and the rest as above. Installer options go after `bash -s --`, for example `| bash -s -- --local`.

Once Hook runs:

1. Right-click the menu-bar icon and choose Settings… › Agents: each agent and what Hook set up in it. A step only you can do, such as trusting Hook's hook in Codex, arrives as an ask.
2. In Settings › Queue, click Send a Test Ask. A fish appears on the hook in the menu bar; open the ask, tick the step and press Done.

## Documentation

| I want to | Page |
|---|---|
| Install, update, uninstall | [install.md](docs/install.md) |
| Use the panel and shortcuts | [using.md](docs/using.md) |
| Set up my agents (MCP, CLI, hooks) | [agents.md](docs/agents.md), [claude-code.md](docs/claude-code.md) |
| Write an ask | [instructables.md](docs/instructables.md) |
| Share one queue between Macs, or get asks on Telegram | [run-your-own-pond.md](docs/run-your-own-pond.md) |
| Fix a problem | [troubleshooting.md](docs/troubleshooting.md) |
| See what Hook records and sends | [privacy.md](docs/privacy.md) |
| Contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

Everything else: [docs/](docs/README.md).

## License

This repository is MIT: the `hook` command, the MCP server, the skill, the installer and the docs. See [LICENSE](LICENSE). The pictures in `site/img` are not: they show the Hook app and its art, all rights reserved. The Hook app itself is closed source after 0.18.0; the app code still here is that last public version.
