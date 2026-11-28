# Token Tide

Schedule Google Antigravity and OpenAI Codex quota windows around the hours you want to use them. Token Tide checks five-hour and weekly limits through the signed-in provider CLIs.

![Token Tide app icon](icon.png)

## Home Assistant OS (x86-64)

Install Token Tide through the Home Assistant app store using the repository URL below. Open the web UI to sign in, check both accounts and preview the schedule before enabling the daemon. Use one active scheduler per account.

```text
https://github.com/SirNoName2705/token-tide
```

The same repository also offers **Token Tide (Dev)**. Install Dev to try upcoming changes. It has its own settings and sign-ins. Pause the stable scheduler before enabling Dev for the same accounts.

Follow the [installation, migration and update guide](DOCS.md).

## Standalone CLI

Requires Linux, Python 3.11+, uv, and signed-in provider CLIs.
From the repository root:

```sh
uv sync --locked
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/ttide"
cp -n config.example.toml "${XDG_CONFIG_HOME:-$HOME/.config}/ttide/config.toml"
uv run ttide status
uv run ttide tick --dry-run
uv run ttide tick
uv run ttide daemon
```

Use `ttide --config PATH status --json` to inspect a different configuration.
Targets use the system's local time. For the example 09:00 target, the scheduler
holds fresh 5h windows from 02:00 until 05:00. A weekly-only group can start
immediately. The daemon polls and also wakes for earlier planned triggers.
Restart the daemon after editing its configuration.

Real ticks store observations in `$XDG_STATE_HOME/ttide/state.json` and serialize
local writers. The default state directory is `~/.local/state/ttide`; logs are
in its `logs/` subdirectory. Status and dry runs only inspect quota state.
A first Codex reading of 0% used with a future reset needs a second observation
to distinguish a moving reset from a running window. Reset credits are displayed
with their expiration dates.

To run at login, create `~/.config/systemd/user/ttide.service`, substituting
your checkout path, then run `systemctl --user daemon-reload` and
`systemctl --user enable --now ttide.service`. Set absolute provider binary
paths in the TOML if they are outside your user service's PATH.

```ini
[Unit]
Description=Token Tide quota scheduler

[Service]
ExecStart=/absolute/path/to/token-tide/.venv/bin/ttide daemon
Restart=on-failure
RestartSec=30

[Install]
WantedBy=default.target
```
