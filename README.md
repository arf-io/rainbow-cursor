<img src="assets/logo.svg" alt="" width="88" height="88">

# oklch-halo

Animated [hyprcursor](https://github.com/hyprwm/hyprcursor) theme: a translucent fill (alpha 0.5) whose OKLCH hue
turns once a minute, wrapped in a conic OKLCH rainbow outline spinning at 6 rpm. The loop is 60 s at 6 fps.

    ./generate.py build                       # needs hyprcursor-util
    cp -r build/theme_oklch-halo ~/.local/share/icons/oklch-halo
    hyprctl setcursor oklch-halo 128

`FRAMES=720 ./generate.py build` gives smoother spin for more compositor memory.
