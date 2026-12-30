# Point Drop product requirements

## Product direction
Free, open source, personal use, offline-first. Linux Mint XFCE is the first target; Windows and macOS are separate native editions. Minimalist sidebar with a prominent drop area, dark default and optional light mode. No account needed. Keep network-dependent features optional.

## Requirements
- Import typical local images, clipboard screenshots and drag-and-drop.
- Crop, rotate, resize, edit transparency, manual outline and eraser background removal, enhancement; allow actual-size preview before building.
- Suggest a hotspot with a manual override.
- Support regular and large/comical pointer sizes with functional clicking.
- Create individual cursors and assign distinct custom images to multiple roles. Disable individual roles and restore original system theme.
- Save, rename, duplicate, delete, favorite without folder/category management (user preference).
- Export individual cursors and portable collection backups. Support offline USB transfer.
- Keep the existing small Quick Panel, without expanded widgets. Local editor shortcuts: Ctrl+scroll and right-click undo.
- Optional action-triggered animations; no full-theme management.
- No automatic background removal, AI, magic eraser or color tolerance in the current scope; enhancement remains offline.

## Release ladder
- 0.1: First working source build, static editing, role assignment, native Xcursor output, collection portability. Validate on user's Linux Mint desktop.
- 0.2: High-resolution editing, enhanced small-cursor rendering, conservative automatic color removal, color picker, manual outline cutout, optional OpenCV smart selection, master image preservation. Further live GUI feedback and persistent preferences planned.
- 0.2.1: Alpha feedback update; remove unreliable automated/color-based background tools, retain improved manual outline, adjustable ring-preview eraser, disk-backed session undo, in-place cursor editing and explicit Save as copy. No new dependencies.
- 0.3: Precision editing controls, GIF/frame-based held reactive normal cursor, experimental native lightweight X11 helper. Live GUI/system testing pending.
- 0.3.1: Fix reactive state restoration, explicit released/held selection and previews; simulated remapping regression tests. Live user verification pending.
- 0.4: Shared reactive role selection, X11 cursor notification repair, adjustable editor divider, original application and .pdrop icons, dedicated import zone and file association. Live verification pending.
- 0.4.1: Restore original theme safely, refresh cached named X11 cursors, uncheck deactivated roles, remove obsolete generated theme folders, and provide recovery CLI. Live verification pending.
- 0.5: Distinct .pdrop/.pdropset/.pdropanime portable file types, shared pair retained, no automatic reactive activation or new triggers. Dependency-aware amd64 .deb package plus existing ZIP; user-verification pending.
- 0.5.1: Mint-inspired native GTK appearance, dedicated app-local styling; no engine or package-format changes. Full visual verification pending.
- 0.5.2: Basic security hardening: validate and stage imports, strip embedded metadata, private data directory, compiler safeguards, inspect payloads for personal data. Track oversized cursor flicker as an X11 compatibility issue.
- 0.6.0: Coalesced preview refreshes, tiled checkerboard, bounded thumbnails, faster byte-identical Xcursor encoding, batched GIF import, and save-failure rollback. Target-device performance test pending.
- 0.7.0: Read-only installation diagnostics, Pillow 9.0 compatibility fallback, ZIP preflight and safe uninstall, Debian file integrity manifest, SHA-256 release hashes, isolated lifecycle checks. Real clean Mint desktop and APT dependency resolution remain required. Avoid new categories or independent pairs unless clearly justified. A public release URL and fully offline fresh-machine dependency installation still require distribution work.
- 0.9: Beta candidate with one-command release packaging, source-commit build information, CI candidate artifacts, and an explicit desktop acceptance checklist. Public beta remains pending clean-machine testing and maintainer approval.
- 1.0: Final Linux release candidate; user guide, support and architecture documentation, draft release workflow. User accepted v0.9 on the original Mint laptop. Historical release candidate, superseded by v1.1.0.
- 1.1: Windows parity with cutout modes, deferred divider, 128-frame reactive queue, all 16 Linux roles and signed provenance.
- Next: hands-on Mint acceptance and measured older-laptop performance; address named/unnamed X11 cursor compatibility where possible.
- Cross-platform: maintain separate native adapters; revisit macOS parity independently.
- Later: refine offline portable interchange; no network dependency planned.

- 0.8.0: Single-writer profile lock, non-destructive validation of saved metadata, missing-image handling and bounded XFCE calls. No new dependencies or portable format changes. Clean Mint desktop testing remains a release gate.
