# Personal Server Organizer privacy policy

Effective December 22, 2026

[Karageorgiou](https://github.com/Karageorgiou) maintains this Windows utility. It lets you review the Discord servers you belong to so you can plan your own folders and notification settings. The utility runs on your computer. The maintainer operates no server that receives your inventory.

## What happens when you run it

- **Offline test.** `--test` encrypts and decrypts dummy data in memory. It makes no Discord request and saves no inventory.
- **Authorization.** You enter a numeric application ID. Your browser opens Discord's consent page for the `guilds` permission. A temporary listener on `127.0.0.1:8765` receives the authorization response. The script exchanges the code with Discord over HTTPS using PKCE. It handles authorization codes and tokens in memory and does not write them to the inventory or a log. Your browser may keep a history of visited URLs.
- **Inventory.** Discord receives the authorization and server-list requests. Its response can include server metadata such as ownership and permission flags. The utility keeps server names, IDs and icon URLs where available. The command-line inventory only constructs these URLs. The graphical organizer requests icons from Discord’s CDN when displayed. Discord receives the icon path and normal network details including your IP address. Your browser may cache the images. It does not request messages, contacts, member lists or your email address.
- **Viewing.** `--show` decrypts the local inventory and displays names in your terminal. Anyone who can see your screen or terminal history may see them.
- **Organizer.** Your browser connects to a temporary server on `127.0.0.1:8766`. The app uses server IDs to match your choices after a refresh and uses server names to suggest folders locally. The plan includes the inventory, folder names and colors, alert preferences, suggestions, new-server flags and completion status. Undo history lives in the tab until you close or reload it. The demo on port 8767 uses sample data in memory only.

## Storage and sharing

Windows DPAPI encrypts the inventory and plan under your current Windows account before the utility writes `discord_inventory.dpapi` (CLI) or `organizer.dpapi` (GUI) beside the scripts. The GUI can import an existing CLI file. The two files then remain independent. Other local processes can reach the organizer while it runs. Use a trusted computer and stop the process after use. Programs running as you may also be able to decrypt it. Choose a private folder and check your backup and sync settings.

The script has no analytics, advertising or third-party uploads. It does not send the inventory to GitHub, the maintainer or AI services. If you copy names, share screenshots or sync the folder, the recipients may retain those copies. Discord handles its own services under its [privacy policy](https://discord.com/privacy).

## Access, correction and deletion

The files stay on your computer until you delete them. Stop the program and delete both files when you no longer need them. Clear cached icons through your browser if needed. Remove any copies from backups, synced folders and the Recycle Bin as appropriate. To correct outdated data, update the source information in Discord where possible, run the organizer with `--refresh` or delete the CLI snapshot and regenerate it. Edit folder choices in the organizer. You can revoke the app in Discord under **User Settings → Authorized Apps**. Revocation and local file deletion are separate steps.

For privacy questions, help correcting or deleting data, or reports of misuse, [open an issue](https://github.com/Karageorgiou/discord-server-organizer/issues/new) addressed to the maintainer. Issues are public. Describe the problem without including server names, IDs, files, credentials, callback URLs or screenshots. The maintainer cannot access or erase files on your device remotely.
