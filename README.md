# Personal Server Organizer

Review your Discord server memberships in a local Windows terminal. The tool saves an encrypted snapshot and lists server names alphabetically. You decide which servers to group or mute in Discord. The script makes no changes to folders, memberships or notifications.

**[Privacy policy](PRIVACY.md)** · [Report an issue](https://github.com/Karageorgiou/discord-server-organizer/issues/new)

## Test locally

Use native Windows Python 3.9 or later with PowerShell. No additional packages are required. Save [discord_inventory.py](discord_inventory.py) in a private folder and run this command there.

```powershell
python .\discord_inventory.py --test
```

This checks Windows DPAPI with dummy data. It does not test Discord authorization.

## Set up your own Discord application

1. Review the [Developer Terms](https://support-dev.discord.com/hc/en-us/articles/8562894815383) and [Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327) before registering an app in the [Developer Portal](https://discord.com/developers/applications).
2. Describe the app as a read-only server inventory. Set its privacy policy URL to the policy that applies to your deployment. For the maintainer's version the link is [PRIVACY.md](https://github.com/Karageorgiou/discord-server-organizer/blob/main/PRIVACY.md). Fork maintainers should provide their own policy and contact details.
3. In **OAuth2 → Redirects**, add exactly `http://127.0.0.1:8765/callback` and save.
4. Copy the numeric **Application ID** from **General Information**. Keep passwords, tokens and client secrets out of the terminal and GitHub.

## Collect and view

```powershell
python .\discord_inventory.py
```

Enter the application ID. Check the account and app on Discord's consent screen. Approve only the server-list permission (`guilds`). The script waits up to five minutes for the browser callback and checks encryption before saving. It refuses to overwrite an existing snapshot.

```powershell
python .\discord_inventory.py --show
```

Names appear in the terminal. Keep them private. When finished, delete `discord_inventory.dpapi` beside the script and revoke access in **Discord → User Settings → Authorized Apps**. Avoid posting private information in issues.
