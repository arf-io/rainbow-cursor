#!/bin/bash
# Load an XCursor theme variant in a throwaway headless GNOME Shell and screenshot the cursor.
#   tools/headless_shots.sh VARIANT SIZE OUTDIR     (VARIANT: arrow, cat, dog, cat-reticle, dog-reticle; needs build/xcursor[-VARIANT])
# Needs python3-gobject with GTK4 (tools/cursor_probe.py). Writes OUTDIR/<variant>-<size>-<shape>-<n>.png (full monitor, cursor included). Everything is isolated:
# own D-Bus session, own XDG dirs (so own dconf), automount off, short runtime dir for the Wayland socket.
# The real session and its settings are never touched. The cursor shapes are exercised by a GTK4 client with three cursor-name bands.
set -euo pipefail
V=$1 SIZE=$2 OUT=$(realpath -m "$3")
REPO=$(cd "$(dirname "$0")/.." && pwd)
SRC=$REPO/build/xcursor${V/#/-}; [[ $V == arrow ]] && SRC=$REPO/build/xcursor
THEME=oklch-halo${V/#/-}; [[ $V == arrow ]] && THEME=oklch-halo
mkdir -p "$OUT" "$REPO/build"
T=$(mktemp -d "$REPO/build/hl.XXXXXX")
mkdir -p "$T"/{config,data/icons/$THEME,cache,state,rt}; chmod 700 "$T/rt"
cp -r "$SRC"/cursors "$SRC"/index.theme "$T/data/icons/$THEME/"
export T OUT V SIZE THEME REPO
env -u WAYLAND_DISPLAY -u DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE -u GDK_BACKEND -u QT_QPA_PLATFORM \
  XDG_CURRENT_DESKTOP=GNOME XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="$T/rt" \
  XDG_CONFIG_HOME="$T/config" XDG_DATA_HOME="$T/data" XDG_CACHE_HOME="$T/cache" XDG_STATE_HOME="$T/state" \
  XCURSOR_PATH="$T/data/icons:/usr/share/icons" \
  dbus-run-session -- bash -c '
    cleanup() { kill $(jobs -p) 2>/dev/null || true; kill "$SHELL_PID" 2>/dev/null || true; wait "$SHELL_PID" 2>/dev/null || true; }
    gsettings set org.gnome.desktop.media-handling automount false
    gsettings set org.gnome.desktop.media-handling automount-open false
    gsettings set org.gnome.desktop.interface cursor-theme "$THEME"
    gsettings set org.gnome.desktop.interface cursor-size "$SIZE"
    gsettings set org.gnome.desktop.interface enable-hot-corners false
    gsettings set org.gnome.shell welcome-dialog-last-shown-version "999"
    gnome-shell --headless --wayland --no-x11 --unsafe-mode --virtual-monitor 1280x800 \
      --wayland-display wl-cur >"$T/shell.log" 2>&1 &
    SHELL_PID=$!; trap cleanup EXIT
    ev() { gdbus call --session --dest org.gnome.Shell --object-path /org/gnome/Shell --method org.gnome.Shell.Eval "$1"; }
    for i in $(seq 100); do ev "1" 2>/dev/null | grep -q true && break; sleep 0.3; done
    sleep 3
    ev "Main.overview.hide()" >/dev/null     # the shell starts in the overview
    sleep 1
    WAYLAND_DISPLAY=wl-cur GDK_BACKEND=wayland python3 "$REPO/tools/cursor_probe.py" >"$T/probe.log" 2>&1 &
    sleep 3
    ev "(() => { const Clutter = imports.gi.Clutter;
      const seat = global.stage.context.get_backend().get_default_seat();
      globalThis.__ptr = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE); return 1; })()" >/dev/null
    mv_ptr() { ev "globalThis.__ptr.notify_absolute_motion(GLib.get_monotonic_time(), $1, $2)" >/dev/null; }
    # bands are 1280/3 wide: pointer goes to x = 200 (default), 640 (pointer), 1080 (text)
    for shape in default pointer text; do
      case $shape in default) x=200;; pointer) x=640;; text) x=1080;; esac
      mv_ptr $((x - 20)) 380; mv_ptr $x 400
      for n in 0 1 2; do
        sleep 1.7
        gdbus call --session --dest org.gnome.Shell.Screenshot --object-path /org/gnome/Shell/Screenshot \
          --method org.gnome.Shell.Screenshot.Screenshot true false "$OUT/$V-$SIZE-$shape-$n.png" >/dev/null
      done
    done
    cp "$T/probe.log" "$OUT/$V-$SIZE-probe.log"
    cp "$T/shell.log" "$OUT/$V-$SIZE-shell.log"
  ' >"$OUT/$V-$SIZE-bus.log" 2>&1
# leftovers started on the test bus
for p in /proc/[0-9]*; do
  if { { tr "\0" "\n" <"$p/environ"; } 2>/dev/null || true; } | grep -qx "T=$T"; then kill "${p#/proc/}" 2>/dev/null || true; fi
done
rm -rf "$T"
