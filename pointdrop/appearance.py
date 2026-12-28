"""Presentation-only Mint-inspired GTK styling. Native GTK widgets remain in use."""
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk

# Explicit neutral greens are Point Drop's app-local palette, not a system theme.
# GTK theme settings still control dialogs, titlebars, fonts and standard controls.
CSS=b"""
window.pd-window.pd-dark { background-color: #222725; color: #e8eee9; }
window.pd-window.pd-light { background-color: #f7f8f6; color: #263129; }
.pd-window .pd-sidebar { border-right: 1px solid; }
.pd-window.pd-dark .pd-sidebar { background-color: #1b201e; border-color: #343e37; }
.pd-window.pd-light .pd-sidebar { background-color: #edf1ec; border-color: #d7dfd7; }
.pd-window .pd-brand { font-size: 15px; font-weight: bold; }
.pd-window .pd-heading { font-size: 20px; font-weight: bold; }
.pd-window .pd-muted { font-size: 12px; }
.pd-window.pd-dark .pd-muted { color: #a7b6ac; }
.pd-window.pd-light .pd-muted { color: #55665a; }
.pd-window button.pd-action, .pd-window button.pd-nav {
  border-radius: 6px; padding: 5px 9px; min-height: 23px;
  background-image: none; box-shadow: none; text-shadow: none;
}
.pd-window.pd-dark button.pd-action {
  background-color: #303a33; color: #e9eee9; border: 1px solid #465348;
}
.pd-window.pd-light button.pd-action {
  background-color: #ffffff; color: #29362c; border: 1px solid #cbd6cc;
}
.pd-window.pd-dark button.pd-action:hover { background-color: #3d4a40; border-color: #708673; }
.pd-window.pd-light button.pd-action:hover { background-color: #e8f0e8; border-color: #91aa96; }
.pd-window.pd-dark button.pd-action:active { background-color: #485e4b; }
.pd-window.pd-light button.pd-action:active { background-color: #d5e5d7; }
.pd-window.pd-dark button.pd-action.pd-primary {
  background-color: #91c6a0; border-color: #91c6a0; color: #173323; font-weight: bold;
}
.pd-window.pd-light button.pd-action.pd-primary {
  background-color: #36764e; border-color: #36764e; color: #ffffff; font-weight: bold;
}
.pd-window.pd-dark button.pd-action.pd-primary:hover { background-color: #a9d8b0; }
.pd-window.pd-light button.pd-action.pd-primary:hover { background-color: #28613d; }
.pd-window.pd-dark button.pd-action:disabled {
  color: #88948b; background-color: #272e29; border-color: #39423b;
}
.pd-window.pd-light button.pd-action:disabled {
  color: #7d877f; background-color: #edf0ed; border-color: #dce2dc;
}
.pd-window button.pd-nav {
  background-color: transparent; border: 1px solid transparent;
  padding: 7px 8px; min-height: 28px;
}
.pd-window.pd-dark button.pd-nav { color: #c0cdc3; }
.pd-window.pd-light button.pd-nav { color: #45554a; }
.pd-window.pd-dark button.pd-nav:hover { background-color: #2b352d; }
.pd-window.pd-light button.pd-nav:hover { background-color: #e0e9df; }
.pd-window.pd-dark button.pd-nav.pd-current {
  background-color: #344a39; color: #b7e5bf; border-color: #4a6650; font-weight: bold;
}
.pd-window.pd-light button.pd-nav.pd-current {
  background-color: #d6e8d7; color: #245537; border-color: #b4cdb9; font-weight: bold;
}
.pd-window button.pd-action:focus, .pd-window button.pd-nav:focus {
  outline-style: solid; outline-width: 1px; outline-offset: -3px;
  outline-color: currentColor;
}
.pd-window .pd-card, .pd-window .pd-drop, .pd-window .pd-preview {
  border-radius: 8px; border: 1px solid;
}
.pd-window.pd-dark .pd-card, .pd-window.pd-dark .pd-preview {
  background-color: #2b332d; border-color: #3d4940;
}
.pd-window.pd-light .pd-card, .pd-window.pd-light .pd-preview {
  background-color: #ffffff; border-color: #d9e2d9;
}
.pd-window.pd-dark .pd-drop { background-color: #24352b; border-color: #60866b; border-style: dashed; }
.pd-window.pd-light .pd-drop { background-color: #edf6ee; border-color: #8fb89b; border-style: dashed; }
.pd-window .pd-list { background-color: transparent; }
.pd-window .pd-list row { padding: 2px 0; border-radius: 6px; }
.pd-window .pd-list row:selected { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }
.pd-window paned.pd-split > separator { min-height: 8px; background-image: none; border-radius: 4px; }
.pd-window.pd-dark paned.pd-split > separator { background-color: #46534a; }
.pd-window.pd-light paned.pd-split > separator { background-color: #d0dbd1; }
.pd-window.pd-dark paned.pd-split > separator:hover { background-color: #91c6a0; }
.pd-window.pd-light paned.pd-split > separator:hover { background-color: #73a382; }
"""

def style(widget,*classes):
    for name in classes:widget.get_style_context().add_class(name)
    return widget

def create_provider():
    provider=Gtk.CssProvider();provider.load_from_data(CSS)
    return provider

def install_appearance(window):
    """Apply CSS only to Point Drop's own classed window and descendants."""
    style(window,"pd-window")
    provider=create_provider()
    Gtk.StyleContext.add_provider_for_screen(window.get_screen(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    return provider

def set_dark(window,dark):
    context=window.get_style_context()
    context.remove_class("pd-dark");context.remove_class("pd-light")
    context.add_class("pd-dark" if dark else "pd-light")
    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",bool(dark))

def navigation_button(title,icon_name,callback):
    button=Gtk.Button();style(button,"pd-nav")
    row=Gtk.Box(spacing=8);row.pack_start(Gtk.Image.new_from_icon_name(icon_name,Gtk.IconSize.MENU),False,False,0)
    label=Gtk.Label(label=title);label.set_xalign(0);row.pack_start(label,True,True,0)
    button.add(row);button.connect("clicked",lambda *_:callback())
    button.set_tooltip_text(title)
    return button
