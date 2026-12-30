# Contributing to Point Drop

Point Drop is an MIT-licensed, offline-first cursor creator. The current supported development target is 64-bit Linux Mint XFCE on X11. Keep changes small, maintainable and mindful of older hardware. Windows and macOS are maintained in separate repositories.

## Development setup

Install dependencies on Mint/Ubuntu using your normal package manager:

```sh
sudo apt install git build-essential python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-pil xfconf libx11-dev libxfixes-dev libxcursor-dev xvfb xauth libxtst6 zip unzip
git clone https://github.com/sugarbear91/PointDrop.git
cd PointDrop
sh native/build.sh
/usr/bin/python3 -m unittest discover -s tests -v
sh launch.sh --check-install
```

Launch from a logged-in XFCE X11 desktop using `sh launch.sh`, without sudo. A separate disposable user profile or testing machine is preferable for system cursor tests.

## Workflow

1. Check the existing issues and roadmap; discuss substantial changes first.
2. Start a branch from `main` (for example `fix/brush-preview`).
3. Make focused changes, add regression tests, and run the test suite.
4. Open a pull request describing the behavior, limitations and validation. Include screenshots only when they help and contain no private information.
5. The maintainer reviews and merges approved changes. Release tags are reserved for tested versions.

Do not commit personal cursor collections, screenshots with identifying information, credentials, generated binaries or installation artifacts. Do not introduce network services or new runtime dependencies without a clear reason. Manifest format changes require backward-compatibility tests.

## Testing

Automated tests cover image editing, local storage, portable imports, profile lock and simulated native cursor state. CI also exercises actual GTK widgets and the native helper on an isolated Xvfb X11 display using `POINTDROP_CI_DESKTOP=1 xvfb-run -a /usr/bin/python3 -m unittest discover -s tests -v`. Physical XFCE cursor behavior and clean-machine installations still require manual testing. See [release testing](docs/RELEASE-TESTING.md).

See the [community expectations](CODE_OF_CONDUCT.md), [architecture](docs/ARCHITECTURE.md) and [release procedure](docs/RELEASING.md).
