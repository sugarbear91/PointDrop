# Point Drop — user guide

Detailed offline reference for the Linux edition. The application version is 1.1.0.

## Install / update

### Dependency-aware Debian package (recommended)

Stop reactive and close the previous Point Drop window. Download the amd64 .deb to Downloads. From a terminal:

```sh
cd ~/Downloads
sudo apt install ./PointDrop-Linux-v1.1.0-amd64.deb && pointdrop
```

APT resolves missing dependencies from the configured Linux repositories; installation may require internet and administrator approval. The actual app runs as a normal user and requires no network after installation. On first launch the command migrates the old ZIP-generated launcher (retaining a backup) to avoid shadowing the new system package. It does not delete your collection or previous app files. The Debian package installs application files under /usr/lib/pointdrop; user data remains under the same XDG data location. This is not a self-contained offline installer for a fresh machine. The development package lifecycle was tested in an isolated dpkg root with dependency resolution bypassed only for that test; a real fresh Mint machine still needs validation.

To uninstall the system package, restore original cursors first (using the app or `pointdrop-restore`), close Point Drop, then run `sudo apt remove pointdrop`. Personal cursor data is retained. The standalone ZIP remains available without requiring administrator permissions when dependencies are already present. Do not mix the ZIP and Debian installations on the same account unless migrating; use the Debian package as the preferred distribution.

### Check the installation

```sh
pointdrop --version
pointdrop --doctor
```

The version and doctor commands do not change cursor settings, start the background helper, or create a personal library. The doctor checks Python, Pillow, GTK/Cairo, the native helper, XFCE settings command and the current X11 session. When run in a terminal outside a desktop session, the three session checks may fail even when installation is correct. Use `pointdrop --check-install` for component checks only. ZIP users can use `sh launch.sh --doctor` in the extracted or installed folder. Run the application and restoration commands as the normal desktop user, never with sudo.

For release integrity, download the matching SHA256SUMS text file alongside the desired installer and run `sha256sum --ignore-missing -c PointDrop-v1.1.0-SHA256SUMS.txt` from Downloads. A matching checksum detects corruption or mismatch with this manifest; it is not a digital signature or proof of publisher identity.

### ZIP / existing installation workflow

1. Close Point Drop. Stop any active reactive engine first.
2. Extract the ZIP, open the new PointDrop-1.1.0 folder in a terminal.
3. Run:

```sh
sh install.sh && sh launch.sh
```

This updates the launcher while preserving the previous collection and role assignments. If v0.2.1 worked, normal static editing requires no new dependencies. The release includes an x86-64 native helper requiring glibc 2.34+ and X11 runtime libraries (libX11, libXfixes, libXcursor), normally present on Mint XFCE. It runs only when enabled.

If installing for the first time and dependencies are missing:

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-pil xfconf libx11-6 libxfixes3 libxcursor1
sh install.sh
```

Initial dependency installation may require internet. Point Drop itself is offline. If the helper is not executable or needs to be rebuilt for a compatible architecture with GCC installed, run `sh native/build.sh`, then reinstall. The ZIP installer preflights the native helper and Python libraries before copying application files. The app advertises its three file types but no longer forces a change to an existing default application; choose Point Drop in the file manager's Open With menu if needed.

To remove the ZIP installation, stop reactive, restore original cursors, and close Point Drop. Then run:

```sh
sh "${XDG_DATA_HOME:-$HOME/.local/share}/pointdrop-app/launch.sh" --uninstall-user
```

This removes known application files and matching desktop integration only, retaining the personal library, other files, and customized launchers. If a custom launcher remains, remove it manually in the desktop menu. Old default file associations may need changing through the file manager. The command refuses removal while the library or engine records active cursors. It does not remove a system Debian package.

## Recover the original cursor

Choose **Restore original** in Cursor roles or Settings. The engine is stopped, XFCE is switched to the recovered original theme, and the helper attempts a one-shot refresh of cached named cursors. The restore action keeps role assignments saved but unchecks their activation boxes. If the record is stale or missing, Point Drop attempts recovery from the generated theme's inheritance or saved last-original setting. It does not guess an unknown original.

If the interface cannot be used, close Point Drop, open a terminal in this release folder and run:

```sh
sh restore.sh
```

If Point Drop cannot identify your original theme, choose a normal theme using XFCE Mouse and Touchpad and run the recovery again. Unnamed/custom cursors in some apps may still need the application or desktop session restarted.

Point Drop now removes obsolete generated theme folders after successfully verifying the current XFCE theme. Settings also has **Clean unused Point Drop themes**. Cleanup only examines inactive folders matching Point Drop's historical generated format in ~/.icons; other manually installed themes, folders with extra files, and the saved cursor library are not removed.

## Precision editing

- Import an image using Browse, Paste image, or drag and drop. New cursor starts a fresh edit.
- Drag the horizontal divider to resize the workspace; a guide follows the pointer, and the workspace resizes on release to avoid redraw lag. Editing controls below can scroll. The divider position is saved when closing the app.
- **Ctrl + scroll:** zoom into/out of the image around the pointer, from fit view up to 12×. The saved source and cursor dimensions do not change.
- **Middle mouse drag:** pan the enlarged view. **Fit view:** reset zoom and pan.
- **Right-click inside the editor:** undo the previous alteration. In an unfinished outline, undo the most recent point instead. Right-click is not a global hotkey.
- **Cut out to keep / Cut out to remove:** click successive points. A connecting line follows the cursor; the closing edge is shown as a dashed guide. Click Apply (at least three points) to keep the inside or delete the inside. Clear points resets it; right-click undoes one point. Edges remain hard and jagged; no AI, magic eraser or color tolerance.
- **Erase:** change the brush diameter (4–120 editor-screen pixels), hover to see its ring, then drag. Each stroke is one undoable edit.
- **Click point:** set the exact hotspot on the full-resolution image. Selecting a different hotspot is now undoable.
- **Crop, Rotate, Enhance, Trim:** existing tools. Output sizes remain 16–256 px.
- Undo uses disk-backed history; new imports, starting another cursor or closing the app clears the history. The size dropdown is still independent of Undo.

## Reactive cursor roles
1. Create and save a released (idle) cursor at 96 px or smaller.
2. Open **Reactive** and choose the released cursor. Select a saved cursor and **Use only** to replace the held sequence, or **Append** to add it. Use **Images…** to add multiple static files, or **GIF…** for animated imports.
3. Each thumbnail shows the frame and effective timing. Click to select; Ctrl-click toggles, Shift-click selects a range, drag empty thumbnail space to marquee-select, Ctrl+A selects all. Drag the grip to reorder selected frames, or use Earlier/Later. Delete removes selected frames; Clear all empties the queue. Undo restores up to 12 recent reactive edits.
4. Use **Timing…** to set selected frames, **All timing…** for the whole queue, and Speed % for playback. Delays are bounded to 25–2000 ms; no fades. Playback continuously loops while left-click is held.
5. The queue supports 128 held frames, each at up to 96 px. If a GIF exceeds the cap or remaining queue capacity, choose Fit (sample evenly and preserve grouped timing where possible), Keep first, or Cancel. Imports are bounded to 50 MB, 1024 GIF source frames and 120 million decoded source pixels; excessive inputs are declined. Normal static cursors support up to 256 px.
6. Open **Reactive roles**; any or all 16 Linux roles may share the same sequence. Select all/Deselect all are shortcuts. Click **Start reactive**. Live cursor changes are applied once the engine is enabled; no auto-enable on import or login.
7. Hold left-click over named desktop/application cursors; release returns to the released frame. Closing Point Drop leaves the opt-in helper running. Reopen Point Drop and click **Stop** to return to the original system cursor theme; saved assignments and artwork remain. **Restore original** in Cursor roles also stops reactive.

The helper uses XQueryPointer and XFixes, grouping aliases by logical role and allowing Xcursor to animate the frame loop. It does not grab input, synthesize clicks, read typed keys, use elevated privileges, run a Python background service or access the internet. Brief clicks may be missed during 20 ms polling. Applications with unnamed/custom or cached cursors may not react; reopen such applications if necessary. Stop reactive before changing XFCE themes externally. Wayland is unsupported. Virtual X11 and GTK tests are distinct from physical Mint desktop testing.

Use **Export animation** or **Import…** for .pdropanime packages. Loading never enables automatically. The current sequence is saved locally. Older versions with a 32-frame cap cannot import longer sequences. Windows does not support Linux-only cursor role names; use common roles when transferring. Export native creates a looping Xcursor file; click-triggered use requires the helper.

## Cursor management
- Save cursor creates a new item, Save changes updates the same item and preserves role assignments, Save as copy deliberately creates a distinct copy. Reapply checked roles after ordinary edits.
- My cursors displays revisions and sizes. Drop a local Point Drop package on the import zone or use Browse packages. The installer registers all three file associations and reuses the Point Drop document icon. Existing desktop caches may need refreshing. None of the imports auto-activate a cursor.
- **.pdrop:** an individual editable cursor; legacy .pdrop collections remain supported.
- **.pdropset:** a collection of editable cursors and role assignments (import fills empty roles only).
- **.pdropanime:** a released cursor, held-frame sequence, shared reactive roles and timing. Loading replaces the current editable sequence only after confirmation when applicable; existing saved cursor items are retained. The user manually activates it.
- Complete theme management and expanded widgets are not planned; existing simple quick panel remains unchanged.

## Security and privacy (v0.5.2)

- New installations on a fresh user account start with an empty library and no configured reactive frames. Upgrades keep that account's existing collection. Neither release package contains personal cursor images, saved role assignments, or reactive projects.
- The library is stored in `$XDG_DATA_HOME/pointdrop` (normally `~/.local/share/pointdrop`). The directory must be owned by the user and not a symbolic link; Point Drop sets its access mode to 0700. JSON updates use private temporary files and atomic replacement.
- Imports validate archive names, entry counts, file sizes, manifests and PNG dimensions. Archive paths are never extracted to disk. Sets are staged privately on disk before committing and rolled back on ordinary write failure. Sets are limited to 100 MB (archive and uncompressed ZIP contents), 1001 entries, and 64 million decoded pixels; animations to the validated archive limit and 128 held frames. Oversized sets can be shared as individual cursors instead.
- Image imports and portable exports strip embedded image metadata such as camera GPS tags. The visible image and user-chosen cursor names remain part of a shared cursor package. Existing source photographs are not modified; old portable exports must be exported again to remove embedded metadata.
- Native helper built with stack protection, fortified library calls, PIE and full RELRO. Code inspection found no network client, telemetry, dynamic execution of package content, or automatic engine startup. This is not a full security audit; malicious image parser inputs, X11's shared session model, resource exhaustion, concurrent instances and dependency vulnerabilities remain possible. Keep distribution packages and system libraries updated. Do not run Point Drop as root.
- Official builds have signed GitHub provenance; keep distro dependencies patched. The app disables unused Pillow integer arithmetic inside its own process for GHSA-rr9w-vmjp-9cg9 without replacing any system files. The SECURITY.json build inventory is not a full CVE audit. Physical clean-machine testing remains pending.

## Performance and stability (v0.6.0)

- Full-resolution eraser strokes are unchanged. Only the small cursor preview is coalesced to at most 25 updates per second during a drag, with the final preview refreshed on release.
- The editor draws the checkerboard using one repeated tile. Library thumbnails are cached up to 128 entries (about 1.13 MiB of raw 48px RGBA pixels, plus overhead); revisions and file timestamps invalidate changed entries. Full-resolution masters are not retained in the thumbnail cache.
- Native Xcursor encoding uses Pillow's compiled premultiplied-alpha conversion with a compatibility fallback to the original Python loop. An exhaustive 256 × 256 test covering every channel/alpha pair verified identical bytes. A synthetic development-machine benchmark of 30 256px cursor conversions took about 0.99 seconds using the old pixel loop versus 0.014 seconds for the new full encoding path. This measures encoding only, not desktop cursor movement or whole-app speed. Target-machine latency, RAM and CPU savings are not yet measured.
- GIF imports commit selected or fitted frames in one manifest write, and roll back on ordinary write failure. No-op reactive settings and cursor assignments avoid disk writes. Cursor creation/deletion, frame removal/reordering/clear and role assignments now better preserve the old state on normal save failures; this does not guarantee recovery from power loss or concurrent app instances.
- The 256px window-border flicker remains a known, unverified X11 compatibility issue. Normal cursor sizes, existing UI, storage formats, and helper behavior have not been intentionally changed.

## Distribution readiness (v0.7.0)

The target is 64-bit Linux Mint XFCE on X11. Python 3.9+, Pillow 9.0.1+, GTK 3/PyGObject/Cairo, glibc 2.34+ and X11 libraries are required. The LANCZOS resizing API now has a fallback for older Pillow releases (including Ubuntu 22.04's Pillow 9.0.1); the actual older OS is not available in development for live testing. No new runtime libraries are bundled or downloaded by the application. Wayland, non-XFCE system cursor integration, other CPU architectures and fresh-machine offline dependency installation are not yet supported release targets.

The Debian package includes a file-integrity manifest for `dpkg --verify pointdrop`. Release checksums are generated separately; releases are not yet digitally signed or hosted publicly. See RELEASE-TESTING.md for the distribution test scope and remaining release gates.

## Profile safety (v0.8.0)

- Only one Point Drop editor per local collection may be running. Close it before using the restore command or ZIP uninstaller. If a portable file opens a second instance, use Import inside the existing editor instead.
- The operating system releases the lock on process exit, even after a crash. The empty editor.lock file stays on disk intentionally and must not be deleted while the app runs.
- Invalid saved library or reactive configuration metadata is reported, not silently reset. Missing thumbnails or animation images show an unavailable placeholder or empty preview. Back up the profile before attempting repairs; if corrupted configuration prevents restoration, select your original theme manually in XFCE Mouse and Touchpad.
- XFCE theme-setting commands time out after five seconds rather than wait indefinitely. The cursor engine and portable formats remain unchanged.
- Stop reactive and close older versions before upgrading; versions before 0.8 do not participate in locking. These safeguards are not a guarantee against filesystem damage or concurrent manual file changes.

## Release build (v0.9.0)

The single-command release build packages a clean, committed Git snapshot using `sh packaging/build-release.sh`. It builds the native helper, runs all tests and component diagnostics, creates the Debian package, ZIP, Git bundle and source-commit BUILDINFO, and verifies SHA-256 hashes. GitHub CI runs the same build and uploads candidate assets for authorized users; it does not automatically publish a release or change repository visibility. Untracked files are excluded, but review all tracked files before any public release. See the [desktop acceptance checklist](BETA-TEST-CHECKLIST.md). No app behavior, portable format or runtime dependency change is included in this candidate.

## Tests and source
87 automated tests passed in development: existing regression suite, zoom/pan/brush coordinate model, GIF/sequence and frame limits, native Xcursor decode, native helper state logic, repeated press/release with simulated X11 resource remapping, held-frame replacement and rollback, role migration/selection/persistence, a simulated browser cursor reload and unselected text role, restoration recovery and failure handling, safe generated-theme cleanup, a simulated named-cursor refresh, portable animation round-trip/rollback and legacy file compatibility, GTK stylesheet parsing and both empty editor palettes, and process start/stop bookkeeping using a test helper. The GTK frontend imports successfully. A live X11 test display could not be started in the development environment, so independent graphical testing and measured helper RAM/CPU usage remain outstanding.

```sh
/usr/bin/python3 -m unittest discover -s tests -v
```

The .deb metadata and extracted payload were checked. Real graphical installation, visual layout on the target XFCE theme, desktop file associations, runtime behavior and CPU/RAM measurements still require testing on the target machine. The development sandbox could not open a graphical display, so the complete GTK windows were not visually rendered here.

Source: pointdrop/appearance.py (GTK presentation), pointdrop/portable.py (cross-platform file exchange), pointdrop/app.py (GTK), core.py (static engine/library), viewport.py (geometry), reactive.py (sequence and process lifecycle), native/reactive.c (small native C helper). MIT license.
