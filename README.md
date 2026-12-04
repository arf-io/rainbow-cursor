<img src="assets/logo.svg" alt="" width="88" height="88">

# oklch-halo

Animated [hyprcursor](https://github.com/hyprwm/hyprcursor) theme: a translucent fill (alpha 0.5) whose OKLCH hue
turns once a minute, wrapped in a conic OKLCH rainbow outline spinning at 6 rpm. The loop is 60 s at 6 fps.

    ./generate.py build                       # needs hyprcursor-util
    cp -r build/theme_oklch-halo ~/.local/share/icons/oklch-halo
    hyprctl setcursor oklch-halo 128

`FRAMES=720 ./generate.py build` gives smoother spin for more compositor memory.

## XCursor (GNOME, X11, anything that is not Hyprland)

mutter cannot read hyprcursor themes, so the same generator can emit an XCursor theme
(needs `rsvg-convert` and `xcursorgen`):

    ./generate.py build --format xcursor      # or --format both
    cp -r build/xcursor/cursors build/xcursor/index.theme ~/.local/share/icons/oklch-halo/
    gsettings set org.gnome.desktop.interface cursor-theme oklch-halo
    gsettings set org.gnome.desktop.interface cursor-size 128

The XCursor files sit next to `manifest.hl` and `hyprcursors/`, so one theme directory serves both
Hyprland and GNOME. (`omarchy-cursor-size <size> [theme]` does the gsettings part under GNOME.)

Differences from the hyprcursor build:

- Xcursor files are uncompressed and loaded whole, so the loop is 10 s (one halo turn, 60 frames at
  128 px, 6 degrees per frame like the hyprcursor build) and the fill hue turns once per loop instead of
  once a minute. Sizes 24, 32, 48, 64, 96 have 30 frames. Each file is about 6 MB (18 MB for the three).
  Edit `XLOOP_MS`, `XFILL_PERIOD` and `XSIZES` to trade smoothness against size.
- Shapes are default, pointer and text, symlinked under the same alias names as the hyprcursor
  `define_override` lists plus the remaining Adwaita names; `index.theme` has `Inherits=Adwaita`.
- Hotspots equal the hyprcursor ones (fraction of the shape box times the nominal size, rounded).
- mutter honours any `cursor-size` (the schema has no range); sizes above 128 scale the 128 px images up.
