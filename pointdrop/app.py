"""Native GTK 3 desktop front end for Linux Mint/Xfce."""
import io, os, sys, json
from collections import OrderedDict
import cairo
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from gi.repository import Gtk,Gdk,GdkPixbuf,GLib,Pango
from PIL import Image,ImageDraw,ImageEnhance
from .core import LANCZOS, Library, ROLES, load_image, canvas_image, suggest_hotspot, apply, encode_xcursor, map_hotspot, trim_transparency, polygon_cutout, EditHistory, erase_stroke, atomic_json, cleanup_generated_themes, refresh_system_cursors, xfce_get

from .viewport import Viewport, image_point, brush_radius
from .reactive import ReactiveProject, ReactiveController, MAX_FRAMES, MAX_SIZE, MAX_ROLES, read_gif
from .frame_grid import FrameGrid
from .deferred_paned import DeferredPaned
from .portable import PACKAGE_SUFFIXES, export_animation, import_animation, with_suffix
from .appearance import style, install_appearance, set_dark, navigation_button
from . import __version__
from .profile import ProfileLock

CUTOUT_MODES=("Cut out to keep","Cut out to remove")

def button(text,callback,primary=False):
    b=style(Gtk.Button(label=text),"pd-action")
    if primary:style(b,"pd-primary")
    b.connect("clicked",lambda *_:callback()); return b
def label(text):
    l=Gtk.Label(label=text); l.set_xalign(0); return l
def heading(text):
    return style(label(text),"pd-heading")
def muted(text):
    return style(label(text),"pd-muted")
def preview_card(title,image):
    box=style(vbox(label(title),image),"pd-preview")
    box.set_spacing(4);box.set_border_width(4)
    return box
def pixbuf(im):
    # Avoid PNG encoding/decoding on every eraser stroke.
    rgba=im if im.mode=="RGBA" else im.convert("RGBA")
    raw=GLib.Bytes.new(rgba.tobytes())
    return GdkPixbuf.Pixbuf.new_from_bytes(raw,GdkPixbuf.Colorspace.RGB,True,8,rgba.width,rgba.height,rgba.width*4)
def scrolled(child):
    s=Gtk.ScrolledWindow(); s.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC); s.add(child); return s
def hbox(*widgets):
    box=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8)
    for w in widgets: box.pack_start(w,False,False,0)
    return box
def vbox(*widgets):
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
    for w in widgets: box.pack_start(w,False,False,0)
    return box

class ThumbnailCache:
    """Small LRU of display-size pixels; never cache full-resolution masters."""
    def __init__(self,limit=128):
        self.limit=limit;self.entries=OrderedDict()
    def get(self,key,loader):
        if key in self.entries:self.entries.move_to_end(key);return self.entries[key]
        value=loader();self.entries[key]=value
        if len(self.entries)>self.limit:self.entries.popitem(last=False)
        return value

def checkerboard(cr,x,y,w,h):
    """Repeat one 24px tile instead of drawing hundreds of individual squares."""
    tile=cairo.ImageSurface(cairo.FORMAT_RGB24,24,24)
    ctx=cairo.Context(tile);ctx.set_source_rgb(.85,.85,.85);ctx.paint()
    ctx.set_source_rgb(.68,.68,.68);ctx.rectangle(12,0,12,12);ctx.rectangle(0,12,12,12);ctx.fill()
    pattern=cairo.SurfacePattern(tile);pattern.set_extend(cairo.EXTEND_REPEAT);pattern.set_filter(cairo.FILTER_NEAREST)
    cr.save();cr.rectangle(x,y,w,h);cr.clip();cr.translate(x,y)
    cr.set_source(pattern);cr.paint();cr.restore()

class Editor(Gtk.DrawingArea):
    def __init__(self, app):
        super().__init__();self.app=app;self.set_size_request(300,120)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK|Gdk.EventMask.SCROLL_MASK|Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.connect("draw",self.draw)
        self.connect("button-press-event",self.press)
        self.connect("button-release-event",self.release)
        self.connect("motion-notify-event",self.motion)
        self.connect("leave-notify-event",self.leave)
        self.connect("scroll-event",self.scroll)
        self.start=None;self.end=None;self.geometry=None;self.outline=[];self.hover=None
        self.render_cache=None;self.view=Viewport();self.pan_drag=None
    def invalidate(self):
        self.render_cache=None
        self.queue_draw()
    def reset(self,keep_view=False):
        self.start=self.end=self.hover=self.pan_drag=None;self.outline=[];self.geometry=None
        if not keep_view:self.view.fit()
        self.invalidate();self.app.update_zoom_label()
    def fit(self):
        self.view.fit();self.hover=None;self.queue_draw();self.app.update_zoom_label()
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height()
        dark=self.app.dark
        cr.set_source_rgb(*((.10,.14,.12) if dark else (.90,.93,.90)));cr.paint()
        if self.app.source is None:
            self.geometry=None
            border=(.35,.49,.39) if dark else (.54,.69,.56)
            foreground=(.80,.88,.81) if dark else (.25,.37,.28)
            accent=(.57,.79,.62) if dark else (.21,.45,.28)
            cr.set_source_rgb(*border);cr.set_line_width(1.3);cr.set_dash([6,5])
            inset=12;cr.rectangle(inset+.5,inset+.5,max(0,w-2*inset-1),max(0,h-2*inset-1));cr.stroke();cr.set_dash([])
            center=w/2;baseline=h/2+(22 if h>=165 else 0)
            if h>=165:
                cy=h/2-29;cr.set_source_rgb(*accent);cr.set_line_width(2)
                cr.move_to(center,cy-17);cr.line_to(center,cy+10)
                cr.move_to(center-9,cy+1);cr.line_to(center,cy+10);cr.line_to(center+9,cy+1)
                cr.move_to(center-17,cy+12);cr.line_to(center-17,cy+19);cr.line_to(center+17,cy+19);cr.line_to(center+17,cy+12);cr.stroke()
            cr.set_source_rgb(*foreground);cr.select_font_face("Sans");cr.set_font_size(17)
            text="Drop an image here";e=cr.text_extents(text);cr.move_to(center-e.width/2,baseline);cr.show_text(text)
            if h>=120:
                cr.set_font_size(12);text="or choose Browse or Paste image";e=cr.text_extents(text)
                cr.move_to(center-e.width/2,baseline+22);cr.show_text(text)
            return
        if self.render_cache is None:
            # Cache only the master-resolution pixbuf, not an enlarged bitmap.
            self.render_cache=pixbuf(self.app.editor_image())
        iw,ih=self.render_cache.get_width(),self.render_cache.get_height()
        x,y,ww,hh,_,_=self.view.geometry(w,h,iw,ih)
        self.geometry=(x,y,ww,hh,iw,ih)
        # Cairo clips the repeated tile to the visible canvas automatically.
        checkerboard(cr,x,y,ww,hh)
        cr.save();cr.rectangle(x,y,ww,hh);cr.clip();cr.translate(x,y);cr.scale(ww/iw,hh/ih)
        Gdk.cairo_set_source_pixbuf(cr,self.render_cache,0,0);cr.paint();cr.restore()
        mode=self.app.mode.get_active_text()
        if mode=="Click point":
            hx,hy=self.app.hotspot;size=self.app.target_size()
            hx=x+(hx+.5)*ww/size;hy=y+(hy+.5)*hh/size
            cr.set_source_rgb(.9,.2,.2);cr.set_line_width(2)
            cr.move_to(hx-9,hy);cr.line_to(hx+9,hy);cr.move_to(hx,hy-9);cr.line_to(hx,hy+9);cr.stroke()
        if self.start and self.end and mode=="Crop":
            a,b=self.start;c,d=self.end;cr.set_source_rgb(.2,.8,.55);cr.set_line_width(2)
            cr.rectangle(x+min(a,c)*ww/iw,y+min(b,d)*hh/ih,abs(a-c)*ww/iw,abs(b-d)*hh/ih);cr.stroke()
        if self.outline and mode in CUTOUT_MODES:
            coords=[(x+(a+.5)*ww/iw,y+(b+.5)*hh/ih) for a,b in self.outline]
            cr.set_source_rgb(.15,.95,.6);cr.set_line_width(2)
            cr.move_to(*coords[0])
            for point in coords[1:]:cr.line_to(*point)
            cr.stroke()
            if self.hover is not None:
                a,b=self.hover;cr.set_dash([4,4]);cr.move_to(*coords[-1]);cr.line_to(x+(a+.5)*ww/iw,y+(b+.5)*hh/ih);cr.line_to(*coords[0]);cr.stroke();cr.set_dash([])
            for xx,yy in coords:
                cr.arc(xx,yy,3,0,6.29);cr.fill()
        if mode=="Erase" and self.hover is not None:
            a,b=self.hover;radius=self.brush_radius()
            xx=x+(a+.5)*ww/iw;yy=y+(b+.5)*hh/ih
            # The ring represents the actual source-pixel brush footprint.
            cr.save();cr.translate(xx,yy);cr.scale(ww/iw,hh/ih)
            cr.arc(0,0,radius+.5,0,6.283);cr.restore()
            cr.set_source_rgba(0,0,0,.9);cr.set_line_width(3);cr.stroke_preserve()
            cr.set_source_rgba(1,1,1,.95);cr.set_line_width(1.3);cr.stroke()
    def brush_radius(self):return brush_radius(self.geometry,self.app.brush.get_value())
    def point(self,e,clamp=False):return image_point(self.geometry,e.x,e.y,clamp)
    def scroll(self,_,e):
        if self.app.source is None or not(self.geometry and e.state&Gdk.ModifierType.CONTROL_MASK):return False
        if e.direction==Gdk.ScrollDirection.UP:factor=1.2
        elif e.direction==Gdk.ScrollDirection.DOWN:factor=1/1.2
        elif e.direction==Gdk.ScrollDirection.SMOOTH:
            ok,dx,dy=e.get_scroll_deltas()
            if not ok or not dy:return True
            factor=1.2**(-dy)
        else:return True
        _,_,_,_,iw,ih=self.geometry
        self.geometry=self.view.zoom_at(factor,e.x,e.y,self.get_allocated_width(),self.get_allocated_height(),iw,ih)
        self.hover=self.point(e);self.queue_draw();self.app.update_zoom_label();return True
    def press(self,_,e):
        if self.app.source is None:return
        mode=self.app.mode.get_active_text()
        if e.button==3:
            self.start=self.end=None;self.app.undo();return True
        if e.button==2:
            self.pan_drag=(e.x,e.y,self.view.pan_x,self.view.pan_y);return True
        if e.button!=1:return
        p=self.point(e)
        if p is None:return
        if mode=="Click point":
            next_hotspot=map_hotspot(p,self.geometry[4],self.app.target_size())
            if next_hotspot!=self.app.hotspot and self.app.push():
                self.app.hotspot=next_hotspot;self.app.refresh(False)
        elif mode=="Crop":self.start=self.end=p;self.queue_draw()
        elif mode in CUTOUT_MODES:
            # Apply is always explicit; ignore the extra double-press event.
            if e.type!=Gdk.EventType.DOUBLE_BUTTON_PRESS:
                if not self.outline or self.outline[-1]!=p:self.outline.append(p)
                self.app.update_undo_controls();self.queue_draw()
        elif mode=="Erase":
            if self.app.push():
                self.start=p;self.hover=p;self.app.erase(p,self.brush_radius())
    def motion(self,_,e):
        if self.pan_drag is not None:
            x,y,px,py=self.pan_drag;self.view.pan_x=px+e.x-x;self.view.pan_y=py+e.y-y;self.hover=None;self.queue_draw();return True
        mode=self.app.mode.get_active_text()
        p=self.point(e,clamp=self.start is not None)
        self.hover=p
        if self.start is not None and p is not None:
            if mode=="Crop":self.end=p
            elif mode=="Erase":self.app.erase(p,self.brush_radius(),self.start);self.start=p
        self.queue_draw()
    def release(self,_,e):
        if e.button==2:self.pan_drag=None;return True
        if e.button!=1:return
        if self.start is not None and self.app.mode.get_active_text()=="Crop":
            p=self.point(e,clamp=True) or self.end
            if p is not None:
                a,b=self.start;c,d=p
                if abs(a-c)>1 and abs(b-d)>1:self.app.replace_source(self.app.source.crop((min(a,c),min(b,d),max(a,c)+1,max(b,d)+1)))
        if self.start is not None and self.app.mode.get_active_text()=="Erase":
            self.app.flush_preview()
        self.start=self.end=None;self.queue_draw()
    def leave(self,_,e):
        self.hover=None;self.queue_draw()

class PointDrop(Gtk.Window):
    def __init__(self):
        super().__init__(title=f"Point Drop · Linux v{__version__}"); self.set_default_size(980,680); self.set_size_request(890,575)
        self.lib=Library();self.reactive_project=ReactiveProject(self.lib.path);self.reactive_ctl=ReactiveController(self.reactive_project);self.source=None;self.history=EditHistory();self.edit_key=None;self.hotspot=(0,0);self.last_size=48;self.quick_window=None;self.dark=True
        self.preview_timer=None;self.thumbnails=ThumbnailCache()
        self.ui_path=self.lib.path/"ui.json"
        try:self.ui_prefs=json.loads(self.ui_path.read_text())
        except (OSError,ValueError):self.ui_prefs={}
        if not isinstance(self.ui_prefs,dict):self.ui_prefs={}
        icon=Path(__file__).with_name("icons")/"pointdrop.png"
        if icon.is_file():self.set_icon_from_file(str(icon))
        self.appearance_provider=install_appearance(self)
        set_dark(self,True)
        outer=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=0);self.add(outer)
        sidebar=style(Gtk.Box(orientation=Gtk.Orientation.VERTICAL),"pd-sidebar")
        side=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6);side.set_size_request(155,-1);side.set_border_width(10)
        sidebar.pack_start(side,True,True,0);outer.pack_start(sidebar,False,False,0)
        brand=Gtk.Box(spacing=8)
        if icon.is_file():brand.pack_start(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon),30,30,True)),False,False,0)
        brand.pack_start(style(label("Point Drop"),"pd-brand"),True,True,0)
        side.pack_start(brand,False,False,12)
        self.stack=Gtk.Stack();self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE);self.stack.set_transition_duration(120);outer.pack_start(self.stack,True,True,0)
        self.nav_buttons={}
        for name,title,nav_icon in [("create","Create","document-new-symbolic"),("library","My cursors","folder-symbolic"),("roles","Cursor roles","input-mouse-symbolic"),("reactive","Reactive","media-playback-start-symbolic"),("settings","Settings","preferences-system-symbolic")]:
            nav=navigation_button(title,nav_icon,lambda n=name:self.navigate(n));self.nav_buttons[name]=nav
            side.pack_start(nav,False,False,0)
        side.pack_end(muted("Offline · Linux\nv"+__version__),False,False,6)
        for n in ["create","library","roles","reactive","settings"]:
            page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);page.set_border_width(16)
            # Scroll the longer reactive/settings layouts rather than increase
            # the entire application's minimum size on small laptop displays.
            if n=="settings":
                shell=scrolled(page);shell.set_min_content_height(120);self.stack.add_named(shell,n)
            else:self.stack.add_named(page,n)
            setattr(self,n+"_page",page)
        self.build_create();self.build_library();self.build_roles();self.build_reactive();self.build_settings();self.navigate("create")
        self.connect("destroy",self.on_destroy)
        self.connect("key-press-event",self.key_pressed)
    def message(self,msg,error=False):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.ERROR if error else Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text=str(msg));d.run();d.destroy()
    def attempt(self,fn):
        try:return fn()
        except Exception as exc:self.message(exc,True)
    def choose(self,title,save=False,default=None):
        d=Gtk.FileChooserDialog(title=title,parent=self,action=Gtk.FileChooserAction.SAVE if save else Gtk.FileChooserAction.OPEN)
        d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Save" if save else "Open",Gtk.ResponseType.OK)
        if save:d.set_do_overwrite_confirmation(True);d.set_current_name(default or "cursor")
        p=d.get_filename() if d.run()==Gtk.ResponseType.OK else None;d.destroy();return p
    def navigate(self,n):
        if n!="reactive":self.frame_grid.cancel_drag()
        if n=="reactive":self.update_reactive()
        if n=="library":self.update_library()
        if n=="roles":self.update_roles()
        self.stack.set_visible_child_name(n)
        for name,nav in self.nav_buttons.items():
            context=nav.get_style_context()
            if name==n:context.add_class("pd-current")
            else:context.remove_class("pd-current")
    def on_destroy(self,*_):
        self.cancel_preview()
        self.reactive_project.discard_history()
        try:
            self.ui_prefs["editor_split"]=self.editor_split.get_position()
            atomic_json(self.ui_path,self.ui_prefs)
        except OSError:pass
        self.history.close();Gtk.main_quit()
    def key_pressed(self,_,event):
        if event.state&Gdk.ModifierType.CONTROL_MASK and event.keyval in (Gdk.KEY_z,Gdk.KEY_Z):
            page=self.stack.get_visible_child_name()
            if page=="reactive":self.reactive_undo();return True
            if page=="create":self.undo();return True
        return False
    def build_create(self):
        p=self.create_page
        self.edit_title=heading("Create a new cursor");self.edit_title.set_ellipsize(Pango.EllipsizeMode.END)
        head=Gtk.Box(spacing=8);head.pack_start(self.edit_title,True,True,0);self.zoom_label=muted("100%");head.pack_start(self.zoom_label,False,False,0);head.pack_start(button("Fit view",lambda:self.editor.fit()),False,False,0);head.pack_start(button("New cursor",self.new_cursor),False,False,0);p.pack_start(head,False,False,0)
        self.editor=Editor(self);self.editor.drag_dest_set(Gtk.DestDefaults.ALL,[Gtk.TargetEntry.new("text/uri-list",0,0)],Gdk.DragAction.COPY)
        self.editor.connect("drag-data-received",self.drop)
        self.editor_split=style(Gtk.Paned(orientation=Gtk.Orientation.VERTICAL),"pd-split")
        self.editor_split.set_wide_handle(True)
        self.editor_split.pack1(self.editor,resize=True,shrink=False)
        tools_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
        tools_scroll=scrolled(tools_box);tools_scroll.set_min_content_height(130)
        self.editor_split.pack2(tools_scroll,resize=False,shrink=False)
        self.deferred_split=DeferredPaned(self.editor_split)
        p.pack_start(self.deferred_split,True,True,0)
        position=self.ui_prefs.get("editor_split",300)
        self.editor_split.set_position(max(120,position) if type(position)==int else 300)
        p=tools_box
        self.name=Gtk.Entry();self.name.set_placeholder_text("Cursor name")
        self.size=Gtk.ComboBoxText()
        for size in (16,24,32,48,64,96,128,192,256):self.size.append_text(str(size))
        self.size.set_active(3);self.size.connect("changed",lambda *_:self.resize_cursor())
        self.mode=Gtk.ComboBoxText()
        for mode in ("Click point","Crop","Erase",*CUTOUT_MODES):self.mode.append_text(mode)
        self.mode.set_active(0);self.mode.connect("changed",lambda *_:self.mode_changed())
        self.status=muted("Choose or drop a local image to begin.");self.status.set_line_wrap(True)
        self.undo_button=button("Undo (0)",self.undo);self.undo_button.set_sensitive(False)
        p.pack_start(hbox(button("Browse",self.browse),button("Paste image",self.paste),self.undo_button,button("Rotate",self.rotate),button("Enhance",self.enhance)),False,False,0)
        p.pack_start(hbox(label("Size"),self.size,label("Tool"),self.mode,button("Auto click point",lambda:self.refresh()),button("Trim",self.trim)),False,False,0)
        self.brush=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,4,120,2)
        self.brush.set_value(30);self.brush.set_digits(0);self.brush.set_size_request(140,-1)
        self.brush.set_tooltip_text("Eraser diameter in editor screen pixels.")
        self.brush.connect("value-changed",lambda *_:self.editor.queue_draw())
        self.brush_row=hbox(label("Eraser diameter (px)"),self.brush)
        p.pack_start(self.brush_row,False,False,0)
        self.outline_button=button("Apply",self.finish_outline,primary=True)
        self.cancel_outline=button("Clear",self.clear_outline)
        self.outline_row=hbox(self.outline_button,self.cancel_outline)
        p.pack_start(self.outline_row,False,False,0)
        self.help_text=muted("Click the desired hotspot on the full-resolution image.")
        self.help_text.set_line_wrap(True);p.pack_start(self.help_text,False,False,0)
        self.save_button=button("Save cursor",self.save_cursor,primary=True)
        self.copy_button=button("Save as copy",lambda:self.save_cursor(True));self.copy_button.set_sensitive(False)
        row=Gtk.Box(spacing=8);row.pack_start(self.name,True,True,0);row.pack_start(self.save_button,False,False,0);row.pack_start(self.copy_button,False,False,0);row.pack_start(button("Export Xcursor",self.export_xcursor),False,False,0);p.pack_start(row,False,False,0)
        p.pack_start(self.status,False,False,0)
        self.preview=Gtk.Image();self.preview.set_size_request(96,96)
        self.preview_title=muted("Actual-size preview")
        self.detail=Gtk.CheckButton(label="Small cursor detail");self.detail.set_active(True);self.detail.connect("toggled",lambda *_:self.refresh(False))
        p.pack_start(hbox(self.preview_title,self.preview,self.detail),False,False,0)
        # no_show_all stops hidden tool-specific controls being revealed by Window.show_all.
        self.brush_row.show_all();self.outline_row.show_all()
        self.brush_row.set_no_show_all(True);self.outline_row.set_no_show_all(True)
        self.mode_changed()
    def update_zoom_label(self):
        if hasattr(self,"zoom_label"):self.zoom_label.set_text(f"{round(self.editor.view.zoom*100)}%")
    def target_size(self):return int(self.size.get_active_text())
    def editor_image(self):
        if self.source is None:return None
        return canvas_image(self.source,max(512,max(self.source.size))) if self.mode.get_active_text()=="Click point" else self.source
    def resize_cursor(self):
        new_size=self.target_size();self.hotspot=map_hotspot(self.hotspot,self.last_size,new_size);self.last_size=new_size
        self.refresh(False)
    def mode_changed(self):
        self.editor.reset(keep_view=True)
        mode=self.mode.get_active_text()
        tips={"Click point":"Click the desired hotspot on the full-resolution image.","Crop":"Drag a box around the area to keep.","Erase":"Set the brush size, then drag. The white ring shows what will be erased.","Cut out to keep":"Click points around the area to keep, then Apply.","Cut out to remove":"Click points around the area to erase, then Apply."}
        self.help_text.set_text(tips.get(mode,"")+"  Ctrl+scroll to zoom; middle-drag to pan; right-click to undo.")
        self.brush_row.set_visible(mode=="Erase")
        self.outline_row.set_visible(mode in CUTOUT_MODES)
        self.update_undo_controls()
    def update_undo_controls(self):
        count=len(self.history)
        points=len(self.editor.outline) if self.mode.get_active_text() in CUTOUT_MODES else 0
        self.undo_button.set_label(f"Undo ({count})" if not points else f"Undo point ({points})")
        self.undo_button.set_sensitive(count>0 or points>0)
        self.outline_button.set_sensitive(points>=3);self.cancel_outline.set_sensitive(points>0)
    def replace_source(self,result):
        if not self.push():return
        self.source=result;self.editor.reset();self.refresh();self.update_undo_controls()
    def clear_outline(self):
        self.editor.outline=[];self.editor.queue_draw();self.update_undo_controls()
    def finish_outline(self):
        if self.source is None or len(self.editor.outline)<3:return
        def work():
            keep=self.mode.get_active_text()==CUTOUT_MODES[0]
            result=polygon_cutout(self.source,self.editor.outline,keep)
            if keep:self.replace_source(result)
            elif self.push():
                # Remove keeps source dimensions and click point.
                self.source=result;self.editor.reset(keep_view=True);self.refresh(False);self.update_undo_controls()
        self.attempt(work)
    def trim(self):
        if self.source is not None:self.attempt(lambda:self.replace_source(trim_transparency(self.source)))
    def push(self):
        if self.source is None:return False
        try:self.history.push(self.source,self.hotspot,self.target_size())
        except OSError as exc:
            self.message("Unable to record Undo history; edit was not applied. "+str(exc),True);return False
        self.update_undo_controls();return True
    def undo(self):
        if self.mode.get_active_text() in CUTOUT_MODES and self.editor.outline:
            self.editor.outline.pop();self.editor.queue_draw();self.update_undo_controls();return
        if len(self.history):
            def work():
                self.source,hotspot,size=self.history.pop()
                self.hotspot=map_hotspot(hotspot,size,self.target_size()) if size!=self.target_size() else hotspot
                self.editor.reset(keep_view=True);self.refresh(False);self.update_undo_controls()
            self.attempt(work)
    def set_edit_target(self,key):
        self.edit_key=key
        if key:
            meta=self.lib.data["items"][key]
            self.edit_title.set_text(f"Editing: {meta['name']} · revision {meta.get('revision',1)}")
            self.save_button.set_label("Save changes");self.copy_button.set_sensitive(True)
        else:
            self.edit_title.set_text("Create a new cursor")
            self.save_button.set_label("Save cursor");self.copy_button.set_sensitive(False)
    def new_cursor(self):
        self.cancel_preview()
        self.history.clear();self.source=None;self.editor.reset()
        self.set_edit_target(None);self.name.set_text("");self.mode.set_active(0);self.hotspot=(0,0)
        self.preview.clear();self.status.set_text("Choose or drop a local image to begin.")
        self.update_undo_controls()
    def load_new(self,im,name):
        self.new_cursor();self.source=im;self.source.thumbnail((1600,1600),LANCZOS);self.name.set_text(name);self.refresh()
    def open(self,path):
        self.load_new(load_image(path),Path(path).stem)
    def browse(self):
        path=self.choose("Choose an image")
        if path:self.attempt(lambda:self.open(path))
    def drop(self,_,context,x,y,data,info,time):
        uris=data.get_uris();success=False
        if uris:
            try:
                path,host=GLib.filename_from_uri(uris[0])
                if host and host!="localhost":raise ValueError("Choose a local image.")
                self.open(path);success=True
            except Exception as e:self.message(e,True)
        Gtk.drag_finish(context,success,False,time)
    def paste(self):
        cb=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD);p=cb.wait_for_image()
        if not p:return self.message("No image found on clipboard.")
        ok,raw=p.save_to_bufferv("png",[],[])
        if ok:self.attempt(lambda:self.load_new(load_image(io.BytesIO(raw)),"Clipboard image"))
    def cancel_preview(self):
        if self.preview_timer is not None:
            GLib.source_remove(self.preview_timer);self.preview_timer=None
    def _preview_tick(self):
        self.preview_timer=None
        self.refresh_preview(False)
        return False
    def queue_preview(self):
        # Every stroke still modifies the source immediately; only the small
        # secondary preview is limited to 25 updates/sec during a drag.
        if self.preview_timer is None:self.preview_timer=GLib.timeout_add(40,self._preview_tick)
    def flush_preview(self):
        if self.preview_timer is not None:
            self.cancel_preview();self.refresh_preview(False)
    def refresh(self,auto=True):
        self.cancel_preview()
        self.refresh_preview(auto)
        self.editor.invalidate()
    def refresh_preview(self,auto=True):
        if self.source is None:return
        image=canvas_image(self.source,self.target_size(),self.detail.get_active())
        if auto:self.hotspot=suggest_hotspot(image)
        preview=image.copy();preview.thumbnail((96,96),LANCZOS)
        self.preview_title.set_text("Actual-size preview" if image.width<=96 else "Scaled preview (96 px)")
        self.preview.set_from_pixbuf(pixbuf(preview))
        warning=" • Large cursors may be limited by display hardware." if image.width>96 else ""
        self.status.set_text(f"{image.width} × {image.height} px · click point {self.hotspot[0]}, {self.hotspot[1]}"+warning)
    def rotate(self):
        if self.source is not None:self.replace_source(self.source.rotate(-90,expand=True))
    def enhance(self):
        if self.source is not None:self.replace_source(ImageEnhance.Sharpness(ImageEnhance.Contrast(self.source).enhance(1.12)).enhance(1.4))
    def erase(self,p,radius,previous=None):
        if self.source is None:return
        erase_stroke(self.source,p,radius,previous);self.editor.invalidate();self.queue_preview()
    def cursor(self):
        if self.source is None:raise ValueError("Import an image first.")
        im=canvas_image(self.source,self.target_size(),self.detail.get_active())
        if not im.getchannel("A").getbbox():raise ValueError("The cursor is completely transparent.")
        return im
    def save_cursor(self,as_copy=False):
        def work():
            im=self.cursor();name=self.name.get_text();detail=self.detail.get_active()
            if self.edit_key and not as_copy:
                key=self.lib.update(self.edit_key,name,im,self.hotspot,self.source,detail)
                self.message("Changes saved to the existing cursor. Its role assignments are unchanged. Reapply checked roles to refresh an active pointer.")
            else:
                if as_copy:name=(name.strip() or "Untitled")+" copy"
                key=self.lib.add(name,im,self.hotspot,self.source,detail)
                self.message("Cursor copy saved." if as_copy else "Cursor saved. Assign it to a role in Cursor roles.")
            self.name.set_text(self.lib.data["items"][key]["name"])
            self.set_edit_target(key);self.navigate("library")
        self.attempt(work)
    def export_xcursor(self):
        def work():
            im=self.cursor();p=self.choose("Export native cursor",True,"cursor.xcursor")
            if p:Path(p).write_bytes(encode_xcursor([(im,self.hotspot,0)]))
        self.attempt(work)
    def build_library(self):
        p=self.library_page;p.pack_start(heading("My cursors"),False,False,0)
        self.listbox=style(Gtk.ListBox(),"pd-list");self.listbox.set_selection_mode(Gtk.SelectionMode.NONE);p.pack_start(scrolled(self.listbox),True,True,0)
        self.favorites=Gtk.CheckButton(label="Favorites only");self.favorites.connect("toggled",lambda *_:self.update_library())
        p.pack_start(hbox(self.favorites,button("Import package",self.import_pack),button("Export set",self.export_pack)),False,False,0)
        zone=Gtk.EventBox();zone.set_size_request(-1,76)
        content=style(Gtk.Box(spacing=12),"pd-drop");content.set_border_width(10);zone.add(content)
        icon=Path(__file__).with_name("icons")/"application-x-pointdrop.png"
        if icon.exists():
            content.pack_start(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon),48,48,True)),False,False,0)
        content.pack_start(label("Drop a Point Drop package here"),True,True,0)
        content.pack_start(button("Browse packages",self.import_pack),False,False,0)
        zone.drag_dest_set(Gtk.DestDefaults.ALL,[Gtk.TargetEntry.new("text/uri-list",0,0)],Gdk.DragAction.COPY)
        zone.connect("drag-data-received",self.drop_package);p.pack_start(zone,False,False,0)
    def update_library(self):
        for row in self.listbox.get_children():self.listbox.remove(row)
        for key,meta in self.lib.data["items"].items():
            if self.favorites.get_active() and not meta["favorite"]:continue
            def load_thumbnail():
                im=self.lib.image(key);im.thumbnail((48,48));return pixbuf(im)
            # Revision plus file timestamp invalidates a thumbnail after editing.
            unavailable=False
            try:
                stamp=(self.lib.images/(key+".png")).stat().st_mtime_ns
                icon=self.thumbnails.get((key,meta.get("revision",1),stamp),load_thumbnail)
                preview=Gtk.Image.new_from_pixbuf(icon)
            except (OSError,ValueError,Image.DecompressionBombError):
                unavailable=True
                preview=Gtk.Image.new_from_icon_name("image-missing-symbolic",Gtk.IconSize.DIALOG)
            row=style(Gtk.Box(spacing=6),"pd-card");row.set_border_width(4);row.pack_start(preview,False,False,4)
            name_label=label(meta["name"]);name_label.set_ellipsize(Pango.EllipsizeMode.END);name_label.set_tooltip_text(meta["name"])
            info=vbox(name_label,muted("Image unavailable" if unavailable else f"{meta['size']} px · rev {meta.get('revision',1)}"));info.set_spacing(3)
            row.pack_start(info,True,True,0)
            row.pack_start(button("★" if meta["favorite"] else "☆",lambda k=key:self.favorite(k)),False,False,0)
            for title,fn in [("Edit",self.edit),("Rename",self.rename),("Duplicate",self.duplicate),("Export",self.export_one),("Delete",self.delete)]:
                row.pack_start(button(title,lambda k=key,f=fn:self.attempt(lambda:f(k))),False,False,0)
            self.listbox.add(row)
        if not self.listbox.get_children():self.listbox.add(label("No saved cursors yet."))
        self.listbox.show_all()
    def favorite(self,key):
        m=self.lib.data["items"][key];m["favorite"]=not m["favorite"];self.lib.save();self.update_library()
    def edit(self,key):
        m=self.lib.data["items"][key];source=self.lib.master(key)
        self.history.clear();self.editor.reset();self.source=source
        self.name.set_text(m["name"]);self.set_edit_target(key)
        sizes=(16,24,32,48,64,96,128,192,256)
        self.size.set_active(sizes.index(m["size"]) if m["size"] in sizes else 3)
        self.detail.set_active(m.get("detail",True));self.mode.set_active(0)
        self.hotspot=tuple(m["hotspot"]);self.refresh(False);self.update_undo_controls();self.navigate("create")
    def rename(self,key):
        d=Gtk.Dialog(title="Rename cursor",transient_for=self,modal=True);d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Save",Gtk.ResponseType.OK);e=Gtk.Entry();e.set_text(self.lib.data["items"][key]["name"]);d.get_content_area().add(e);d.show_all()
        if d.run()==Gtk.ResponseType.OK and e.get_text().strip():self.lib.data["items"][key]["name"]=self.lib.unique_name(e.get_text(),exclude=key);self.lib.save()
        d.destroy();self.update_library()
    def duplicate(self,key):
        m=self.lib.data["items"][key];self.lib.add(m["name"]+" copy",self.lib.image(key),m["hotspot"],self.lib.master(key),m.get("detail",True));self.update_library()
    def delete(self,key):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.YES_NO,text="Delete this cursor from the collection?");answer=d.run();d.destroy()
        if answer==Gtk.ResponseType.YES:
            if key==self.edit_key:self.new_cursor()
            self.lib.delete(key);self.update_library()
    def import_pack(self):
        p=self.choose("Import Point Drop package")
        if p:self.attempt(lambda:self.import_package_path(p))
    def import_package_path(self,path):
        path=Path(path)
        if path.suffix.lower() not in PACKAGE_SUFFIXES or not path.is_file():raise ValueError("Choose a local .pdrop, .pdropset or .pdropanime file.")
        if path.suffix.lower()==".pdropanime":
            if self.reactive_project.data["frames"]:
                d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.YES_NO,text="Replace the current reactive configuration? Saved cursors are retained. The imported animation will not activate automatically.")
                answer=d.run();d.destroy()
                if answer!=Gtk.ResponseType.YES:return False
            count=import_animation(self.reactive_project,self.lib,path)
            self.reactive_ctl.stop()
            self.reactive_role_changing=True
            try:
                for r,c in self.reactive_role_checks.items():c.set_active(r in self.reactive_project.selected_roles())
            finally:self.reactive_role_changing=False
            self.update_role_summary();self.speed_scale.set_value(self.reactive_project.data["speed"])
            self.navigate("reactive");self.message(f"Imported {count} reactive frame(s). Enable reactive pointer manually to use them.")
        else:
            count=self.lib.import_pack(path)
            self.navigate("library");self.message(f"Imported {count} cursor(s).")
        return True
    def drop_package(self,_,context,x,y,data,info,time):
        success=False
        try:
            uris=data.get_uris() or []
            if len(uris)!=1:raise ValueError("Drop one Point Drop package at a time.")
            path,host=GLib.filename_from_uri(uris[0])
            if host and host!="localhost":raise ValueError("Choose a local Point Drop file.")
            success=self.import_package_path(path)
        except Exception as exc:self.message(exc,True)
        Gtk.drag_finish(context,success,False,time)
    def export_pack(self):
        p=self.choose("Export cursor set",True,"pointdrop-collection.pdropset")
        if p:self.attempt(lambda:self.lib.export(with_suffix(p,".pdropset")))
    def export_one(self,key):
        p=self.choose("Export cursor package",True,"cursor.pdrop")
        if p:self.lib.export(with_suffix(p,".pdrop"),[key])
    def build_roles(self):
        p=self.roles_page;p.pack_start(heading("Cursor roles"),False,False,0)
        p.pack_start(muted("Choose an image for each system cursor."),False,False,0)
        self.roles_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6);p.pack_start(scrolled(self.roles_box),True,True,0)
        p.pack_start(hbox(button("Apply checked roles",self.activate,primary=True),button("Restore original",self.restore),button("Quick panel",self.quick_panel)),False,False,0)
        self.role_status=muted("Changes may require reopening applications or signing out and in.");self.role_status.set_line_wrap(True);p.pack_start(self.role_status,False,False,0)
    def update_roles(self):
        for child in self.roles_box.get_children():self.roles_box.remove(child)
        self.checks={};self.combos={}
        for role in ROLES:
            row=style(Gtk.Box(spacing=10),"pd-card");row.set_border_width(4);check=Gtk.CheckButton(label=role);check.set_size_request(165,-1);combo=Gtk.ComboBoxText();combo.append("","System default")
            for key,meta in self.lib.data["items"].items():combo.append(key,f"{meta['name']} · {meta['size']} px · rev {meta.get('revision',1)}")
            current=self.lib.data["roles"].get(role,"");combo.set_active_id(current);check.set_active(bool(current) and bool(self.lib.data.get("active")) and role in self.lib.data.get("enabled",[]));self.checks[role]=check;self.combos[role]=combo
            combo.connect("changed",lambda c,r=role,ch=check:(self.lib.assign(r,c.get_active_id() or None),ch.set_active(bool(c.get_active_id()))))
            row.pack_start(check,False,False,0);row.pack_start(combo,True,True,0);self.roles_box.pack_start(row,False,False,0)
        self.roles_box.show_all()
    def apply_cursor_theme(self,enabled):
        target=apply(self.lib,enabled)
        warning=refresh_system_cursors(target)
        removed=cleanup_generated_themes(target) if xfce_get()==target else 0
        message=f"XFCE cursor theme: {target}.\nRemoved {removed} unused Point Drop themes."
        if warning:message+="\n"+warning
        else:message+="\nSome applications with custom cursors may still need reopening."
        return message
    def activate(self):
        def work():
            enabled={r for r,c in self.checks.items() if c.get_active()}
            self.reactive_ctl.stop();message=self.apply_cursor_theme(enabled)
            self.update_roles();self.message(message)
        self.attempt(work)
    def restore(self):
        def work():
            self.reactive_ctl.stop();message=self.apply_cursor_theme(set())
            self.update_roles();self.message("Original cursor settings restored.\n"+message)
        self.attempt(work)
    def clean_themes(self):
        self.attempt(lambda:self.message(f"Removed {cleanup_generated_themes(xfce_get())} unused Point Drop themes. Saved cursors were not touched."))
    def build_reactive(self):
        p=self.reactive_page
        p.set_spacing(7)
        p.pack_start(heading("Reactive cursor"),False,False,0)
        self.idle_combo=Gtk.ComboBoxText()
        self.idle_combo.connect("changed",lambda *_:self.reactive_idle_changed())
        row=Gtk.Box(spacing=8);row.pack_start(label("Released"),False,False,0)
        row.pack_start(self.idle_combo,True,True,0);p.pack_start(row,False,False,0)
        self.frame_summary=label("")
        self.speed_scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,25,200,25)
        self.speed_scale.set_digits(0);self.speed_scale.set_value(self.reactive_project.data["speed"])
        self.speed_scale.set_size_request(130,-1);self.speed_scale.connect("value-changed",lambda c:self.reactive_speed(c))
        row=Gtk.Box(spacing=8);row.pack_start(self.frame_summary,True,True,0)
        row.pack_start(label("Speed %"),False,False,0);row.pack_start(self.speed_scale,False,False,0);p.pack_start(row,False,False,0)
        self.frame_combo=Gtk.ComboBoxText()
        row=Gtk.Box(spacing=5);row.pack_start(self.frame_combo,True,True,0)
        for title,fn in (("Use only",self.reactive_set_pressed),("Append",self.reactive_add),("Images…",self.reactive_images),("GIF…",self.reactive_gif)):
            row.pack_start(button(title,fn),False,False,0)
        p.pack_start(row,False,False,0)
        self.frame_grid=FrameGrid(self.frame_selection,self.reactive_reorder,self.reactive_remove,self.reactive_timing)
        p.pack_start(self.frame_grid,True,True,0)
        self.frame_buttons={}
        row=Gtk.Box(spacing=4)
        for title,fn in (("Earlier",lambda:self.reactive_move(-1)),("Later",lambda:self.reactive_move(1)),
                         ("Timing…",self.reactive_timing),("All timing…",lambda:self.reactive_timing(True)),
                         ("Delete",self.reactive_remove),("Clear all",self.reactive_clear),("Undo",self.reactive_undo)):
            btn=button(title,fn);row.pack_start(btn,False,False,0);self.frame_buttons[title]=btn
        p.pack_start(row,False,False,0)
        self.reactive_role_checks={}
        self.reactive_role_menu=style(Gtk.MenuButton(label="Reactive roles"),"pd-action")
        pop=Gtk.Popover.new(self.reactive_role_menu)
        role_grid=Gtk.Grid(column_spacing=12,row_spacing=4);role_grid.set_border_width(12);pop.add(role_grid)
        for i,role in enumerate(ROLES):
            check=Gtk.CheckButton(label=role);check.set_active(role in self.reactive_project.selected_roles())
            self.reactive_role_checks[role]=check;role_grid.attach(check,i%2,i//2,1,1)
            check.connect("toggled",self.reactive_roles_changed)
        role_grid.show_all();self.reactive_role_menu.set_popover(pop)
        p.pack_start(hbox(self.reactive_role_menu,button("Select all",lambda:self.choose_reactive_roles(True)),
                          button("Deselect all",lambda:self.choose_reactive_roles(False))),False,False,0)
        self.update_role_summary()
        row=Gtk.Box(spacing=5)
        for title,fn,primary in (("Start reactive",self.reactive_enable,True),("Stop",self.reactive_stop,False),
                                 ("Export native",self.reactive_export,False),("Import…",self.import_pack,False),
                                 ("Export animation",self.export_reactive_package,False)):
            row.pack_start(button(title,fn,primary),False,False,0)
        p.pack_start(row,False,False,0)
        self.reactive_status=muted("Click or Ctrl/Shift-click frames; drag a selection box or drag the ≡ grip to reorder.")
        self.reactive_status.set_line_wrap(True);p.pack_start(self.reactive_status,False,False,0)
        self.reactive_populating=False
        self.frame_selection()

    def update_role_summary(self):
        self.reactive_role_menu.set_label(f"Reactive roles · {len(self.reactive_project.selected_roles())}/{MAX_ROLES}")

    def sync_reactive_roles(self):
        self.reactive_role_changing=True
        try:
            for r,c in self.reactive_role_checks.items():c.set_active(r in self.reactive_project.selected_roles())
        finally:self.reactive_role_changing=False
        self.update_role_summary()

    def choose_reactive_roles(self,all_roles):
        def work():
            self.reactive_project.set_roles(list(ROLES) if all_roles else [])
            self.sync_reactive_roles()
        self.attempt(work)

    def reactive_roles_changed(self,check):
        if getattr(self,"reactive_role_changing",False):return
        try:self.reactive_project.set_roles([r for r,c in self.reactive_role_checks.items() if c.get_active()])
        except Exception as exc:self.sync_reactive_roles();self.message(exc,True)
        self.update_role_summary()

    def update_reactive(self):
        self.reactive_populating=True
        try:
            self.idle_combo.remove_all();self.frame_combo.remove_all()
            self.idle_combo.append("","Choose released cursor")
            self.frame_combo.append("","Choose held image")
            for key,meta in self.lib.data["items"].items():
                title=f"{meta['name']} · {meta['size']} px"
                if meta["size"]<=MAX_SIZE:self.idle_combo.append(key,title)
                self.frame_combo.append(key,title)
            key=self.reactive_project.data.get("idle") or self.lib.data["roles"].get(next(iter(self.reactive_project.selected_roles()),"Normal")) or ""
            if not self.idle_combo.set_active_id(key):self.idle_combo.set_active_id("")
            self.frame_combo.set_active_id("")
        finally:self.reactive_populating=False
        self.reactive_project.set_idle(self.idle_combo.get_active_id() or None)
        self.sync_reactive_roles()
        self.update_frames()

    def reactive_idle_changed(self):
        if getattr(self,"reactive_populating",True):return
        self.attempt(lambda:(self.reactive_project.set_idle(self.idle_combo.get_active_id() or None),self.update_frames()))

    def frame_selection(self):
        frames=self.reactive_project.data["frames"]
        total=sum(self.reactive_project.effective_delay(f) for f in frames)
        count=len(self.frame_grid.indices())
        self.frame_summary.set_text(f"Held {len(frames)}/{MAX_FRAMES} · {total/1000:.2f} s · {count} selected")
        for title in ("Earlier","Later","Timing…","Delete"):
            self.frame_buttons[title].set_sensitive(bool(count))
        for title in ("All timing…","Clear all"):
            self.frame_buttons[title].set_sensitive(bool(frames))
        self.frame_buttons["Undo"].set_sensitive(self.reactive_project.can_undo())

    def update_frames(self,select=None,reveal=False):
        self.frame_grid.set_frames(self.reactive_project.data["frames"],self.reactive_project.frame_image,
                                   self.reactive_project.effective_delay,select,reveal)
        running=self.reactive_ctl.running()
        self.reactive_status.set_text("Reactive active. Start again to apply edits." if running else
            "Click or Ctrl/Shift-click frames; drag a selection box or drag the ≡ grip to reorder.")

    def confirm(self,text):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,
                            buttons=Gtk.ButtonsType.YES_NO,text=text)
        answer=d.run();d.destroy();return answer==Gtk.ResponseType.YES

    def reactive_set_pressed(self):
        key=self.frame_combo.get_active_id()
        if not key:return self.message("Choose a saved held image.")
        if self.reactive_project.data["frames"] and not self.confirm("Replace all held frames? You can Undo."):return
        def work():
            self.reactive_project.set_pressed(self.lib.master(key),self.lib.data["items"][key]["name"])
            self.update_frames([0],True)
        self.attempt(work)

    def reactive_add(self):
        key=self.frame_combo.get_active_id()
        if not key:return self.message("Choose a saved held image.")
        def work():
            self.reactive_project.add_image(self.lib.master(key),self.lib.data["items"][key]["name"])
            self.update_frames([len(self.reactive_project.data["frames"])-1],True)
        self.attempt(work)

    def append_decoded(self,frames):
        start=len(self.reactive_project.data["frames"])
        self.reactive_project.add_images(frames)
        self.update_frames(range(start,len(self.reactive_project.data["frames"])),True)

    def reactive_images(self):
        def work():
            remaining=MAX_FRAMES-len(self.reactive_project.data["frames"])
            if not remaining:raise ValueError("The frame queue is full. Remove some frames first.")
            d=Gtk.FileChooserDialog(title="Choose still images",parent=self,action=Gtk.FileChooserAction.OPEN)
            d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Open",Gtk.ResponseType.OK)
            d.set_select_multiple(True)
            paths=d.get_filenames() if d.run()==Gtk.ResponseType.OK else [];d.destroy()
            if not paths:return
            if len(paths)>remaining:
                if not self.confirm(f"Only {remaining} slots remain. Keep the first {remaining} images?"):return
                paths=paths[:remaining]
            self.append_decoded([(canvas_image(load_image(path),MAX_SIZE),Path(path).stem,100) for path in paths])
        self.attempt(work)

    def gif_options(self,decoded,remaining):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,
                            buttons=Gtk.ButtonsType.NONE,text="Fit GIF to available frames")
        n=len(decoded.frames)
        if decoded.complete:
            d.format_secondary_text(f"This GIF has {n} frames; {remaining} slots remain. Fit samples the entire GIF and combines delays. Keep first truncates.")
            d.add_button(f"Fit to {remaining}",1)
        else:d.format_secondary_text(f"The safe scan limit was reached after {n} frames. Keep the readable beginning or cancel.")
        d.add_button(f"Keep first {min(n,remaining)}",2);d.add_button("Cancel",Gtk.ResponseType.CANCEL)
        answer=d.run();d.destroy();return {1:"fit",2:"first"}.get(answer)

    def reactive_gif(self):
        def work():
            remaining=MAX_FRAMES-len(self.reactive_project.data["frames"])
            if remaining<=0:raise ValueError("The frame queue is full. Remove some frames first.")
            path=self.choose("Choose a GIF animation")
            if not path:return
            window=self.get_window()
            if window:window.set_cursor(Gdk.Cursor.new_from_name(window.get_display(),"wait"))
            try:decoded=read_gif(path)
            finally:
                if window:window.set_cursor(None)
            if decoded.complete and len(decoded.frames)<=remaining:
                self.append_decoded(decoded.frames);return
            choice=self.gif_options(decoded,remaining)
            if choice is None:return
            frames=decoded.choose(remaining,choice);self.append_decoded(frames)
            if choice=="fit":
                clipped=sum(f[2] for f in frames)!=sum(f[2] for f in decoded.frames)
                self.reactive_status.set_text(f"Fitted GIF to {len(frames)} frames."+(" Long combined delays capped at 2000 ms." if clipped else " Duration retained."))
            else:self.reactive_status.set_text(f"Imported the first {len(frames)} frames.")
        self.attempt(work)

    def reactive_move(self,delta):
        if self.frame_grid.indices():
            self.attempt(lambda:self.update_frames(self.reactive_project.move_many(self.frame_grid.indices(),delta),True))

    def reactive_reorder(self,indices,before):
        self.attempt(lambda:self.update_frames(self.reactive_project.reorder(indices,before),True))

    def reactive_remove(self):
        if self.frame_grid.indices():
            self.attempt(lambda:(self.reactive_project.remove_many(self.frame_grid.indices()),self.update_frames([])))

    def reactive_clear(self):
        if self.reactive_project.data["frames"] and self.confirm("Clear all held frames? The released cursor stays. You can Undo."):
            self.attempt(lambda:(self.reactive_project.clear(),self.update_frames([])))

    def reactive_undo(self):
        def work():
            if self.reactive_project.undo_frames():
                self.update_frames([]);self.reactive_status.set_text("Frame edit undone.")
        self.attempt(work)

    def reactive_timing(self,all_frames=False):
        indices=list(range(len(self.reactive_project.data["frames"]))) if all_frames else self.frame_grid.indices()
        if not indices:return
        d=Gtk.Dialog(title="Frame duration",transient_for=self,modal=True)
        d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Apply",Gtk.ResponseType.OK)
        area=d.get_content_area();area.set_border_width(12)
        area.pack_start(label(f"Base milliseconds for {len(indices)} frame(s), before speed %"),False,False,8)
        spin=Gtk.SpinButton.new_with_range(25,2000,5)
        spin.set_value(self.reactive_project.data["frames"][indices[0]]["delay"])
        area.pack_start(spin,False,False,4);d.show_all()
        result=d.run();value=spin.get_value_as_int();d.destroy()
        if result==Gtk.ResponseType.OK:
            self.attempt(lambda:(self.reactive_project.set_delays(indices,value),self.update_frames()))

    def reactive_speed(self,scale):
        self.attempt(lambda:(self.reactive_project.set_speed(scale.get_value()),self.update_frames()))

    def reactive_enable(self):
        def work():
            self.reactive_project.render(self.lib);self.reactive_project.aliases()
            self.reactive_ctl.probe();self.reactive_ctl.stop()
            roles=self.reactive_project.assign_idle(self.lib)
            enabled=set(self.lib.data.get("enabled",[])) if self.lib.data.get("active") else set()
            status=self.apply_cursor_theme(enabled|roles)
            self.reactive_ctl.start(self.lib);self.update_frames()
            self.reactive_status.set_text("Reactive active. Hold the left button to animate; release to return to the released cursor. "+status)
        self.attempt(work)

    def reactive_stop(self):
        def work():
            self.reactive_ctl.stop()
            msg=self.apply_cursor_theme(set());self.update_roles();self.update_frames()
            self.reactive_status.set_text("Original cursor restored. "+msg)
        self.attempt(work)

    def export_reactive_package(self):
        def work():
            path=self.choose("Export portable animation",True,"reactive.pdropanime")
            if path:export_animation(self.reactive_project,self.lib,with_suffix(path,".pdropanime"))
        self.attempt(work)
    def reactive_export(self):
        def work():
            _,frames=self.reactive_project.render(self.lib)
            path=self.choose("Export native repeating animation",True,"active-animation.xcursor")
            if path:Path(path).write_bytes(encode_xcursor(frames))
        self.attempt(work)
    def quick_panel(self):
        if self.quick_window:self.quick_window.present();return
        w=Gtk.Window(title="Point Drop Quick Panel");w.set_default_size(280,120);w.set_keep_above(True);w.set_resizable(False)
        box=vbox(label("Point Drop"),button("Open cursor roles",lambda:(self.navigate("roles"),self.present())),button("Restore original",self.restore));box.set_border_width(12);w.add(box)
        w.connect("destroy",lambda *_:setattr(self,"quick_window",None));self.quick_window=w;w.show_all()
    def build_settings(self):
        p=self.settings_page;p.pack_start(heading("Settings"),False,False,0)
        appearance=style(Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6),"pd-card");appearance.set_border_width(8)
        ch=Gtk.CheckButton(label="Dark theme");ch.set_active(True);ch.connect("toggled",lambda c:self.change_appearance(c.get_active()));appearance.pack_start(ch,False,False,0)
        p.pack_start(appearance,False,False,0)
        p.pack_start(button("Open quick panel",self.quick_panel),False,False,0)
        p.pack_start(button("Clean unused Point Drop themes",self.clean_themes),False,False,0)
        p.pack_start(button("Restore original cursor",self.restore),False,False,0)
        location=muted("Local collection: "+str(self.lib.path));location.set_line_wrap(True);p.pack_start(location,False,False,0)
        p.pack_start(muted("No network connections or accounts required."),False,False,0)
        p.pack_start(muted("Linux Mint / XFCE X11 · Point Drop "+__version__),False,False,0)
    def change_appearance(self,dark):
        self.dark=bool(dark);set_dark(self,self.dark);self.editor.queue_draw();self.frame_grid.set_dark(self.dark)

def main(path=None):
    try:
        with ProfileLock():
            win=PointDrop();win.show_all()
            if path is not None:
                def open_package():
                    win.attempt(lambda:win.import_package_path(path));return False
                GLib.idle_add(open_package)
            Gtk.main()
    except (OSError,ValueError,RuntimeError) as exc:
        # A visible explanation is important when launched from the desktop menu.
        msg=str(exc)
        print(f"Point Drop: {msg}",file=sys.stderr)
        dialog=Gtk.MessageDialog(modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.OK,text=msg)
        dialog.run();dialog.destroy()
        return 1
    return 0
if __name__=="__main__":sys.exit(main(sys.argv[1] if len(sys.argv)>1 else None))
