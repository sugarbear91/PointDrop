#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" -eq 0 ]; then
  printf '%s\n' 'Run the ZIP installer as your normal user, not with sudo.' >&2
  exit 1
fi
sh launch.sh --check-install
root="${XDG_DATA_HOME:-$HOME/.local/share}/pointdrop-app"
mkdir -p "$root" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
# Replace the helper atomically, rather than overwrite a possibly running binary.
# Stop the old engine from Point Drop before upgrading.
mkdir -p "$root/pointdrop"
if [ -f pointdrop/pointdrop-reactive ]; then
  temp_helper=$(mktemp "$root/pointdrop/.reactive.XXXXXX")
  cp pointdrop/pointdrop-reactive "$temp_helper"
  chmod 755 "$temp_helper"
  mv -f "$temp_helper" "$root/pointdrop/pointdrop-reactive"
fi
for source in pointdrop/*.py; do cp "$source" "$root/pointdrop/"; done
cp launch.sh restore.sh "$root/"
mkdir -p "$root/pointdrop/icons"
cp pointdrop/icons/*.png "$root/pointdrop/icons/"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$data/icons/hicolor/256x256/apps" "$data/icons/hicolor/256x256/mimetypes" "$data/mime/packages"
cp pointdrop/icons/pointdrop.png "$data/icons/hicolor/256x256/apps/pointdrop.png"
for kind in pointdrop pointdropset pointdropanime; do
  cp pointdrop/icons/application-x-pointdrop.png "$data/icons/hicolor/256x256/mimetypes/application-x-$kind.png"
done
cp assets/pointdrop-mime.xml "$data/mime/packages/pointdrop.xml"
cp assets/pointdrop-mime.xml "$root/pointdrop-mime.xml"
if command -v update-mime-database >/dev/null; then
  update-mime-database "$data/mime" || printf '%s\n' 'Could not refresh MIME database; collection importing still works inside Point Drop.'
fi
desktop="${XDG_DATA_HOME:-$HOME/.local/share}/applications/pointdrop.desktop"
cat > "$desktop" <<EOF
[Desktop Entry]
Name=Point Drop
Comment=Create and manage custom mouse cursors
Exec="$root/launch.sh" %f
Icon=pointdrop
MimeType=application/x-pointdrop;application/x-pointdropset;application/x-pointdropanime;
Type=Application
Terminal=false
Categories=Graphics;Utility;
EOF
chmod +x "$root/launch.sh" "$root/restore.sh"
if command -v update-desktop-database >/dev/null; then
  update-desktop-database "$data/applications" || true
fi
if command -v gtk-update-icon-cache >/dev/null; then
  gtk-update-icon-cache -f -t "$data/icons/hicolor" >/dev/null 2>&1 || true
fi
printf '%s\n' 'Installed Point Drop. Open it from your application menu.'
