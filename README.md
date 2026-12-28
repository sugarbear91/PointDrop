# Point Drop

**Turn any image into a custom mouse pointer.** Point Drop is a free, offline-first, open-source cursor editor for Linux Mint XFCE on X11 (64-bit).

![Point Drop icon](pointdrop/icons/pointdrop.png)

- Drag and drop, paste, or import an image; crop, outline, erase and preview.
- Set an accurate click point and choose a size from 16 to 256 px.
- Save and assign different images to system cursor roles.
- Optionally animate selected roles while the left mouse button is held (experimental X11 helper).
- Export and share cursor packages without an account or internet connection.

**Current development version:** v0.9.0 beta candidate. The existing [v0.8.0 prerelease](https://github.com/sugarbear91/PointDrop/releases/tag/v0.8.0) is available to authorized repository users. Windows 11 and macOS are planned, not supported today. Public beta remains pending clean-machine testing and maintainer approval. The application runs offline once its dependencies are installed.

[Roadmap](ROADMAP.md) · [Report a bug](https://github.com/sugarbear91/PointDrop/issues) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

## Install / update

### Dependency-aware Debian package (recommended)

Stop reactive and close the previous Point Drop window. Download the amd64 .deb to Downloads. From a terminal:

```sh
cd ~/Downloads
sudo apt install ./PointDrop-Linux-v0.9.0-amd64.deb && pointdrop
```

APT resolves missing dependencies from the configured Linux repositories; installation may require internet and administrator approval. The actual app runs as a normal user and requires no network after installation. On first launch the command migrates the old ZIP-generated launcher (retaining a backup) to avoid shadowing the new system package. It does not delete your collection or previous app files. The Debian package installs application files under /usr/lib/pointdrop; user data remains under the same XDG data location. This is not a self-contained offline installer for a fresh machine. The development package lifecycle was tested in an isolated dpkg root with dependency resolution bypassed only for that test; a real fresh Mint machine still needs validation.

To uninstall the system package, restore original cursors first (using the app or `pointdrop-restore`), close Point Drop, then run `sudo apt remove pointdrop`. Personal cursor data is retained. The standalone ZIP remains available without requiring administrator permissions when dependencies are already present. Do not mix the ZIP and Debian installations on the same account unless migrating; use the Debian package as the preferred distribution.

### Check the installation

```sh
pointdrop --version
pointdrop --doctor
```

The version and doctor commands do not change cursor settings, start the background helper, or create a personal library. The doctor checks Python, Pillow, GTK/Cairo, the native helper, XFCE settings command and the current X11 session. When run in a terminal outside a desktop session, the three session checks may fail even when installation is correct. Use `pointdrop --check-install` for component checks only. ZIP users can use `sh launch.sh --doctor` in the extracted or installed folder. Run the application and restoration commands as the normal desktop user, never with sudo.

For release integrity, download the matching SHA256SUMS text file alongside the desired installer and run `sha256sum --ignore-missing -c PointDrop-v0.9.0-SHA256SUMS.txt` from Downloads. A matching checksum detects corruption or mismatch with this manifest; it is not a digital signature or proof of publisher identity.

### ZIP / existing installation workflow

1. Close Point Drop. If an earlier v0.3 engine is running, stop it first.
2. Extract the ZIP, open the new PointDrop-0.9.0 folder in a terminal.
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
- Drag the horizontal divider to resize the workspace; editing controls below can scroll. The divider position is saved when closing the app.
- **Ctrl + scroll:** zoom into/out of the image around the pointer, from fit view up to 12×. The saved source and cursor dimensions do not change.
- **Middle mouse drag:** pan the enlarged view. **Fit view:** reset zoom and pan.
- **Right-click inside the editor:** undo the previous alteration. In an unfinished outline, undo the most recent point instead. Right-click is not a global hotkey.
- **Outline subject:** click successive points around the object; finish with Finish outline or double-click. Clear outline resets it.
- **Erase:** change the brush diameter (4–120 editor-screen pixels), hover to see its ring, then drag. Each stroke is one undoable edit.
- **Click point:** set the exact hotspot on the full-resolution image. Selecting a different hotspot is now undoable.
- **Crop, Rotate, Enhance, Trim:** existing tools. Output sizes remain 16–256 px.
- Undo uses disk-backed history; new imports, starting another cursor or closing the app clears the history. The size dropdown is still independent of Undo.

## Reactive cursor roles (experimental)
1. Create and save an idle cursor at 96 px or smaller.
2. Create and save one or more active-frame cursors, or prepare a GIF.
3. Open **Reactive** in the sidebar. Click **Choose roles** and check up to four roles; Normal is selected by default. Choose the idle cursor in **Released (0)**.
4. Choose the desired held image in **Held (1)** and click **Set held cursor**. This replaces any previous frame sequence. For optional multi-frame animation, use Add animation frame or Import GIF. Reorder or remove frames as needed.
5. Hold **Hold to preview** with the left mouse button to test; release to return to idle.
6. Click **Enable reactive pointer**. This assigns the selected idle image to each checked role, retains previously enabled static roles if a Point Drop theme is active, and starts one native helper. Selected roles share one released/held pair; independent pairs per role are future work. Changing checks requires re-enabling; previously assigned idle images remain as static cursors until changed in Cursor roles.
7. Hold left-click over desktop/application areas using a named normal cursor. Release returns to idle. Some applications may need reopening.
8. **Stop reactive** stops the helper and returns to the selected static idle cursor. **Restore original** in Cursor roles stops the helper and restores the original system cursor theme.

The helper uses XQueryPointer's left-button mask and XFixes named-cursor replacement. It does not grab input, synthesize clicks, read typed keys, use elevated privileges, run a Python background service, access the internet, or start automatically at login. Closing the editor leaves the opt-in helper running; reopen Point Drop to stop it. Do not change XFCE themes externally while the helper is active. If the helper crashes, reapply cursor roles or restore the original theme.

**Important limitations:** this is a first experimental system integration, not yet tested on the user's desktop. Named X11 cursor aliases must be available; some applications using custom/unnamed cursors may not react. Very brief clicks shorter than the 20 ms polling interval can be missed. The helper now monitors XFixes cursor-change notifications and repairs a newly loaded selected named cursor without waiting for another click, but this has only been verified with a simulated X11 browser-cache scenario. Unselected roles remain static. The active sequence repeats while held; a one-shot release animation and other mouse buttons are not implemented. Wayland is not supported. Other OS adapters are future work.

To keep resources bounded, active sequences have at most 32 frames at up to 96 px; standard non-reactive cursors still support 256 px. GIF timing is retained by default (bounded to 25–2000 ms) with an optional speed slider. All frames share the idle hotspot. A large GIF exceeding the frame cap is rejected rather than silently truncated. Export active animation writes a native looping Xcursor file; the click-trigger behavior requires the helper.

The current reactive sequence is saved locally. Use **Export package** in Reactive to save a portable .pdropanime animation, or **Import package** to load one. Loading an animation never enables it automatically; if replacing a configured sequence, the UI asks for confirmation, and the engine is stopped after a successful import. Imported images, metadata, frames, shared roles and speed are platform-neutral (no native X11 resource identifiers or absolute system paths). The native Xcursor export is separate.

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
- Imports validate archive names, entry counts, file sizes, manifests and PNG dimensions. Archive paths are never extracted to disk. Sets are staged privately on disk before committing and rolled back on ordinary write failure. Sets are limited to 100 MB (archive and uncompressed ZIP contents), 1001 entries, and 64 million decoded pixels; animations to 20 MB and 32 held frames. Oversized sets can be shared as individual cursors instead.
- Image imports and portable exports strip embedded image metadata such as camera GPS tags. The visible image and user-chosen cursor names remain part of a shared cursor package. Existing source photographs are not modified; old portable exports must be exported again to remove embedded metadata.
- Native helper built with stack protection, fortified library calls, PIE and full RELRO. Code inspection found no network client, telemetry, dynamic execution of package content, or automatic engine startup. This is not a full security audit; malicious image parser inputs, X11's shared session model, resource exhaustion, concurrent instances and dependency vulnerabilities remain possible. Keep distribution packages and system libraries updated. Do not run Point Drop as root.
- A public release still needs clean-machine testing, dependency advisory checks, and signed releases from a trusted distribution location.

## Performance and stability (v0.6.0)

- Full-resolution eraser strokes are unchanged. Only the small cursor preview is coalesced to at most 25 updates per second during a drag, with the final preview refreshed on release.
- The editor draws the checkerboard using one repeated tile. Library thumbnails are cached up to 128 entries (about 1.13 MiB of raw 48px RGBA pixels, plus overhead); revisions and file timestamps invalidate changed entries. Full-resolution masters are not retained in the thumbnail cache.
- Native Xcursor encoding uses Pillow's compiled premultiplied-alpha conversion with a compatibility fallback to the original Python loop. An exhaustive 256 × 256 test covering every channel/alpha pair verified identical bytes. A synthetic development-machine benchmark of 30 256px cursor conversions took about 0.99 seconds using the old pixel loop versus 0.014 seconds for the new full encoding path. This measures encoding only, not desktop cursor movement or whole-app speed. Target-machine latency, RAM and CPU savings are not yet measured.
- GIF imports commit all frames in one manifest write, reject sequences exceeding the existing 32-frame cap, and roll back on ordinary write failure. No-op reactive settings and cursor assignments avoid disk writes. Cursor creation/deletion, frame removal/reordering/clear and role assignments now better preserve the old state on normal save failures; this does not guarantee recovery from power loss or concurrent app instances.
- The 256px window-border flicker remains a known, unverified X11 compatibility issue. Normal cursor sizes, existing UI, storage formats, and helper behavior have not been intentionally changed.

## Distribution readiness (v0.7.0)

The target is 64-bit Linux Mint XFCE on X11. Python 3.9+, Pillow 9.0.1+, GTK 3/PyGObject/Cairo, glibc 2.34+ and X11 libraries are required. The LANCZOS resizing API now has a fallback for older Pillow releases (including Ubuntu 22.04's Pillow 9.0.1); the actual older OS is not available in development for live testing. No new runtime libraries are bundled or downloaded by the application. Wayland, non-XFCE system cursor integration, other CPU architectures and fresh-machine offline dependency installation are not yet supported release targets.

The Debian package includes a file-integrity manifest for `dpkg --verify pointdrop`. Release checksums are generated separately; releases are not yet digitally signed or hosted publicly. See docs/RELEASE-TESTING.md for the distribution test scope and remaining release gates.

## Profile safety (v0.8.0)

- Only one Point Drop editor per local collection may be running. Close it before using the restore command or ZIP uninstaller. If a portable file opens a second instance, use Import inside the existing editor instead.
- The operating system releases the lock on process exit, even after a crash. The empty editor.lock file stays on disk intentionally and must not be deleted while the app runs.
- Invalid saved library or reactive configuration metadata is reported, not silently reset. Missing thumbnails or animation images show an unavailable placeholder or empty preview. Back up the profile before attempting repairs; if corrupted configuration prevents restoration, select your original theme manually in XFCE Mouse and Touchpad.
- XFCE theme-setting commands time out after five seconds rather than wait indefinitely. The cursor engine and portable formats remain unchanged.
- Stop reactive and close older versions before upgrading; versions before 0.8 do not participate in locking. These safeguards are not a guarantee against filesystem damage or concurrent manual file changes.

## Release build (v0.9.0)

The single-command release build packages a clean, committed Git snapshot using `sh packaging/build-release.sh`. It builds the native helper, runs all tests and component diagnostics, creates the Debian package, ZIP, Git bundle and source-commit BUILDINFO, and verifies SHA-256 hashes. GitHub CI runs the same build and uploads candidate assets for authorized users; it does not automatically publish a release or change repository visibility. Untracked files are excluded, but review all tracked files before any public release. See the [desktop acceptance checklist](docs/BETA-TEST-CHECKLIST.md). No app behavior, portable format or runtime dependency change is included in this candidate.

## Tests and source
87 automated tests passed in development: existing regression suite, zoom/pan/brush coordinate model, GIF/sequence and frame limits, native Xcursor decode, native helper state logic, repeated press/release with simulated X11 resource remapping, held-frame replacement and rollback, role migration/selection/persistence, a simulated browser cursor reload and unselected text role, restoration recovery and failure handling, safe generated-theme cleanup, a simulated named-cursor refresh, portable animation round-trip/rollback and legacy file compatibility, GTK stylesheet parsing and both empty editor palettes, and process start/stop bookkeeping using a test helper. The GTK frontend imports successfully. A live X11 test display could not be started in the development environment, so actual named-cursor replacement, GUI zoom controls and helper runtime RAM/CPU usage still require testing on the user's laptop.

```sh
/usr/bin/python3 -m unittest discover -s tests -v
```

The .deb metadata and extracted payload were checked. Real graphical installation, visual layout on the target XFCE theme, desktop file associations, runtime behavior and CPU/RAM measurements still require testing on the target machine. The development sandbox could not open a graphical display, so the complete GTK windows were not visually rendered here.

Source: pointdrop/appearance.py (GTK presentation), pointdrop/portable.py (cross-platform file exchange), pointdrop/app.py (GTK), core.py (static engine/library), viewport.py (geometry), reactive.py (sequence and process lifecycle), native/reactive.c (small native C helper). MIT license.
