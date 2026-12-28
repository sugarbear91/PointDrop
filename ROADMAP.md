# Point Drop product requirements

## Product direction
Free, open source, personal use, offline-first. Linux Mint XFCE is the first target; Windows and macOS will follow. Minimalist sidebar with a prominent drop area, dark default and optional light mode. No account needed. Keep network-dependent features optional.

## Requirements
- Import typical local images, clipboard screenshots and drag-and-drop.
- Crop, rotate, resize, edit transparency, manual and automatic background removal, enhancement; allow actual-size preview before building.
- Suggest a hotspot with a manual override.
- Support regular and large/comical pointer sizes with functional clicking.
- Create individual cursors and assign distinct custom images to multiple roles. Disable individual roles and restore original system theme.
- Save, rename, duplicate, delete, favorite and eventually categorize collections.
- Export one cursor, full themes and portable collection backups. Support offline USB transfer.
- Small floating desktop controls; no keyboard shortcuts.
- Optional animations and later automatic matching-theme suggestions.
- Optional AI-based removal and enhancement if justified; no need to use AI for simple processing.

## Release ladder
- 0.1: First working source build, static editing, role assignment, native Xcursor output, collection portability. Validate on user's Linux Mint desktop.
- 0.2: High-resolution editing, enhanced small-cursor rendering, conservative automatic color removal, color picker, manual outline cutout, optional OpenCV smart selection, master image preservation. Further live GUI feedback and persistent preferences planned.
- 0.2.1: Alpha feedback update; remove unreliable automated/color-based background tools, retain improved manual outline, adjustable ring-preview eraser, disk-backed session undo, in-place cursor editing and explicit Save as copy. No new dependencies.
- 0.3: Full theme export and import, broader role/alias coverage, animated GIF cursor support.
- 0.4: Collection categories, improved floating quick switcher, package cleanup and robust update workflow.
- 0.5: Portable Linux deployment including dependencies; optional enhanced background removal.
- 1.0: Tested Linux stable release and distribution packages.
- 2.0: Windows adapter and cursor formats; preserve portable collection.
- 3.0: Investigate macOS cursor modification restrictions, then implement supported features.
- Later: optional cross-device syncing, independent of the local application.
