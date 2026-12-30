#!/bin/sh
# Build all candidate packages from a clean, committed Git snapshot. No sudo.
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")/.."
repo=$(git rev-parse --show-toplevel)
cd "$repo"
[ "$(uname -m)" = x86_64 ] || { echo "Release packages currently require x86-64." >&2; exit 1; }
[ "$(git rev-parse --is-shallow-repository)" = false ] || { echo "Fetch full history and tags before building a release." >&2; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "Commit or revert tracked changes before building a release." >&2; exit 1; }
version=$(/usr/bin/python3 -B -c 'from pointdrop import __version__;print(__version__)')
printf '%s\n' "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || { echo "Invalid release version." >&2; exit 1; }
commit=$(git rev-parse HEAD)
out=$(realpath -m "${1:-$repo/dist/v$version}")
[ ! -e "$out" ] && [ ! -L "$out" ] || { echo "Output already exists: $out" >&2; exit 1; }
mkdir -p "$(dirname "$out")"
work=$(mktemp -d "$(dirname "$out")/.pointdrop-build.XXXXXXXX")
trap 'rm -rf "$work"' EXIT HUP INT TERM
mkdir "$work/src" "$work/assets"
name="PointDrop-$version"
# A Git archive never includes an untracked personal cursor or local profile.
git archive --format=tar --prefix="$name/" --output="$work/source.tar" "$commit"
tar -xf "$work/source.tar" -C "$work/src"
assets="$work/assets"
deb="PointDrop-Linux-v$version-amd64.deb"
zipfile="PointDrop-Linux-v$version.zip"
bundle="PointDrop-Development-v$version.bundle"
info="PointDrop-v$version-BUILDINFO.txt"
security="PointDrop-v$version-SECURITY.json"
(
    cd "$work/src/$name"
    sh native/build.sh
    /usr/bin/python3 -B -m unittest discover -s tests -v
    sh launch.sh --check-install
    sh packaging/build-deb.sh "$assets/$deb"
    /usr/bin/python3 -B packaging/security-report.py "$commit" > "$assets/$security"
    dpkg-deb -x "$assets/$deb" "$work/install"
    sh "$work/install/usr/lib/pointdrop/launch.sh" --check-install
    strip pointdrop/pointdrop-reactive
)
(cd "$work/src" && zip -qr "$assets/$zipfile" "$name")
# Only the candidate's ancestry and version tags reachable from it are included.
# Git ref names cannot contain whitespace.
git bundle create "$assets/$bundle" HEAD $(git tag --merged "$commit" --list 'v*')
git bundle verify "$assets/$bundle"
dpkg-deb --info "$assets/$deb"
[ "$(dpkg-deb -f "$assets/$deb" Version)" = "$version" ]
[ "$(dpkg-deb -f "$assets/$deb" Architecture)" = amd64 ]
unzip -tq "$assets/$zipfile"
printf 'Point Drop %s\nSource commit: %s\nArchitecture: amd64\n' "$version" "$commit" > "$assets/$info"
(cd "$assets" && sha256sum "$deb" "$zipfile" "$bundle" "$info" "$security" > "PointDrop-v$version-SHA256SUMS.txt" && sha256sum -c "PointDrop-v$version-SHA256SUMS.txt")
# Place the completed asset directory only after every check succeeds.
[ ! -e "$out" ] && [ ! -L "$out" ]
mv -T "$assets" "$out"
printf 'Candidate assets: %s\n' "$out"
