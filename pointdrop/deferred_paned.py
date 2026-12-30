"""GTK vertical divider: draw a guide while dragging, resize on release."""
from gi.repository import Gtk, Gdk


class DeferredPaned(Gtk.Overlay):
    def __init__(self, paned):
        super().__init__()
        self.paned=paned
        self.add(paned)
        self.guide=Gtk.DrawingArea()
        self.guide.set_has_window(False)
        self.guide.set_halign(Gtk.Align.FILL);self.guide.set_valign(Gtk.Align.FILL)
        self.add_overlay(self.guide)
        self.set_overlay_pass_through(self.guide,True)
        self.drag=None
        paned.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|
                         Gdk.EventMask.POINTER_MOTION_MASK)
        paned.connect("button-press-event",self.press)
        paned.connect("motion-notify-event",self.motion)
        paned.connect("button-release-event",self.release)
        paned.connect("grab-broken-event",self.cancel)
        self.guide.connect("draw",self.draw)

    def press(self,_,e):
        if e.button!=1 or e.window!=self.paned.get_handle_window():return False
        start=self.paned.get_position()
        self.drag=(e.y_root,start,start)
        self.paned.grab_add()
        self.guide.queue_draw()
        return True

    def motion(self,_,e):
        if self.drag is None:return False
        root,start,_=self.drag
        lower=self.paned.get_property("min-position")
        upper=self.paned.get_property("max-position")
        pos=max(lower,min(upper,round(start+e.y_root-root)))
        self.drag=(root,start,pos)
        self.guide.queue_draw()
        return True

    def release(self,_,e):
        if e.button!=1 or self.drag is None:return False
        self.motion(None,e)
        pos=self.drag[2]
        self.drag=None;self.paned.grab_remove()
        self.paned.set_position(pos)
        self.guide.queue_draw()
        return True

    def cancel(self,*_):
        if self.drag is not None:
            self.drag=None
            if self.paned.has_grab():self.paned.grab_remove()
            self.guide.queue_draw()
        return False

    def draw(self,_,cr):
        if self.drag is not None:
            cr.set_source_rgba(.31,.78,.51,.95);cr.set_line_width(3)
            cr.move_to(0,self.drag[2]+4);cr.line_to(self.guide.get_allocated_width(),self.drag[2]+4);cr.stroke()
        return False
