# Point Drop Linux — desktop acceptance checklist

Target: Linux Mint XFCE on X11, 64-bit. The maintainer reported v0.9 worked on the original Mint laptop; individual checks below are not independently recorded. Complete these on a clean machine or VM for 1.0. Keep the GitHub repository private until publication is approved.

## Record the machine

- Mint version, XFCE version, X11/Wayland, CPU architecture and installed RAM:
- Point Drop version and build commit (see BUILDINFO):
- Tester and test date (optional):
- Overall result (Pass / Fail / Pending):

## A. Clean installation (separate Mint user, preferably a fresh Mint VM or computer)

- [ ] Verify the downloaded SHA-256 manifest.
- [ ] Install the .deb with normal APT dependency resolution; never use force-depends.
- [ ] Launch as a normal user from the applications menu.
- [ ] Run `pointdrop --version` and `pointdrop --doctor` in the desktop session.
- [ ] Confirm My cursors is initially empty, with no reactive configuration or custom roles.
- [ ] Close and reopen without an internet connection once dependencies are installed.

## B. Editing and normal cursor behavior

- [ ] Drag/drop and paste a non-personal test image; crop, rotate, zoom, erase and outline.
- [ ] Right-click undo and more than 20 edits; verify brush preview matches erasing.
- [ ] Verify 16/24/32/48/96 px previews and accurate hotspot clicks near screen edges.
- [ ] Save and re-edit in place, then Save as copy; verify revisions and assignments.
- [ ] Confirm 256 px cursor behavior and record any border flicker.
- [ ] Assign Normal and Text roles; disable one and restore original theme.

## C. Reactive behavior and portability

- [ ] Set released and held images, manually enable selected roles, test click/release.
- [ ] Test over browser hyperlinks, text fields, window borders and offline applications.
- [ ] Stop reactive and restore original; verify a restart does not start reactive automatically.
- [ ] Export and import .pdrop, .pdropset, and .pdropanime; verify imports never activate automatically.
- [ ] Try opening a second instance; close first and reopen.

## D. Upgrade, uninstall, restore

On an existing v0.8 installation, backup images and the local Point Drop collection before upgrading. Do not copy personal data into the repository or release files.

- [ ] Upgrade v0.8 to v0.9; saved cursor images, revisions, roles and reactive configuration remain.
- [ ] Restore original theme, close Point Drop, remove with `sudo apt remove pointdrop`.
- [ ] Reinstall and verify the collection is retained.
- [ ] Verify `pointdrop-restore` works with editor closed; refuses concurrent maintenance.
- [ ] Record any failures or unexpected additions to installed cursor themes.

## E. Publication decision

- [ ] Review open bugs and target platform limitations.
- [ ] Apply operating-system security updates and review relevant dependency advisories.
- [ ] Decide release signing and private security-reporting arrangements.
- [ ] Obtain maintainer approval before changing visibility or publishing public downloads.

Report failures in GitHub Issues with the machine/version, expected/actual behavior and steps. Redact personal file names and do not upload personal cursor collections. Automated CI tests do not substitute for this checklist.
