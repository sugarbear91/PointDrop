# Point Drop 0.2.0 — Linux Mint XFCE development release

Drop it. Customize it. Point with it.

Point Drop is a free, offline-first desktop cursor creator. This is the second development release, not a fully validated production release. The cursor engine has been tested with Linux's real libXcursor decoder; the visual interface imports successfully but has not been exercised in a live graphical XFCE session.

## Run on Linux Mint XFCE

1. Extract this ZIP into a folder.
2. Open that folder in the file manager and choose **Open in Terminal**.
3. Run:

   ```sh
   sh install.sh
   ```

   If the installer reports missing components, install them once while connected:

   ```sh
   sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-pil xfconf
   sh install.sh
   ```

4. Open **Point Drop** from the applications menu. Alternatively, launch directly from the extracted directory with `sh launch.sh`.

The application itself makes no network connections. The optional initial dependency installation may need internet access unless the packages already exist locally. The source folder can be copied to another compatible computer; that computer needs the same dependencies.

## Use it

- Drag a local image file onto the large editor, browse for a file, or paste an image from the clipboard.
- Pick a size (16–256 px). The editor displays the master image, not a magnified 24-pixel cursor. The actual-size preview shows what a small cursor looks like. Click point maps your click to the real cursor pixel grid. Small cursor detail (enabled by default) applies mild sharpening after high-quality resampling.
- Rotate, undo, crop, erase, or remove backgrounds using the tools below. Trim removes transparent margins so the subject fills more of the cursor.
- Preview the cursor at the selected pixel size. Save it to My cursors or export the raw native Xcursor file.
- In My cursors, favorite, rename, duplicate, delete, re-edit as a new cursor, or export individual cursors.
- In Cursor roles, pick a saved cursor for each role, check the roles you want active, and press Apply checked roles. Unchecked roles inherit the original theme. Restore original reverts Point Drop's theme change.
- A small floating Quick Panel opens Cursor roles and restores the original cursor settings.
- Export collection writes a .pdrop ZIP-based package. Transfer it over USB or email as an ordinary file and use Import package on the destination. Imports merge copies and only fill empty role assignments.

## Limitations and safeguards

- Static images only in this release; GIF import reads the first frame. Animation is scheduled.
- Background removal is not a semantic AI model. Automatic removal is conservative and may decline mixed backgrounds. Use a manual outline or optional OpenCV smart selection for photos.
- Large cursors up to 256 px can be generated; X11/compositor/hardware restrictions may affect apparent size or cause clipping at screen edges. The hotspot always remains a point within the generated image.
- XFCE X11 is the initial target. Cursor theme changes may not refresh every open application until it is reopened or the desktop session restarts. Other desktops and Wayland have not been tested.
- No changes to system files, no administrator privileges for cursor application, no network or sign-in. Theme files are placed under ~/.icons. Point Drop keeps the original theme name to allow restoring it. Older generated themes are retained for recovery; automatic cleanup is planned.
- The floating quick panel is a basic window, not a persistent desktop widget or tray app yet.
- Only a subset of common cursor aliases is covered. Applications can override system cursor settings.
- The actual Mint version and X11/Wayland environment still need confirmation. Do not treat this as a final production package.

If the cursor does not revert, use XFCE Settings → Mouse and Touchpad → Theme, and select your preferred original theme.

## Learning the code

| File | Purpose |
| --- | --- |
| pointdrop/core.py | Image transforms, Xcursor binary format, role aliases, theme integration, local JSON and portable packages |
| pointdrop/app.py | GTK 3 desktop interface and user interaction |
| tests/test_core.py | Native format decoding, image transformations, package round trip, role isolation and restore tests |
| install.sh | Installs a user-level app launcher |
| launch.sh | Runs the app |
| ROADMAP.md | Agreed product scope and planned versions |

This release uses GTK 3 instead of the earlier proposed Qt framework because GTK is natively available on Mint XFCE and allows drag-and-drop without an extra Python dependency. The engine is independent of GTK so another UI or OS adapter can be added later. The collection uses a local JSON manifest rather than SQLite for now, avoiding unnecessary complexity in a small app.

Run the included tests from the extracted folder:

```sh
/usr/bin/python3 -m unittest discover -s tests -v
```

13 tests passed during development, including native Xcursor decoding. The optional OpenCV test was skipped because OpenCV was not available. The GTK frontend imports successfully, and the original GTK reserved-field startup fix is included; live GUI testing is still needed.

## Background tools in v0.2

**Remove background** automatically detects a dominant, consistent edge color. It refuses to delete many complex backgrounds rather than risk erasing the subject.

**Pick background**: select this tool and click a background color on the full-resolution image. Adjust Tolerance; by default only the connected region is erased. Enable All matching colors only for solid screens or graphics: it can also erase a similarly colored subject.

**Outline subject**: click successive points around the cat, person or object, then press Finish outline. The software keeps the polygon, softly feathers the edge, and trims transparent margins. This works entirely offline and is the most controlled option for detailed photos.

**Smart select**: optional offline OpenCV GrabCut. Install once with `sudo apt install python3-opencv` (may require internet for package installation). Select Smart select and drag a box around the subject leaving some background outside the box. It may still need manual correction; the optional engine was not available in our test environment.

**Undo** reverses any destructive edit. Reload the original photo if a cursor was previously saved at a small size using v0.1; missing source detail cannot be recovered from it. New saves keep the high-resolution edited master for re-editing; exports include it.

### Updating
Close your old Point Drop window. Extract this release into its own folder and run `sh install.sh` then `sh launch.sh`. Existing local cursors and assignments are kept in the same data directory. Your previous original application folder remains unchanged. No extra dependency is required for the standard editor, color picking or outline selection.
