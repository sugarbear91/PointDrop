#!/bin/sh
set -eu
if [ "$(id -u)" -eq 0 ]; then
  printf '%s\n' 'Restore cursors as your normal desktop user, not with sudo.' >&2
  exit 1
fi
cd "$(dirname "$0")"
exec /usr/bin/python3 -B -m pointdrop.recover "$@"
