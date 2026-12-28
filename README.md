# Point Drop 0.2.1 — Linux Mint XFCE development release

Drop it. Customize it. Point with it.

Point Drop is an offline-first, free and open-source desktop cursor creator. This update addresses the v0.2 alpha tester's feedback: background removal is now deliberately manual, undo is no longer limited to eight edits, and editing a saved cursor no longer creates a duplicate.

## Install / update

1. Close Point Drop.
2. Extract the ZIP, then open the new PointDrop-0.2.1 folder in a terminal.
3. Run:

```sh
sh install.sh && sh launch.sh
```

This updates the application launcher while keeping your existing cursor collection, favorites and role assignments in the same data directory. No extra dependencies are needed if v0.2 already ran. OpenCV is no longer used.

If installing for the first time and dependencies are missing:

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-pil xfconf
sh install.sh
```

The dependency installation may require internet once. The application itself does not connect to the internet.

## Create and edit

- Import an image using Browse, Paste image, or drag and drop. These actions begin a new cursor, as does New cursor.
- Choose an output size, 16–256 px; the large editor retains high resolution. Small cursor detail applies mild sharpening if enabled.
- **Click point:** select the hotspot. **Crop:** drag a rectangle. **Rotate/Enhance:** optional image changes.
- **Outline subject:** click successive points around the object. The green line and dotted guide show the selection. Finish outline, right-click, or double-click to complete the polygon (at least three points). Undo removes the most recent unfinished point; Clear outline resets it. The cutout retains the subject with a slightly feathered edge and trims the transparent margin.
- **Erase:** use the brush diameter slider (4–120 editor-screen pixels), and hover over the picture to see the brush's black-and-white ring. Drag to erase; each stroke is one undoable edit.
- **Trim:** remove remaining transparent margins.
- **Undo:** restores image edits using disk-backed snapshots. The undo button displays the available count. There is no fixed eight-edit limit. The current edit session still requires available disk space; importing, starting another cursor, or closing Point Drop clears its undo history. Undo does not independently step through hotspot or cursor size changes.

Automatic background removal, color matching, tolerance controls and Smart select were removed following alpha testing. They created inconsistent results on mixed photographs. The outline and eraser are deterministic and work offline.

## Saving and updating

- **Save cursor** stores a new image. Point Drop keeps the high-resolution edited master as well as the actual cursor raster.
- In My cursors, click Edit. The heading identifies the current saved cursor and revision. **Save changes** updates the same item, preserves its favorite flag and role assignments, and increments the revision number.
- **Save as copy** deliberately adds a separate item with a distinct name. Duplicate names receive a number. The library displays the cursor size and revision.
- Existing cursor themes are not automatically regenerated after a save. If the edited cursor is currently assigned, return to Cursor roles and apply the checked roles again.
- Export collection and Import package transfer images, masters and role assignments with a .pdrop ZIP-based package. Export Xcursor writes a raw native Linux cursor file.
- A v0.1 cursor saved without a high-resolution master cannot regain its original lost detail; import the original image instead.

## Limitations

- Static images only; GIF import reads the first frame.
- The 24 × 24 cursor has only 576 output pixels, even though its editor can be high-resolution.
- Linux Mint XFCE X11 is the target. Large cursor sizes can be limited by display hardware. Some applications need to be reopened or the desktop session restarted to see theme changes.
- The floating quick panel is a small basic window.
- Undo is for the current editing session. Normal exit removes temporary snapshots; unexpected crashes can leave temporary cache directories.
- Alpha status: 16 automated tests passed, including 50-step undo, round eraser strokes, cursor update identity, rollback, native Xcursor decoding, backups, roles, hotspot and outline. The GUI imports successfully but has not been tested in a live desktop session in this environment. Verify the new brush ring and outline interactions on your laptop.

## Code map

- pointdrop/app.py — GTK 3 desktop application
- pointdrop/core.py — image processing, undo storage, cursor library, encoder, XFCE integration
- tests/test_core.py — automated tests
- install.sh / launch.sh — user-level installation and startup

Run the tests with:

```sh
/usr/bin/python3 -m unittest discover -s tests -v
```

MIT license.
