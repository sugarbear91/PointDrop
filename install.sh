#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! /usr/bin/python3 -c 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk; from PIL import Image; import cairo' >/dev/null 2>&1 || ! command -v xfconf-query >/dev/null; then
  printf '%s\n' 'Missing dependencies. On Linux Mint XFCE, install once with:' 'sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-pil xfconf' 'Then run this installer again.'
  exit 1
fi
root="${XDG_DATA_HOME:-$HOME/.local/share}/pointdrop-app"
mkdir -p "$root" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
cp -R pointdrop launch.sh "$root/"
desktop="${XDG_DATA_HOME:-$HOME/.local/share}/applications/pointdrop.desktop"
cat > "$desktop" <<EOF
[Desktop Entry]
Name=Point Drop
Comment=Create and manage custom mouse cursors
Exec="$root/launch.sh"
Icon=input-mouse
Type=Application
Terminal=false
Categories=Graphics;Utility;
EOF
chmod +x "$root/launch.sh"
printf '%s\n' 'Installed Point Drop. Open it from your application menu.'
