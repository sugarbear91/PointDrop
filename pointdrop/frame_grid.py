"""Compact, scrollable GTK frame thumbnails; selection and reordering are local."""
import math
import cairo
from PIL import Image
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib
from .core import LANCZOS


class FrameGrid(Gtk.ScrolledWindow):
    TILE_W, TILE_H, THUMB = 112, 108, 64

    def __init__(self, selection, reorder, delete, timing):
        super().__init__()
        self.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.set_min_content_height(120)
        self.set_propagate_natural_height(False)
        self.area = Gtk.DrawingArea()
        self.area.set_can_focus(True)
        self.add(self.area)
        self.frames, self.delays, self.photos = [], [], {}
        self.selected = set()
        self.anchor = None
        self.columns = 1
        self.dark = True
        self.gesture = None
        self.autoscroll = None
        self.on_selection, self.on_reorder = selection, reorder
        self.on_delete, self.on_timing = delete, timing
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                             Gdk.EventMask.POINTER_MOTION_MASK)
        for signal, fn in (("draw", self.draw), ("size-allocate", self.resize),
                           ("button-press-event", self.press), ("motion-notify-event", self.drag),
                           ("button-release-event", self.release), ("key-press-event", self.key)):
            self.area.connect(signal, fn)
        self.connect("destroy", lambda *_: self.cancel_drag())

    def resize(self, _, allocation):
        columns = max(1, allocation.width // self.TILE_W)
        if columns != self.columns:
            self.columns = columns
            self.region()

    def region(self):
        height = math.ceil(len(self.frames) / self.columns) * self.TILE_H
        self.area.set_size_request(-1, max(120, height))
        self.area.queue_draw()

    def set_dark(self, dark):
        self.dark = bool(dark)
        self.area.queue_draw()

    def bounds(self, i):
        x, y = (i % self.columns) * self.TILE_W, (i // self.columns) * self.TILE_H
        return x+4, y+4, x+self.TILE_W-4, y+self.TILE_H-4

    def set_frames(self, frames, load_image, delay, selected=None, reveal=False):
        self.cancel_drag()
        ids = {self.frames[i]["id"] for i in self.selected if i < len(self.frames)}
        self.frames = list(frames)
        self.delays = [delay(f) for f in frames]
        self.selected = ({i for i,f in enumerate(frames) if f["id"] in ids}
                         if selected is None else {i for i in selected if 0 <= i < len(frames)})
        self.anchor = min(self.selected) if self.selected else None
        current = {f["id"] for f in frames}
        self.photos = {k:v for k,v in self.photos.items() if k in current}
        for i, frame in enumerate(frames):
            key = frame["id"]
            if key in self.photos:
                continue
            try:
                im = load_image(i).convert("RGBA")
                im.thumbnail((self.THUMB,self.THUMB), LANCZOS)
                bg = Image.new("RGBA",(self.THUMB,self.THUMB),"#777f89")
                for y in range(0,self.THUMB,8):
                    for x in range(0,self.THUMB,8):
                        if (x+y)//8 % 2:
                            bg.paste("#939ba3",(x,y,x+8,y+8))
                bg.alpha_composite(im,((self.THUMB-im.width)//2,(self.THUMB-im.height)//2))
                self.photos[key] = GdkPixbuf.Pixbuf.new_from_bytes(
                    GLib.Bytes.new(bg.tobytes()),GdkPixbuf.Colorspace.RGB,True,8,
                    self.THUMB,self.THUMB,self.THUMB*4)
            except (OSError,ValueError,Image.DecompressionBombError):
                self.photos[key] = None
        self.region()
        self.on_selection()
        if reveal and self.selected:
            GLib.idle_add(self.see, max(self.selected))

    def see(self, i):
        if i >= len(self.frames):
            return False
        _,y0,_,y1 = self.bounds(i)
        a = self.get_vadjustment()
        top, page = a.get_value(),a.get_page_size()
        if y0 < top:
            a.set_value(y0)
        elif y1 > top + page:
            a.set_value(y1-page)
        return False

    def draw(self, _, cr):
        bg, field, ink, edge, accent = (
            ((.10,.14,.12),(.16,.20,.17),(.93,.95,.93),(.27,.37,.31),(.49,.82,.59))
            if self.dark else
            ((.93,.95,.93),(1,1,1),(.12,.22,.15),(.69,.77,.70),(.14,.47,.25)))
        cr.set_source_rgb(*bg);cr.paint()
        cr.select_font_face("Sans")
        def text(value,x,y,size,center=False):
            cr.set_source_rgb(*ink);cr.set_font_size(size)
            if center:x-=cr.text_extents(value).width/2
            cr.move_to(x,y);cr.show_text(value)
        if not self.frames:
            text("Add saved images, still images or a GIF.",12,24,12)
        _,clip_top,_,clip_bottom=cr.clip_extents()
        for i,f in enumerate(self.frames):
            x0,y0,x1,y1=self.bounds(i)
            if y1<clip_top or y0>clip_bottom:continue
            cr.set_source_rgb(*field);cr.rectangle(x0,y0,x1-x0,y1-y0);cr.fill_preserve()
            cr.set_source_rgb(*(accent if i in self.selected else edge))
            cr.set_line_width(3 if i in self.selected else 1);cr.stroke()
            cx=(x0+x1)/2
            photo=self.photos.get(f["id"])
            if photo:
                Gdk.cairo_set_source_pixbuf(cr,photo,cx-self.THUMB/2,y0+9);cr.paint()
            else:text("Missing",cx,y0+44,11,True)
            text(f"{i+1}  ·  {self.delays[i]} ms",cx,y1-9,11,True)
            text("≡",x1-11,y0+15,14,True)
        g=self.gesture
        if g and g.get("moved"):
            cr.set_source_rgb(*accent);cr.set_line_width(2)
            if g["reorder"]:
                i=g.get("target",0)
                if i==len(self.frames) and i and i%self.columns==0:
                    _,y0,x1,y1=self.bounds(i-1);x=x1+2
                else:x0,y0,_,y1=self.bounds(i);x=x0-2
                cr.move_to(x,y0);cr.line_to(x,y1);cr.stroke()
            else:
                x,y=g["last"];cr.set_dash([4,3])
                cr.rectangle(min(g["x"],x),min(g["y"],y),abs(x-g["x"]),abs(y-g["y"]))
                cr.stroke();cr.set_dash([])
        return False

    def indices(self):
        return sorted(self.selected)

    def select(self, values):
        values=set(values)
        if values!=self.selected:
            self.selected=values
            self.area.queue_draw()
            self.on_selection()

    def select_all(self):
        self.select(range(len(self.frames)))
        self.anchor=0 if self.frames else None

    def key(self, _, e):
        if e.keyval in (Gdk.KEY_a,Gdk.KEY_A) and e.state&Gdk.ModifierType.CONTROL_MASK:
            self.select_all();return True
        if e.keyval==Gdk.KEY_Delete and self.selected:
            self.on_delete();return True
        return False

    def index_at(self,x,y):
        if x<0 or y<0:return None
        col,row=int(x//self.TILE_W),int(y//self.TILE_H)
        i=row*self.columns+col
        if col>=self.columns or i>=len(self.frames):return None
        x0,y0,x1,y1=self.bounds(i)
        return i if x0<=x<=x1 and y0<=y<=y1 else None

    def grip(self,i,x,y):
        _,y0,x1,_=self.bounds(i)
        return x>=x1-23 and y<=y0+22

    def press(self, _, e):
        if e.button!=1:return False
        self.area.grab_focus()
        x,y=e.x,e.y
        i=self.index_at(x,y)
        ctrl=bool(e.state&Gdk.ModifierType.CONTROL_MASK)
        shift=bool(e.state&Gdk.ModifierType.SHIFT_MASK)
        before=set(self.selected)
        reorder=i is not None and self.grip(i,x,y)
        if e.type==Gdk.EventType.DOUBLE_BUTTON_PRESS and i is not None and not reorder:
            self.cancel_drag()
            if i not in self.selected:self.select([i])
            self.on_timing();return True
        if reorder:
            if i not in before:self.select([i])
        elif i is None:
            if not (ctrl or shift):self.select([])
        elif shift and self.anchor is not None:
            span=set(range(min(i,self.anchor),max(i,self.anchor)+1))
            self.select(before|span if ctrl else span)
        elif ctrl:
            self.select(before^{i});self.anchor=i
        else:self.select([i]);self.anchor=i
        self.gesture=dict(x=x,y=y,before=before,ctrl=ctrl,shift=shift,
                          reorder=reorder,moved=False,last=(x,y))
        return True

    def insertion(self,x,y):
        col=max(0,min(self.columns-1,int(x//self.TILE_W)))
        row=max(0,int(y//self.TILE_H))
        return min(len(self.frames),row*self.columns+col+int(x-col*self.TILE_W>=self.TILE_W/2))

    def track(self,x,y):
        g=self.gesture
        if not g:return
        g["last"]=(x,y)
        if not g["moved"] and abs(x-g["x"])+abs(y-g["y"])<7:return
        g["moved"]=True
        if g["reorder"]:
            g["target"]=self.insertion(x,y)
        else:
            left,right=sorted((g["x"],x));top,bottom=sorted((g["y"],y))
            hits=set()
            for i in range(len(self.frames)):
                x0,y0,x1,y1=self.bounds(i)
                if x0<=right and x1>=left and y0<=bottom and y1>=top:hits.add(i)
            self.select(g["before"]^hits if g["ctrl"] else g["before"]|hits if g["shift"] else hits)
        self.area.queue_draw()

    def drag(self,_,e):
        if not self.gesture:return False
        self.track(e.x,e.y)
        if self.autoscroll is None:self.autoscroll=GLib.timeout_add(60,self.scroll_drag)
        return True

    def scroll_drag(self):
        if not self.gesture or not self.gesture["moved"]:
            self.autoscroll=None;return False
        x,y=self.gesture["last"];a=self.get_vadjustment()
        top,page=a.get_value(),a.get_page_size()
        delta=-25 if y-top<15 else 25 if y-top>page-15 else 0
        if delta:
            a.set_value(max(0,min(a.get_upper()-page,top+delta)))
            self.track(x,y+a.get_value()-top)
        return True

    def cancel_drag(self):
        if self.autoscroll is not None:
            GLib.source_remove(self.autoscroll);self.autoscroll=None
        self.gesture=None
        self.area.queue_draw()

    def release(self,_,e):
        if e.button!=1 or not self.gesture:return False
        self.track(e.x,e.y)
        g=self.gesture
        self.cancel_drag()
        if g["moved"] and g["reorder"]:
            self.on_reorder(self.indices(),g.get("target",len(self.frames)))
        elif g["moved"] and self.selected:self.anchor=min(self.selected)
        return True
