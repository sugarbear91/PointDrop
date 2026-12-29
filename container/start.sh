#!/bin/bash
set -euo pipefail
umask 077
export XDG_RUNTIME_DIR
XDG_RUNTIME_DIR=$(mktemp -d /tmp/pointdrop-runtime.XXXXXX)
mkdir -p /tmp/.X11-unix
chmod 1777 /tmp/.X11-unix
rm -f "$XAUTHORITY"
touch "$XAUTHORITY"
xauth add "$DISPLAY" MIT-MAGIC-COOKIE-1 "$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
mkdir -p "$HOME/Exchange"
pids=()
cleanup() {
    trap - EXIT INT TERM
    if (("${#pids[@]}")); then
        kill "${pids[@]}" 2>/dev/null || true
        wait "${pids[@]}" 2>/dev/null || true
    fi
    rm -f "$XAUTHORITY"
    rm -rf "$XDG_RUNTIME_DIR"
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
Xvfb "$DISPLAY" -screen 0 1440x900x24 -nolisten tcp -auth "$XAUTHORITY" &
pids+=("$!")
for i in {1..100}; do
    if xdpyinfo >/dev/null 2>&1; then break; fi
    sleep .1
done
xdpyinfo >/dev/null
# A private XFCE settings session, with defaults on a fresh volume.
if ! xfconf-query -c xsettings -p /Gtk/CursorThemeName >/dev/null 2>&1; then
    xfconf-query -c xsettings -p /Gtk/CursorThemeName -n -t string -s Adwaita
fi
if ! xfconf-query -c xsettings -p /Gtk/CursorThemeSize >/dev/null 2>&1; then
    xfconf-query -c xsettings -p /Gtk/CursorThemeSize -n -t int -s 24
fi
xfsettingsd --no-daemon &
pids+=("$!")
openbox &
pids+=("$!")
sh launch.sh --doctor
# VNC is reachable only from inside this container. The web port is bound
# to the host's loopback by Compose. Access remotely through an SSH tunnel.
x11vnc -display "$DISPLAY" -auth "$XAUTHORITY" -localhost -rfbport 5900 -forever -shared -nopw -noxdamage &
pids+=("$!")
websockify --web /usr/share/novnc 0.0.0.0:6080 127.0.0.1:5900 &
pids+=("$!")
sh launch.sh &
pids+=("$!")
wait -n "${pids[@]}"
