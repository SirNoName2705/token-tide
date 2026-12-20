# Token Tide on Home Assistant OS

Token Tide runs on x86-64 Home Assistant OS. New installations start with the scheduler paused. Your PC can be off while the app runs.

## Install from the app store

1. Open **Settings → Apps → App store → ⋮ → Repositories**. Add `https://github.com/SirNoName2705/token-tide`. The repository must be readable by Supervisor and its default branch must contain `repository.yaml`.
2. Find **Token Tide (Dev)** and select **Install**. Home Assistant builds the image and verifies the pinned provider CLI downloads. The first build needs internet access and may take several minutes. Check the Supervisor log if installation fails.
3. Select **Start**, then **Open Web UI**.

## Sign in and check the schedule

1. Open **Manage accounts** and choose **1** for Antigravity. Open the Google URL in another tab, sign in with your personal account, and paste the returned code into the app terminal. [Antigravity sign-in guide](https://antigravity.google/docs/cli-install)
2. Choose **2** for Codex. Open the displayed URL and enter the device code. If needed, enable device-code login in your ChatGPT account security settings. [Codex authentication guide](https://developers.openai.com/codex/auth/)
3. Keep the terminal open until sign-in completes. Select **Close** to see both accounts’ quotas and the next decision. The preview shows what the scheduler would do without sending a prompt.
4. Restart the app and open the overview again to confirm that both accounts are still signed in. Credentials live under `/data/home` and scheduler state under `/data/state`. Protect app backups like account credentials.

## Enable the scheduler

Under **Configuration**, set the polling interval and target times. For example, a target of `09:00` with `1h` remaining in the previous window gives an ideal start of 05:00 in the Home Assistant time zone. A hold of `3h` reserves the three hours before that start. Save changes and restart the app.

Each target can apply to **all**, **agy** (Antigravity) or **codex**. A provider uses its own targets when present and otherwise uses the shared targets. Existing entries apply to both providers. Keep a shared target if you want a fallback. With no applicable targets, the scheduler follows the expiry settings without a target hold.

For example, keep a shared target of **10:00** with **2h** remaining and **3h** hold. Add an **agy** target of **12:00** with the same durations. Codex then plans **07:00–12:00**, and Antigravity **09:00–14:00**. The overview shows the planned window alongside the reset actually reported by each model group.

After checking the preview, stop any other Token Tide instance for these accounts and disable its automatic start. Under **Configuration**, show unused optional options if needed. Turn on **Enable scheduler**, save, and restart. Token Tide checks immediately and may send a minimal prompt when a window is due. Enable **Start on boot** for continuous operation. Check the app log for scheduling decisions. To sign in again, open **Manage accounts** at any time.

## Update or switch installations

Upgrading from 0.2.x preserves your previous setup/run choice until you set **Enable scheduler**. On installations where the switch is hidden, select **Show unused optional configuration options**.

For an update of the same repository app, create an app backup and install the offered update. The app keeps its private storage. Check the scheduler switch, targets and sign-ins after the update.

When switching from a local installation, Home Assistant assigns the repository app a separate data directory. Back up the local app, record its settings, disable **Start on boot** and stop it. Install the repository app. Leave the scheduler paused while copying your settings and signing in to both providers again. The scheduler starts with fresh observations. Check the quotas and preview, then restart and verify sign-in before enabling the scheduler. To switch back, stop the repository app and disable its automatic start first.

## Install a local test package

From the project checkout, run `scripts/package-haos /tmp/token-tide-haos.zip`. Extract the ZIP and copy the entire `token_tide` directory into the Home Assistant `local_apps` share, for example using Samba. The manifest should be at `/local_apps/token_tide/config.yaml`. Terminal & SSH exposes this directory at `/local_apps` (older versions use `/addons`).

Open the app store and look for **Token Tide** under local apps. If needed, check for updates in the store menu and refresh. Select **Install**, then **Start** and **Open Web UI**. Follow the sign-in checks above.

## Add quota sensors to a Home Assistant dashboard

The optional package adds three read-only sensors per provider. Five-hour and weekly percentages show the lowest remaining quota across that provider’s model groups. The timestamp shows the earliest planned trigger among groups that are waiting. It is unknown while paused or when no future trigger is planned. Sensors read the app’s latest snapshot once per minute.

1. From the app source directory, use `haos/dashboard/sensors.yaml` and `haos/dashboard/dashboard.yaml`. Enable [Home Assistant packages](https://www.home-assistant.io/docs/configuration/packages/) and copy the sensor package into your packages directory as `token_tide.yaml`. In the resource URL, use the **Hostname** shown on the app’s Info tab if yours differs.
2. Check the Home Assistant configuration and restart Core. Under **Developer tools → States**, look for `sensor.token_tide_`. A signed-out provider shows as unavailable.
3. Create an empty dashboard under **Settings → Dashboards**. In its raw configuration editor, paste the contents of `dashboard.yaml` and save.

## Troubleshoot logs

The app log records quota decisions and provider errors. For login-terminal connection details, enable **Debug login terminal** in the optional configuration settings and restart the app. Disable it after collecting the relevant entries.

If Home Assistant shows **Failed to fetch** above the log, select **Refresh** in the log viewer. Open the app’s Web UI to check the time of the last quota reading. If the error recurs, note the time, whether the app was restarting, and the matching Supervisor log entries.

### Native Home Assistant sensors

The companion token-tide-ha integration reads the same status snapshot on port
8100. Confirm the discovered app under Devices & services or enter its internal
hostname from the app Info tab. Before adding it, record the old entity IDs,
remove the six Token Tide REST sensor definitions and restart Home Assistant.
See the integration README for migration and optional dashboard setup. Pause
one scheduler when Stable and Dev share provider accounts.

In `GET /status.json`, each bucket under `report.providers.agy.groups[].buckets[]`
includes the reset time reported by Antigravity. A missing reset time is
represented by `null`. Treat both `null` and `1970-01-01T00:00:00Z` as unknown
and omit the countdown, as the app does. Read `remaining_fraction` separately
for the available quota.

The default Gemini trigger uses Helium Low, with Hydrogen Low as the fallback
when Helium Low is unavailable. If both are missing from the Gemini quota group,
the default skips the Gemini trigger. Explicit model preferences can override
the default selection.
