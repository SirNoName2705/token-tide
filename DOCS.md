# Token Tide on Home Assistant OS

Token Tide runs on x86-64 Home Assistant OS. Leave the app in **setup** mode while signing in and checking the schedule. Your PC can be off while the app runs.

## Install from the app store

1. Open **Settings → Apps → App store → ⋮ → Repositories**. Add `https://github.com/SirNoName2705/token-tide`. The repository must be readable by Supervisor and its default branch must contain `repository.yaml`.
2. Find **Token Tide** and select **Install**. Home Assistant builds the image and verifies the pinned provider CLI downloads. The first build needs internet access and may take several minutes. Check the Supervisor log if installation fails.
3. Select **Start**, then **Open Web UI**.

## Sign in and check the schedule

1. Choose **1** for Antigravity. Open the Google URL in another tab, sign in with your personal account, and paste the returned code into the app terminal. [Antigravity sign-in guide](https://antigravity.google/docs/cli-install)
2. Choose **2** for Codex. Open the displayed URL and enter the device code. If needed, enable device-code login in your ChatGPT account security settings. [Codex authentication guide](https://developers.openai.com/codex/auth/)
3. Keep the terminal open until sign-in completes. Choose **3** to see both accounts’ quotas, then **4** to preview a tick. The preview shows what the scheduler would do without sending a prompt.
4. Restart the app in **setup** mode and choose **3** again to confirm that both accounts are still signed in. Credentials live under `/data/home` and scheduler state under `/data/state`. Protect app backups like account credentials.

## Enable the scheduler

Under **Configuration**, set the polling interval and target times. For example, a target of `09:00` with `1h` remaining in the previous window gives an ideal start of 05:00 in the Home Assistant time zone. A hold of `3h` reserves the three hours before that start. Save changes and restart the app.

After checking the preview, stop any other Token Tide instance for these accounts and disable its automatic start. Set **Mode** to **run**, save, and restart. Token Tide checks immediately and may send a minimal prompt when a window is due. Enable **Start on boot** for continuous operation. Check the app log for scheduling decisions. To sign in again, switch back to **setup** and restart.

## Update or switch installations

For an update of the same repository app, create an app backup and install the offered update. The app keeps its private storage. Check the mode, targets and sign-ins after the update.

When switching from a local installation, Home Assistant assigns the repository app a separate data directory. Back up the local app, record its settings, disable **Start on boot** and stop it. Install the repository app in **setup**, copy your settings, and sign in to both providers again. The scheduler starts with fresh observations. Check the quotas and preview, then restart and verify sign-in before enabling **run**. To switch back, stop the repository app and disable its automatic start first.

## Install a local test package

From the project checkout, run `scripts/package-haos /tmp/token-tide-haos.zip`. Extract the ZIP and copy the entire `token_tide` directory into the Home Assistant `local_apps` share, for example using Samba. The manifest should be at `/local_apps/token_tide/config.yaml`. Terminal & SSH exposes this directory at `/local_apps` (older versions use `/addons`).

Open the app store and look for **Token Tide** under local apps. If needed, check for updates in the store menu and refresh. Select **Install**, then **Start** and **Open Web UI**. Follow the sign-in checks above.
