# Changelog

## 1.1.0 — Windows feature parity for Linux

- Manual hard-edge keep/remove polygon cutouts with a connected outline and explicit Apply; no AI, magic eraser or color tolerance.
- Deferred workspace divider resize avoids repeated expensive editor redraw.
- Reactive thumbnail queue, per-frame effective timing, bulk selection (including marquee), drag reorder, clear all and 12-step undo.
- Up to 128 held frames, continuous held loop, bounded GIF fit/first/cancel and all 16 Linux roles. Native grouped X11 aliases reduce duplication.
- Closing the editor keeps active cursors running; Stop and Restore original return to the original system theme.
- Scoped Pillow runtime hardening, virtual GTK/X11 acceptance tests, dependency inventory and GitHub-attested release builds.
- Keep existing cursor libraries and portable formats; older releases cannot read >32-frame sequences. Physical Mint acceptance remains separate.


## 1.0.0 — Linux release candidate

- Final user documentation, troubleshooting and architecture reference; documentation also ships with the Debian package.
- Manual, versioned draft-release workflow; publication remains a separate maintainer decision.
- Repository housekeeping and contributor guidance.
- No changes to the tested v0.9 editing, reactive, storage or portable-file behavior.

The maintainer reported successful v0.9 testing on the original Mint laptop. Independent clean-machine testing and signing remain outstanding; do not describe the candidate as a universally validated Linux release.

## 0.9.0 — Beta candidate
- One-command clean-source packaging, CI artifacts, SHA-256 and source commit BUILDINFO, desktop acceptance checklist.

## 0.8.0
- Single-writer profile locking, non-destructive saved-data validation, missing-image handling and bounded XFCE commands.
- Private GitHub prerelease with verified assets.

## 0.7.0
- Installation diagnostics, older Pillow compatibility, ZIP uninstall safety, release integrity and package lifecycle checks.

## 0.6.0
- Preview, thumbnail and native encoding optimizations; transaction rollback improvements.

## 0.5.2
- Portable import validation, metadata stripping, local profile privacy and compiler hardening.

## 0.5.1
- Mint-inspired GTK presentation, navigation, dark/light palettes and scrollable pages.

## 0.5.0
- Debian installer and distinct individual/set/animation file types.

## 0.4.1
- Original-theme restoration and obsolete-generated-theme cleanup.

## 0.4.0
- Shared reactive role selection, X11 cursor reload repair, editor divider, original icons and import integration.

## 0.3.1
- Reactive startup/release repair and explicit idle/held previews.

## 0.3.0
- Precision zoom/pan, right-click undo and experimental native X11 reactive engine.

## 0.2.1
- Adjustable eraser, outline editing, disk-backed undo, in-place editing and revision numbers; unreliable automatic color tools removed.

## 0.2.0
- High-resolution editing, small-cursor detail, manual background tools and optional early smart-selection experiment.

## 0.1.0
- Initial Linux cursor creator, library, role assignments, Xcursor export and portable backups.

For original source history, see the Git tags and ROADMAP.md.
