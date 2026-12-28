#!/bin/sh
set -eu
cd "$(dirname "$0")"
cc -std=c11 -O2 -Wall -Wextra -Werror reactive.c -o ../pointdrop/pointdrop-reactive -Wl,--as-needed -l:libX11.so.6 -l:libXfixes.so.3 -l:libXcursor.so.1
