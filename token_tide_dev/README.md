# Token Tide (Dev)

Development channel. This app has separate accounts and settings. Pause the stable scheduler before enabling Dev for the same accounts.

![Token Tide app icon](https://raw.githubusercontent.com/SirNoName2705/token-tide/main/icon.png)

Schedule Google Antigravity and OpenAI Codex quota windows around the hours you use them. Token Tide runs on x86-64 Home Assistant OS and checks five-hour and weekly limits through your signed-in accounts.

## Install in Home Assistant

Add this repository under **Settings → Apps → App store → ⋮ → Repositories**.

```text
https://github.com/SirNoName2705/token-tide
```

Install **Token Tide (Dev)**, select **Start**, then **Open Web UI**. Select **Manage accounts** to sign in. The overview shows available quota, reset times and the scheduler’s decision for each model group. Enable the scheduler in **Configuration** when you are ready for Token Tide to start quota windows.

[Installation, migration and update guide](https://github.com/SirNoName2705/token-tide/blob/main/token_tide_dev/DOCS.md)
