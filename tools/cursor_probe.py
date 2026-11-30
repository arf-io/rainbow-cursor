#!/usr/bin/env python3
"""GTK4 client for tools/headless_shots.sh: three full-height bands whose cursors are the CSS names
default, pointer and text, so the compositor loads those shapes from the theme under test."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

def on_activate(app):
    win = Gtk.ApplicationWindow(application=app)
    box = Gtk.Box(homogeneous=True)
    css = Gtk.CssProvider(); css.load_from_string("box > box { background: #0b3a7a; }")
    for name in ("default", "pointer", "text"):
        band = Gtk.Box(); band.set_cursor_from_name(name); box.append(band)
        band.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win.set_child(box)
    win.fullscreen(); win.present()

app = Gtk.Application(application_id="local.cursor.probe")
app.connect("activate", on_activate)
app.run([])
