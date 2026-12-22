# Personal Server Organizer

Plan Discord folders and notification settings in your browser. The app runs on your computer and saves your decisions with Windows DPAPI. You apply the changes in Discord yourself. The app cannot see your existing Discord folders, mute settings or whether you followed a recommendation.

[Privacy policy](PRIVACY.md) · [Report an issue without private information](https://github.com/Karageorgiou/discord-server-organizer/issues/new)

## Try the demo first

Download the [source ZIP](https://github.com/Karageorgiou/discord-server-organizer/archive/refs/heads/main.zip), extract it to a private folder and open PowerShell in the folder containing `organizer.py`. Use Windows Python 3.9 or later and a current browser such as Brave. No packages or administrator access are needed.

```powershell
python .\organizer.py --demo
```

Open the printed address in Brave if it is not your default browser. The demo uses 18 fictional example entries and keeps edits in memory until you stop the process with Ctrl+C. It never uses Discord or your saved inventory.

## Connect your own inventory

If you already generated `discord_inventory.dpapi`, place it beside the scripts before your first launch. The organizer imports it once. Otherwise the organizer requests authorization on the first run.

1. Review the [Developer Terms](https://support-dev.discord.com/hc/en-us/articles/8562894815383) and [Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327) before creating an app in the [Developer Portal](https://discord.com/developers/applications).
2. Describe the app as a read-only server inventory and local planner. Configure its [privacy policy URL](https://github.com/Karageorgiou/discord-server-organizer/blob/main/PRIVACY.md). Fork maintainers should provide their own policy and contact details.
3. Under **OAuth2 → Redirects**, add exactly `http://127.0.0.1:8765/callback` and save.
4. Copy the numeric Application ID from **General Information**. Keep passwords, tokens and client secrets out of the terminal and GitHub.

```powershell
python .\organizer.py
```

Enter the ID if prompted. Check the account and approve only the server-list permission (`guilds`). The browser callback waits up to five minutes. The planner uses `http://127.0.0.1:8766/`. Keep PowerShell running while you work on a trusted computer. Close the tab and stop the program with Ctrl+C after **Encrypted & saved** appears.

## Plan, then apply

- Review name-based suggestions. The organizer leaves uncertain servers uncategorized. The initial local recommendation is Mentions for university matches and Muted for other servers. Adjust friends and important channels first.
- Create a folder or use the dots beside a folder to rename, recolor or remove it. Drag a server by its name or icon onto a folder. You can also use its dropdown. Removing a local folder moves its servers to Uncategorized.
- Select several servers and use the bulk controls. Press `/` to search, Ctrl+A to select visible rows, Ctrl+Z to undo and Ctrl+Y to redo. Reloading clears undo history.
- In Cleanup, work through folders in Discord and mark completed rows. Editing a decision reopens that task. The Done column records your confirmation only.
- After stopping the app, run `python .\organizer.py --refresh` to authorize again with the same account. Existing choices follow server IDs. New servers appear under New servers until the next refresh. Missing servers are removed from the plan only after confirmation.

The plan lives in `organizer.dpapi`. It includes the inventory and remains separate from the optional CLI snapshot. Use the same Windows account and device. Avoid syncing or committing these files. Delete them when finished and revoke the app separately under **Discord → User Settings → Authorized Apps**.

## CLI and tests

Run `python .\discord_inventory.py --test` for an offline encryption check. The original CLI still supports `python .\discord_inventory.py` to create a snapshot and `python .\discord_inventory.py --show` to display saved names. It does not show GUI edits.

Run `python -m unittest -v` for synthetic backend tests. The DPAPI round-trip test runs only on Windows. The tests do not contact Discord.
