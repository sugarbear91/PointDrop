# Point Drop

<img src="pointdrop/icons/pointdrop.png" width="100" alt="Point Drop application icon">

**Your images. Your pointer.** An offline-first, free and open-source custom cursor creator for Linux Mint XFCE on X11.

[![Linux CI](https://github.com/sugarbear91/PointDrop/actions/workflows/linux-ci.yml/badge.svg)](https://github.com/sugarbear91/PointDrop/actions/workflows/linux-ci.yml)
[MIT license](LICENSE) · [Downloads](https://github.com/sugarbear91/PointDrop/releases) · [User guide](docs/USER-GUIDE.md) · [Report a bug](https://github.com/sugarbear91/PointDrop/issues)

## Make a cursor in minutes

1. Drag and drop an image, paste it from the clipboard or browse for a local file.
2. Crop, rotate, outline or erase the unwanted background. Zoom in with Ctrl + scroll.
3. Choose 16–256 px, set the exact click point and check the preview.
4. Save the image and assign it to one or more cursor roles. Restore the original theme whenever you want.

Point Drop also supports a manual eraser, revision-aware saved collections, portable cursor packages and optional left-click reactive animation. All image processing and storage take place on your computer. No accounts, telemetry or network access are required to use the installed application.

## Get Point Drop

**Current development version:** 1.0.0 Linux release candidate. The maintainer reported that v0.9 worked on the original Mint laptop; independent clean-machine testing of the final candidate is still pending. The [releases page](https://github.com/sugarbear91/PointDrop/releases) is the authoritative place to obtain published packages. A private or draft release requires repository access.

| Download | Purpose |
| --- | --- |
| `.deb` (amd64) | Recommended Linux Mint installer; resolves dependencies via APT |
| Linux `.zip` | Alternative installer and source |
| `.bundle` | Git history backup for developers |
| `SHA256SUMS.txt` / `BUILDINFO.txt` | Integrity checks and exact source commit |

### Install and open

Download the matching .deb for the available version. For v1.0.0, once published, verify the matching SHA-256 manifest and then:

```bash
cd ~/Downloads &&
sha256sum --ignore-missing -c PointDrop-v1.0.0-SHA256SUMS.txt &&
sudo apt install ./PointDrop-Linux-v1.0.0-amd64.deb && pointdrop
```

Only install if the matching checksum reports OK. The manifest checks integrity, not a publisher signature. Internet may be needed for APT to obtain missing dependencies. Stop reactive cursors and close Point Drop before upgrading. Existing saved cursors remain local; new installations on fresh accounts start empty. The .deb includes the offline user guide at `/usr/share/doc/pointdrop/docs/USER-GUIDE.md`. To launch again, run `pointdrop` or use the applications menu.

### Restore and uninstall

Stop reactive cursors, restore the original theme from Point Drop, and close the editor. If necessary, run `pointdrop-restore` after closing it. Then:

```bash
sudo apt remove pointdrop
```

The installer intentionally preserves your personal collection. See [troubleshooting](docs/TROUBLESHOOTING.md) to recover a theme or diagnose installation problems.

## Compatibility

| Platform | Status |
| --- | --- |
| Linux Mint XFCE / X11 (amd64) | Primary target; tested by the maintainer on one laptop |
| Other Linux desktops and distributions | Not validated for system cursor integration |
| Wayland | Not supported |
| Windows 11 / macOS | Planned, not implemented |

The experimental reactive engine only supports selected named X11 cursor roles; certain browser/app cursors may be cached, and oversized pointers may flicker near window borders. This release does not claim support for every desktop configuration.

## Learn or contribute

- [Full user guide](docs/USER-GUIDE.md) and [troubleshooting](docs/TROUBLESHOOTING.md)
- [Architecture](docs/ARCHITECTURE.md) and [changelog](CHANGELOG.md)
- [Roadmap](ROADMAP.md), [contribution guide](CONTRIBUTING.md) and [security policy](SECURITY.md)
- [Release procedure](docs/RELEASING.md) and [desktop acceptance checklist](docs/BETA-TEST-CHECKLIST.md)

Point Drop is released under the [MIT license](LICENSE). It is free to use, study and modify. The original project does not include anyone's personal cursor library.
