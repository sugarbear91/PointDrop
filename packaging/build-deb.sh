#!/bin/sh
# Build the amd64 binary package using dpkg-deb. No root needed.
set -eu
cd "$(dirname "$0")/.."
version=$(/usr/bin/python3 -c 'from pointdrop import __version__;print(__version__)')
out="${1:-../PointDrop-Linux-v$version-amd64.deb}"
case "$out" in /*) ;; *) out="$(pwd)/$out";; esac
[ -x pointdrop/pointdrop-reactive ] || sh native/build.sh
stage=$(mktemp -d)
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/lib/pointdrop/pointdrop/icons" "$stage/usr/bin" \
 "$stage/usr/share/applications" "$stage/usr/share/mime/packages" \
 "$stage/usr/share/icons/hicolor/256x256/apps" "$stage/usr/share/icons/hicolor/256x256/mimetypes" \
 "$stage/usr/share/doc/pointdrop"
cat > "$stage/DEBIAN/control" <<CONTROL
Package: pointdrop
Version: $version
Section: graphics
Priority: optional
Architecture: amd64
Maintainer: Point Drop Development <pointdrop@localhost>
Depends: python3 (>= 3.9), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, python3-pil (>= 9.0.1), xfconf, libc6 (>= 2.34), libx11-6, libxfixes3, libxcursor1, shared-mime-info, hicolor-icon-theme
Recommends: desktop-file-utils
Description: Offline custom cursor creator for Linux XFCE
 Create and edit cursor images, assign roles, and use optional reactive
 animations on X11. Store and exchange editable cursor packages offline.
CONTROL
install -m 755 launch.sh restore.sh "$stage/usr/lib/pointdrop/"
install -m 644 pointdrop/*.py "$stage/usr/lib/pointdrop/pointdrop/"
install -m 755 pointdrop/pointdrop-reactive "$stage/usr/lib/pointdrop/pointdrop/"
strip "$stage/usr/lib/pointdrop/pointdrop/pointdrop-reactive"
install -m 644 pointdrop/icons/*.png "$stage/usr/lib/pointdrop/pointdrop/icons/"
install -m 755 packaging/pointdrop packaging/pointdrop-restore "$stage/usr/bin/"
install -m 644 assets/pointdrop.desktop "$stage/usr/share/applications/"
install -m 644 assets/pointdrop-mime.xml "$stage/usr/share/mime/packages/pointdrop.xml"
install -m 644 pointdrop/icons/pointdrop.png "$stage/usr/share/icons/hicolor/256x256/apps/"
for kind in pointdrop pointdropset pointdropanime; do
  install -m 644 pointdrop/icons/application-x-pointdrop.png "$stage/usr/share/icons/hicolor/256x256/mimetypes/application-x-$kind.png"
done
install -m 644 README.md "$stage/usr/share/doc/pointdrop/"
mkdir -p "$stage/usr/share/doc/pointdrop/docs"
install -m 644 docs/*.md "$stage/usr/share/doc/pointdrop/docs/"
install -m 644 CHANGELOG.md ROADMAP.md CONTRIBUTING.md SECURITY.md CODE_OF_CONDUCT.md "$stage/usr/share/doc/pointdrop/"
install -m 644 LICENSE "$stage/usr/share/doc/pointdrop/copyright"
install -m 644 LICENSE "$stage/usr/share/doc/pointdrop/LICENSE"
install -D -m 644 pointdrop/icons/pointdrop.png "$stage/usr/share/doc/pointdrop/pointdrop/icons/pointdrop.png"
# Shared MIME, desktop and icon packages provide dpkg file triggers.
(cd "$stage" && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums)
dpkg-deb --root-owner-group --build "$stage" "$out"
