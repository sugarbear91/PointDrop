# Architecture and platform boundaries

Point Drop intentionally keeps the GUI, image processing, native system-cursor integration and portable data formats separate.

| Component | Purpose |
| --- | --- |
| `pointdrop/app.py`, `appearance.py` | GTK 3 desktop interface and presentation (including deferred divider and thumbnail grid) |
| `pointdrop/viewport.py` | Editor geometry and coordinate mapping |
| `pointdrop/core.py` | Pillow image operations, local cursor library, Xcursor encoding and XFCE theme integration |
| `pointdrop/profile.py` | Private local profile and Linux kernel-managed single-writer lock |
| `pointdrop/portable.py` | Validated portable cursor/set/animation files |
| `pointdrop/reactive.py` | Reactive project state, bounded GIF fitting, transactional edits, 128-frame limit and helper lifecycle |
| `native/reactive.c` | Lightweight X11/XFixes process for optional action-triggered changes; one animation per logical role and shared aliases |
| `pointdrop/cli.py`, `recover.py` | Diagnostics and cursor restoration |
| `packaging/` | Debian and ZIP packaging, candidate builds and lifecycle tests |
| `tests/` | Python regression suite, simulated X11 helper tests and isolated actual GTK/Xvfb tests |

## Data flow

Image import → high-resolution editable RGBA source → crop/erase/keep-or-remove polygon/rotate → small output image and hotspot → local collection → static Xcursor theme or optional reactive helper. Portable export contains editable imagery and relevant metadata, not platform-specific X11 resource identifiers. Image processing and persistence are offline.

The original theme is tracked before activation. Restore stops reactive, switches back to the original known theme and cleans obsolete generated themes when safe. Linux-specific XFCE and X11 code must be replaced, not simply recompiled, for Windows or macOS integration.

## Platform strategy

Reuse tested Python image processing, geometry and portable models where practical. Define native adapters for cursor installation, role mapping, restoration and action-triggered behavior only after evaluating each operating system's permitted APIs and restrictions. Test on real target desktops. GTK is the current Linux presentation layer; Windows and macOS interfaces and installers live in separate repositories.

No account, cloud synchronization, auto-updater, GUI service or expanded widget is planned for the current Linux edition. Dependencies and privileged operations should remain minimal. The native helper starts only when manually activated and does not receive keyboard input.
