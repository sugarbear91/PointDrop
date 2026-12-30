# Troubleshooting

## It will not open

Run `pointdrop --version` and `pointdrop --doctor` as your normal logged-in desktop user. The doctor checks Python, Pillow, GTK/Cairo, XFCE settings and the native helper. A terminal outside the desktop can report X11 session failures; use `pointdrop --check-install` for component checks. Ensure you are on a 64-bit XFCE X11 session. Install using the matching .deb via APT, not the standalone `install` command, and never run the application with sudo.

If a fresh installation needs dependencies, use your OS package manager while connected to the internet. Offline use works once dependencies are installed. If you have an older ZIP installation, prefer the .deb migration rather than mixing both.

## GitHub download succeeded but the checksum is missing

The CI artifact is a directory containing all build assets. Unzip/extract it if necessary and enter the directory where the actual .deb and matching SHA256SUMS file are located. If using the GitHub CLI, specify the exact artifact name with `gh run download RUN_ID -n ARTIFACT_NAME -D DIRECTORY`. The current release page provides separate persistent download assets, including a signed provenance record. Never skip a failed checksum.

## My cursor will not revert

1. Open Point Drop and select **Restore original** in Cursor roles or Settings. This also stops reactive.
2. If the editor cannot be opened, close all Point Drop editor windows, then run `pointdrop-restore` (.deb installations) or `sh restore.sh` (extracted ZIP).
3. Reopen applications that still show cached cursors.
4. If the original theme is unknown, open XFCE Mouse and Touchpad and select a normal theme you recognize. Do not select a generated Point Drop theme. Reopen Point Drop and restore again.

Do not manually delete active theme folders. Use **Clean unused Point Drop themes** in Settings after restoring. Some browsers or X11 applications load unnamed cursors and cannot be refreshed by the helper.

## Reactive only works in some windows

Choose a saved released cursor at 96 px or smaller, configure a held image or up to 128 frames, select the cursor roles, and click Start reactive. Stop restores original cursors; closing the editor intentionally does not. Test normal-size pointers first. Some applications use unnamed or cached cursors; changing roles may reload the cursor. Stop reactive before changing XFCE themes externally. Very brief clicks can be missed; Wayland is unsupported.

## Small cursors look pixelated

The large editor retains the higher-resolution source, but the actual cursor is a small raster. Crop closely to the subject, enable Small cursor detail if appropriate, and use the actual-size preview. A 24 px image cannot preserve the detail of a full photo.

## My collection, backups and uninstall

Previous saved cursors remain after updates and normal uninstall. The default local data directory is `~/.local/share/pointdrop` (or `$XDG_DATA_HOME/pointdrop`). Export portable backups before major upgrades, or copy that directory while Point Drop and reactive are stopped. Keep backups private. If saved metadata becomes unreadable, the application reports the problem rather than silently resetting the files. Do not delete the lock while the editor is running; close the existing window before reopening or performing maintenance.

If you still need help, use [GitHub Issues](https://github.com/sugarbear91/PointDrop/issues) with the app version, Linux distribution, desktop/session, reproduction steps and redacted diagnostic output. Do not upload personal cursor collections or vulnerability details.
