# oklch-halo

Animated [hyprcursor](https://github.com/hyprwm/hyprcursor) theme: a translucent fill (alpha 0.5) whose OKLCH hue
turns once a minute, wrapped in a conic OKLCH rainbow outline spinning at 6 rpm. The loop is 60 s at 6 fps.

    ./generate.py build                       # needs hyprcursor-util
    cp -r build/theme_oklch-halo ~/.local/share/icons/oklch-halo
    hyprctl setcursor oklch-halo 128

`--variant arrow|cat|dog|all` picks the shape set (default `arrow`, the original theme), see
[Variants](#variants-arrow-cat-paw-dog-paw).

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

## Variants: arrow, cat paw, dog paw

A variant is a name plus its shapes (`VARIANTS` in `generate.py`); the animation, colours, sizes, frame
counts and alias lists are shared, so every variant has the same three roles (`default`, `pointer`, `text`).

    ./generate.py build --variant cat --format both        # or dog, arrow (default), all
    cp -r build/xcursor-cat/cursors build/xcursor-cat/index.theme ~/.local/share/icons/oklch-halo-cat/
    cp -r build/theme_oklch-halo-cat/{manifest.hl,hyprcursors} ~/.local/share/icons/oklch-halo-cat/
    gsettings set org.gnome.desktop.interface cursor-theme oklch-halo-cat

| variant | theme name | build output | shapes |
|---|---|---|---|
| `arrow` | `oklch-halo` | `build/theme_oklch-halo`, `build/xcursor` | arrow, hand, I-beam (unchanged, byte for byte) |
| `cat` | `oklch-halo-cat` | `build/theme_oklch-halo-cat`, `build/xcursor-cat` | cat paw |
| `dog` | `oklch-halo-dog` | `build/theme_oklch-halo-dog`, `build/xcursor-dog` | dog paw |

![oklch-halo-cat: default, pointer, text on dark and light](docs/cat.gif)

**Cat paw.** Round outline: a pad with three lobes along its bottom edge and four round toe beans in a tight arc
just above it, no claws. The whole paw is tilted 28 degrees counter-clockwise so it points up-left like an arrow, and
the hotspot is the tip of the leading (second) toe, which stands clear of everything else.
`pointer` is the same paw with the leading toe stretched out into a pointing finger, hotspot at its tip.

![oklch-halo-dog: default, pointer, text on dark and light](docs/dog.gif)

**Dog paw.** Longer and more oval: a rounded triangular pad, oval toes spread on a wider arc with clear space above
the pad, and a short claw mark ahead of each toe. Same tilt; the hotspot is the claw tip of the leading toe.
`pointer` stretches that toe (and its claw) out.

`text` is the plain I-beam in both, so selecting text stays precise. Every part is at least as wide as the 12 unit
outline and gaps between parts are 16 units or more (`design_paws.py` prints the smallest gap), so at 24 px the fill and the toes still separate.

The shapes are drawn by `tools/design_paws.py`, which writes `paws.py` (`python3 tools/design_paws.py > paws.py`).
Other tools, run from the repo (Pillow lives in a git-ignored venv: `uv venv build/.venv && uv pip install --python build/.venv/bin/python pillow`):

- `tools/contact_sheet.py VARIANT out.png [--sizes 24,32,..] [--scale 2]`: every shape at 24 to 128 px on dark and light, hotspot marked.
- `tools/verify_xcursor.py VARIANT`: parses the built Xcursor files back and checks sizes, frame counts, delays and hotspots.
- `tools/headless_shots.sh VARIANT SIZE OUTDIR`: loads the theme in an isolated headless GNOME Shell (own D-Bus, XDG dirs and dconf, so it never touches your session) and screenshots each shape under the cursor.
- `tools/make_previews.py`: regenerates `docs/*.gif`.

## macOS

macOS has no supported way to install a cursor theme. Apple offers only the Accessibility pointer size and
outline/fill colour (System Settings > Accessibility > Display > Pointer), which recolour and scale Apple's own
arrow; there is no artwork, animation or per-cursor setting. An app can set its own `NSCursor` (image plus hotspot,
no built-in animation), but that affects only that app. System-wide custom cursors exist only through
[Mousecape](https://github.com/alexzielenski/Mousecape) `.cape` files, which register images with private
CoreGraphics calls (`CGSRegisterCursorWithImages`); nothing here is endorsed or guaranteed by Apple.

State as read from the sources on 2026-11-30:

- Upstream Mousecape is unmaintained (last release 1813, June 2020, Intel binaries; Apple Silicon runs it through Rosetta).
  The maintained fork is [sdmj76/Mousecape-swiftUI](https://github.com/sdmj76/Mousecape-swiftUI) (release 1.2.0, August 2026,
  universal binary, macOS 14 or later, animated/static toggle). Download only from the GitHub releases: copies of Mousecape on
  look-alike sites have been reported to serve malware.
- macOS 26 draws the arrow and I-beam under new names (`ArrowS`, `IBeamS`); a cape that lacks them leaves those two unchanged.
  The generated cape contains both the old and the new names.
- Known problems: a custom pointer colour set in Accessibility makes capes apply only in a few places (reset it to the default
  white outline and black fill); apps that set their own cursors (Terminal, Excel, ...) override the theme; `Wait` and other
  cursors you do not replace keep Apple's look; custom pointers are reported broken on the MacBook Neo.
  The fork re-applies the cape after wake, login and display changes; upstream uses a login helper and has reports of the cape
  not persisting after a reboot.
- Limits (Mousecape source, `apply.m` and `MCDefs.m`): at most 24 frames per cursor (more is rejected with CGError 1000),
  hotspot clamped to 0..31.99 points, frames stacked in one image per scale (1x, 2x, 5x, 10x), RGBA with alpha, one
  duration per cursor in seconds. No maximum size is enforced in the code, but the hotspot clamp makes 32 points the practical size.

`--format cape` emits a Mousecape file from the same shapes and animation, reduced to those limits:

    ./generate.py build --variant cat --format cape        # build/cape-cat/oklch-halo-cat.cape (arrow: build/cape/oklch-halo.cape)

| theme shape | macOS identifiers |
|---|---|
| `default` | `com.apple.coregraphics.Arrow`, `ArrowS`, `ArrowCtx` |
| `pointer` | `com.apple.cursor.13` (pointing hand) |
| `text` | `com.apple.coregraphics.IBeam`, `IBeamS` |

Everything else (resize, wait, copy, drag, help, vertical text) keeps Apple's cursors: unlike the Linux themes,
mapping them to an arrow would remove cues the system needs. Each cursor is 32 x 32 points, 24 frames over a 10 s loop
(417 ms per frame, a ring step of 15 degrees; the fill hue also turns once per loop), with a 1x (32 px wide) and a 2x (64 px wide)
PNG strip, frame 0 on top, as an XML plist.

What was checked on Linux (`tools/verify_cape.py FILE --variant cat`): the file parses as a plist, the top-level and per-cursor
keys and types match Mousecape's reader (`MCCursor.m`, `MCDefs.m`), frame count and hotspot are inside the applier's limits, every
strip is `PointsWide * scale` wide and `PointsHigh * scale * FrameCount` high, the frames all differ, and every frame sliced out of
a strip is pixel-identical to the same frame rendered on its own. The same checker accepts the capes that ship with the fork
(it flags only Apple's own 30-frame `Wait`). **Not verified: that Mousecape actually loads and applies these files.** No Mac was
available; that needs the test below.

Test on a Mac (Intel is fine):

1. `plutil -lint oklch-halo-cat.cape` should print `OK`.
2. Get Mousecape from its GitHub releases: upstream release 1813 for macOS up to 15 (an Intel MacBookPro11,2 officially tops
   out at macOS 11 Big Sur, so use this one; newer systems on such a machine need OpenCore Legacy Patcher and are unconfirmed), or the
   fork's Swift_v1.2.0 for macOS 14 or later. Gatekeeper needs a right-click, Open.
3. In Accessibility > Display > Pointer set the pointer colours back to the defaults. Import the `.cape` (double-click or
   File > Import), select it and Apply.
4. Check: the arrow is the paw and animates (about 2.4 steps per second); hover a link in Safari for the pointing toe; click in a
   TextEdit document for the I-beam; click the red close button of a window to see that the hotspot is the tip of the leading toe.
   Then sleep and wake, log out and in, and reboot, and note whether it stays. On macOS 26 check the arrow and I-beam in particular.
5. If it fails, note the macOS version, Mac model and Mousecape build, and what exactly stayed Apple's. The fork re-encodes
   images as HEIC on import, a reported failure on Macs without an HEIC encoder (fork issue 35); upstream stores TIFF.
