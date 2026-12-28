#!/bin/sh
# Developer-only isolated package test. Never changes the host package DB.
# Run as a non-root user on a Linux development system supporting unshare.
# Arguments: old.deb new.deb old.zip new.zip
set -eu
[ "$#" -eq 4 ] || { echo "Usage: $0 old.deb new.deb old.zip new.zip" >&2; exit 2; }
[ "$(id -u)" -ne 0 ] || { echo "Run as a normal user." >&2; exit 2; }
old=$(realpath "$1");new=$(realpath "$2");oldzip=$(realpath "$3");newzip=$(realpath "$4")
version=$(dpkg-deb -f "$new" Version)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT HUP INT TERM
root="$tmp/root"
mkdir -p "$root/var/lib/dpkg" "$root/home/test"
touch "$root/var/lib/dpkg/status"
dpkg_root(){ unshare -Ur dpkg --root="$root" --log="$tmp/dpkg.log" --path-include='/usr/share/doc/pointdrop*' "$@"; }
install_deb(){
  # Empty isolated package DB has no dependencies registered. Bypass only here
  # to exercise file ownership, package upgrade and removal (not dependency solving).
  dpkg_root --force-depends --install "$1" > "$tmp/install.log" 2>&1 || { cat "$tmp/install.log"; exit 1; }
}
version_check(){ dpkg-query --admindir="$root/var/lib/dpkg" -W -f='${Status} ${Version}\n' pointdrop; }
setup_home(){
  export HOME="$1"
  export XDG_DATA_HOME="$HOME/.local/share" XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache"
  mkdir -p "$HOME" "$XDG_CONFIG_HOME"
}
seed(){
  (cd "$1" && /usr/bin/python3 -B - <<'PY'
from pointdrop.core import Library
from pointdrop.reactive import ReactiveProject
from PIL import Image
lib=Library(); assert not lib.data["items"] and not lib.data["roles"]
project=ReactiveProject(lib.path); assert not project.data["frames"]
im=Image.new("RGBA",(32,32),"blue")
key=lib.add("Synthetic test cursor",im,(3,4),im);lib.assign("Normal",key)
project.set_idle(key);project.add_image(Image.new("RGBA",(32,32),"red"),"Held")
print("Fresh profile empty; seeded synthetic data.")
PY
  )
}
profile_hashes(){ find "$XDG_DATA_HOME/pointdrop" -type f ! -path "$XDG_DATA_HOME/pointdrop/editor.lock" -print0 | sort -z | xargs -0 sha256sum; }
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS
# Actual isolated dpkg lifecycle.
install_deb "$old";version_check
setup_home "$root/home/test"
seed "$root/usr/lib/pointdrop";profile_hashes > "$tmp/profile.hashes"
install_deb "$new";version_check
test "$(sh "$root/usr/lib/pointdrop/launch.sh" --version)" = "Point Drop $version"
sh "$root/usr/lib/pointdrop/launch.sh" --check-install
profile_hashes > "$tmp/current.hashes";cmp "$tmp/profile.hashes" "$tmp/current.hashes"
verify=$(dpkg_root --verify pointdrop); [ -z "$verify" ] || { printf '%s\n' "$verify"; exit 1; }
dpkg_root --remove pointdrop
test ! -e "$root/usr/bin/pointdrop";test ! -e "$root/usr/lib/pointdrop"
profile_hashes > "$tmp/current.hashes";cmp "$tmp/profile.hashes" "$tmp/current.hashes"
install_deb "$new";version_check
profile_hashes > "$tmp/current.hashes";cmp "$tmp/profile.hashes" "$tmp/current.hashes"
echo "PASS: isolated Debian install, upgrade, integrity check, removal, reinstall; data unchanged."
# Actual ZIP installer/uninstaller in a disposable HOME with spaces in the path.
setup_home "$tmp/zip home"
unzip -q "$oldzip" -d "$tmp/oldzip"
unzip -q "$newzip" -d "$tmp/newzip"
oldfolder=$(find "$tmp/oldzip" -mindepth 1 -maxdepth 1 -type d)
newfolder=$(find "$tmp/newzip" -mindepth 1 -maxdepth 1 -type d)
(cd "$oldfolder" && sh install.sh)
seed "$XDG_DATA_HOME/pointdrop-app";profile_hashes > "$tmp/zip.hashes"
(cd "$newfolder" && sh install.sh)
test "$(sh "$XDG_DATA_HOME/pointdrop-app/launch.sh" --version)" = "Point Drop $version"
if command -v desktop-file-validate >/dev/null; then desktop-file-validate "$XDG_DATA_HOME/applications/pointdrop.desktop"; fi
profile_hashes > "$tmp/current.hashes";cmp "$tmp/zip.hashes" "$tmp/current.hashes"
sh "$XDG_DATA_HOME/pointdrop-app/launch.sh" --uninstall-user
test ! -f "$XDG_DATA_HOME/applications/pointdrop.desktop"
test ! -f "$XDG_DATA_HOME/pointdrop-app/launch.sh"
test ! -f "$XDG_DATA_HOME/mime/packages/pointdrop.xml"
profile_hashes > "$tmp/current.hashes";cmp "$tmp/zip.hashes" "$tmp/current.hashes"
echo "PASS: ZIP installation, upgrade and removal; data unchanged."
