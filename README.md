![Point Drop for Linux Mint XFCE](docs/point-drop.svg)

**Linux**  ·  [Windows](https://github.com/sugarbear91/PointDrop-Windows)  ·  [Mac](https://github.com/sugarbear91/PointDrop-macOS)  ·  [User guide](docs/USER-GUIDE.md)  ·  [Report a bug](https://github.com/sugarbear91/PointDrop/issues/new/choose)  ·  [Security](SECURITY.md)

Create your own X11 cursor theme from a photo or drawing. Assign artwork to different pointer shapes and play a short animation while you hold the mouse button.

## [Download Point Drop for Linux Mint XFCE x64 (.deb)](https://github.com/sugarbear91/PointDrop/releases/download/v1.1.0/PointDrop-Linux-v1.1.0-amd64.deb)

v1.1.0 · Current release · X11 only · [Release notes](https://github.com/sugarbear91/PointDrop/releases/tag/v1.1.0) · [SHA-256 checksums](https://github.com/sugarbear91/PointDrop/releases/download/v1.1.0/PointDrop-v1.1.0-SHA256SUMS.txt)

Download the .deb and the [SHA-256 manifest](https://github.com/sugarbear91/PointDrop/releases/download/v1.1.0/PointDrop-v1.1.0-SHA256SUMS.txt) to your Downloads folder. Stop reactive cursors and close Point Drop before upgrading. Run the following in a terminal.

```bash
cd ~/Downloads &&
grep -F "  PointDrop-Linux-v1.1.0-amd64.deb" PointDrop-v1.1.0-SHA256SUMS.txt | sha256sum -c - &&
sudo apt install ./PointDrop-Linux-v1.1.0-amd64.deb && pointdrop
```

Install only if the matching package reports OK. You can also use your graphical package installer after verifying the file. APT may need internet access to install dependencies. Launch **Point Drop** from your applications menu. The installed app works offline without an account.

[All releases, ZIP, editable source and build information](https://github.com/sugarbear91/PointDrop/releases/tag/v1.1.0)

**New in v1.1.0:** Windows feature parity with native Linux integration. Cut out to keep or remove, click-to-click outlines, responsive workspace divider, reactive frame thumbnails, bulk selection, timing and reorder, GIF fitting, up to 128 held frames and all 16 Linux cursor roles. No AI or magic eraser. Active cursors persist when the editor closes; Stop or Restore original turns them off.

Official release assets have GitHub-signed build provenance; see [verification](docs/RELEASING.md#verify-signed-build-provenance). SHA-256 checks integrity, not an embedded Debian package signature. Automated GTK/X11 tests use a virtual display; independent clean-machine Mint validation remains pending.

[Previous v1.0.0 release (archived)](https://github.com/sugarbear91/PointDrop/releases/tag/v1.0.0)

## Run once, access from a browser

Point Drop Browser Studio runs the Linux editor on a Docker host with a persistent collection and private browser access. [Set up the container](container/README.md). Desktop cursor changes stay within the virtual session. Use the native editions to change the pointer on your own computer.

## Try it in a minute

1. Drag a photo into the editor, paste from the clipboard or browse for a local file.
2. Crop around the subject, rotate, erase manually or click a connected polygon and apply Cut out to keep/remove.
3. Choose 16–256 px, set the exact click point, check the preview and save.
4. Assign the image to one or more cursor roles. Restore the original theme whenever you want.

| What you want | Where to go |
| --- | --- |
| Clean up a detailed photo | Cut out to keep/remove, manual eraser, Ctrl + scroll to zoom |
| Keep two revisions | Saved cursor collection |
| Loop up to 128 frames while holding left-click | Reactive animation |
| Move a collection between devices | Import or export portable Point Drop packages |
| Remove Point Drop | Stop reactive mode, restore the original theme, close the editor, then run `sudo apt remove pointdrop` |

**Limits.** Linux Mint XFCE / X11 (amd64) is the primary target. Wayland is unsupported, and other desktops and distributions have not been validated. Some application-specific cursors may be cached, and oversized pointers may flicker near window borders. Reactive mode supports selected named X11 cursor roles. The installed app stores artwork and assignments locally; uninstall preserves your personal collection. See [troubleshooting](docs/TROUBLESHOOTING.md) or run `pointdrop-restore` after closing the editor if you need to recover the original theme.

## Share a cursor

| File | What travels with it |
| --- | --- |
| `.pdrop` | One editable cursor and its click point |
| `.pdropset` | A collection of cursors and role assignments |
| `.pdropanime` | Released artwork, held frames and playback settings |

Export the package, move it to the other computer and import it in Point Drop. Check the assignments before applying them. Supported pointer shapes vary by platform.

## For testers and developers

[![Build checks](https://github.com/sugarbear91/PointDrop/actions/workflows/linux-ci.yml/badge.svg?branch=main)](https://github.com/sugarbear91/PointDrop/actions/workflows/linux-ci.yml) · [MIT license](LICENSE)

- [Offline guide](docs/USER-GUIDE.md) and [desktop acceptance checklist](docs/BETA-TEST-CHECKLIST.md)
- [How it works](docs/ARCHITECTURE.md) and [build and release procedure](docs/RELEASING.md)
- [Report an issue](https://github.com/sugarbear91/PointDrop/issues) or read the [security policy](SECURITY.md)
- [Changelog](CHANGELOG.md), [roadmap](ROADMAP.md) and [contribution guide](CONTRIBUTING.md)

## Open source, official downloads

Point Drop is free and open source under the [MIT license](LICENSE). Anyone can download or fork the project and modify their own copy. Public access does not grant permission to write to the official repository. Proposed changes are reviewed by the maintainer before acceptance. Obtain official installers from this repository's [Releases](https://github.com/sugarbear91/PointDrop/releases), not third-party forks or repackaged copies. No personal cursor collection is bundled.
