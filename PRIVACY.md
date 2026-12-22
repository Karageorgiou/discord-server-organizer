# Personal Server Organizer privacy policy

Effective December 22, 2026

[Karageorgiou](https://github.com/Karageorgiou) maintains this Windows utility. It lets you review the Discord servers you belong to so you can plan your own folders and notification settings. The utility runs on your computer. The maintainer operates no server that receives your inventory.

## What happens when you run it

- **Offline test.** `--test` encrypts and decrypts dummy data in memory. It makes no Discord request and saves no inventory.
- **Authorization.** You enter a numeric application ID. Your browser opens Discord's consent page for the `guilds` permission. A temporary listener on `127.0.0.1:8765` receives the authorization response. The script exchanges the code with Discord over HTTPS using PKCE. It handles authorization codes and tokens in memory and does not write them to the inventory or a log. Your browser may keep a history of visited URLs.
- **Inventory.** Discord receives the authorization and server-list requests. Its response can include server metadata such as ownership and permission flags. The utility saves only server names, IDs and icon URLs, where available. It constructs the URLs locally without downloading icons. It does not request messages, contacts, member lists or your email address.
- **Viewing.** `--show` decrypts the local inventory and displays names in your terminal. Anyone who can see your screen or terminal history may see them.

## Storage and sharing

Windows DPAPI encrypts the inventory under your current Windows account before the script writes `discord_inventory.dpapi` next to the script. Programs running as you may also be able to decrypt it. Choose a private folder and check your backup and sync settings.

The script has no analytics, advertising or third-party uploads. It does not send the inventory to GitHub, the maintainer or AI services. If you copy names, share screenshots or sync the folder, the recipients may retain those copies. Discord handles its own services under its [privacy policy](https://discord.com/privacy).

## Access, correction and deletion

The file stays on your computer until you delete it. Delete it as soon as you finish your review. Remove any copies from backups, synced folders and the Recycle Bin as appropriate. To correct outdated data, update the source information in Discord where possible, delete the snapshot and run the tool again. You can revoke the app in Discord under **User Settings → Authorized Apps**. Revocation and local file deletion are separate steps.

For privacy questions, help correcting or deleting data, or reports of misuse, [open an issue](https://github.com/Karageorgiou/discord-server-organizer/issues/new) addressed to the maintainer. Issues are public. Describe the problem without including server names, IDs, files, credentials, callback URLs or screenshots. The maintainer cannot access or erase files on your device remotely.
