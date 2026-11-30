#!/usr/bin/env python3
"""GTK4 client for tools/headless_shots.sh: three full-height bands whose cursors are the CSS names
default, pointer and text, so the compositor loads those shapes from the theme under test. A 4 px white
dot sits at the spot where the script puts the pointer (x = 200, 640, 1080; y = 400, window coordinates), so
a screenshot shows whether the image's tip is where the click lands (the dot is centred on the hotspot)."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

DOTS = (200, 640, 1080), 400

def on_activate(app):
    win = Gtk.ApplicationWindow(application=app)
    box = Gtk.Box(homogeneous=True)
    css = Gtk.CssProvider(); css.load_from_string("box > box { background: #0b3a7a; } .dot { background: #ffffff; }")
    for name in ("default", "pointer", "text"):
        band = Gtk.Box(); band.set_cursor_from_name(name); box.append(band)
        band.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    fixed = Gtk.Fixed(); fixed.set_can_target(False)
    for x in DOTS[0]:
        dot = Gtk.Box(); dot.set_size_request(4, 4); dot.add_css_class("dot"); dot.set_can_target(False)
        dot.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        fixed.put(dot, x - 2, DOTS[1] - 2)
    overlay = Gtk.Overlay(); overlay.set_child(box); overlay.add_overlay(fixed)
    win.set_child(overlay)
    win.fullscreen(); win.present()

app = Gtk.Application(application_id="local.cursor.probe")
app.connect("activate", on_activate)
app.run([])
