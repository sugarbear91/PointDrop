## Point Drop for Linux Mint XFCE x64 — v1.1.0

This release brings the Windows editor and reactive workflow to the native Linux edition. **Download the .deb** (recommended), or use the ZIP with installed dependencies. Stop reactive and restore original cursors before upgrading. Existing saved artwork stays local.

### What's new
- Cut out to keep or cut out to remove: connected click-by-click polygon, explicit Apply, hard edges. Manual eraser and existing editing tools remain; no AI, magic eraser, or adjustable color tolerance.
- Drag the workspace divider smoothly; resize is deferred until release.
- Reactive thumbnails with effective per-frame delay, multi-selection and marquee, drag reorder, bulk timing/delete, Clear all, Undo.
- Continuous held animation with up to 128 frames at 96 px; bounded GIF fitting or keep-first/cancel options; all 16 Linux roles share the selected sequence.
- Active static/reactive cursors remain after closing the editor; Stop/Restore original restores the original theme.
- Offline after installation, no account, no network service, no personal cursor files bundled.

### Checks and limits
Automated unit, virtual GTK/X11 and package checks pass before assets are published. Physical clean-machine Mint acceptance remains pending. Linux Mint XFCE X11/amd64 is the target; Wayland and unnamed application-specific cursors are not supported. APT may need internet to fetch distro dependencies during installation. Old versions cannot import sequences over 32 frames; use common platform roles when sharing with Windows.

Verify the SHA-256 manifest and GitHub build provenance (see [release procedure](https://github.com/sugarbear91/PointDrop/blob/v1.1.0/docs/RELEASING.md)). BUILDINFO specifies the source commit; SECURITY.json records direct build-host dependencies and a scoped Pillow mitigation, not a full security audit. No embedded Debian signature. Keep distro packages patched.

[User guide](https://github.com/sugarbear91/PointDrop/blob/v1.1.0/docs/USER-GUIDE.md) · [Changelog](https://github.com/sugarbear91/PointDrop/blob/v1.1.0/CHANGELOG.md) · [Archive / older release](https://github.com/sugarbear91/PointDrop/releases/tag/v1.0.0)
