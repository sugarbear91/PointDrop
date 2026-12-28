"""Native GTK 3 desktop front end for Linux Mint/Xfce."""
import io, os, sys
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from gi.repository import Gtk,Gdk,GdkPixbuf,GLib
from PIL import Image,ImageDraw,ImageEnhance
from .core import Library, ROLES, load_image, canvas_image, suggest_hotspot, apply, encode_xcursor, map_hotspot, trim_transparency, polygon_cutout, EditHistory, erase_stroke

def button(text,callback):
    b=Gtk.Button(label=text); b.connect("clicked",lambda *_:callback()); return b
def label(text):
    l=Gtk.Label(label=text); l.set_xalign(0); return l
def pixbuf(im):
    stream=io.BytesIO(); im.save(stream,format="PNG")
    loader=GdkPixbuf.PixbufLoader.new_with_type("png"); loader.write(stream.getvalue()); loader.close(); return loader.get_pixbuf()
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

class Editor(Gtk.DrawingArea):
    def __init__(self, app):
        super().__init__();self.app=app;self.set_size_request(300,220)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("draw",self.draw)
        self.connect("button-press-event",self.press)
        self.connect("button-release-event",self.release)
        self.connect("motion-notify-event",self.motion)
        self.connect("leave-notify-event",self.leave)
        self.start=None;self.end=None;self.geometry=None;self.outline=[];self.hover=None
        self.render_cache=None;self.render_dims=None
    def invalidate(self):
        self.render_cache=None
        self.queue_draw()
    def reset(self):
        self.start=self.end=self.hover=None;self.outline=[];self.geometry=None
        self.invalidate()
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height()
        cr.set_source_rgb(.14,.15,.16);cr.paint()
        im=self.app.editor_image()
        if im is None:
            self.geometry=None
            cr.set_source_rgb(.7,.74,.77);cr.select_font_face("Sans");cr.set_font_size(17)
            text="Drop an image here";e=cr.text_extents(text);cr.move_to((w-e.width)/2,h/2);cr.show_text(text);return
        scale=min(max(1,w-24)/im.width,max(1,h-24)/im.height)
        ww,hh=max(1,int(im.width*scale)),max(1,int(im.height*scale));x=(w-ww)//2;y=(h-hh)//2
        self.geometry=(x,y,ww,hh,im.width,im.height)
        for j in range(0,hh,12):
            for i in range(0,ww,12):
                c=.68 if (i//12+j//12)%2 else .85;cr.set_source_rgb(c,c,c);cr.rectangle(x+i,y+j,min(12,ww-i),min(12,hh-j));cr.fill()
        if self.render_cache is None or self.render_dims!=(ww,hh):
            self.render_cache=pixbuf(im.resize((ww,hh),Image.Resampling.LANCZOS));self.render_dims=(ww,hh)
        Gdk.cairo_set_source_pixbuf(cr,self.render_cache,x,y);cr.paint()
        mode=self.app.mode.get_active_text()
        if mode=="Click point":
            hx,hy=self.app.hotspot;size=self.app.target_size()
            hx=x+(hx+.5)*ww/size;hy=y+(hy+.5)*hh/size
            cr.set_source_rgb(.9,.2,.2);cr.set_line_width(2)
            cr.move_to(hx-9,hy);cr.line_to(hx+9,hy);cr.move_to(hx,hy-9);cr.line_to(hx,hy+9);cr.stroke()
        if self.start and self.end and mode=="Crop":
            a,b=self.start;c,d=self.end;cr.set_source_rgb(.2,.8,.55);cr.set_line_width(2)
            cr.rectangle(x+min(a,c)*ww/im.width,y+min(b,d)*hh/im.height,abs(a-c)*ww/im.width,abs(b-d)*hh/im.height);cr.stroke()
        if self.outline and mode=="Outline subject":
            coords=[(x+(a+.5)*ww/im.width,y+(b+.5)*hh/im.height) for a,b in self.outline]
            cr.set_source_rgb(.15,.95,.6);cr.set_line_width(2)
            cr.move_to(*coords[0])
            for point in coords[1:]:cr.line_to(*point)
            cr.stroke()
            if self.hover is not None:
                a,b=self.hover;cr.set_dash([4,4]);cr.move_to(*coords[-1]);cr.line_to(x+(a+.5)*ww/im.width,y+(b+.5)*hh/im.height);cr.line_to(*coords[0]);cr.stroke();cr.set_dash([])
            for xx,yy in coords:
                cr.arc(xx,yy,3,0,6.29);cr.fill()
        if mode=="Erase" and self.hover is not None:
            a,b=self.hover;radius=self.brush_radius()
            xx=x+(a+.5)*ww/im.width;yy=y+(b+.5)*hh/im.height
            # The ring represents the actual source-pixel brush footprint.
            cr.save();cr.translate(xx,yy);cr.scale(ww/im.width,hh/im.height)
            cr.arc(0,0,radius+.5,0,6.283);cr.restore()
            cr.set_source_rgba(0,0,0,.9);cr.set_line_width(3);cr.stroke_preserve()
            cr.set_source_rgba(1,1,1,.95);cr.set_line_width(1.3);cr.stroke()
    def brush_radius(self):
        if not self.geometry:return 1
        _,_,w,_,iw,_=self.geometry
        return max(1,round(self.app.brush.get_value()/2*iw/max(1,w)))
    def point(self,e,clamp=False):
        if not self.geometry:return None
        x,y,w,h,iw,ih=self.geometry
        if not clamp and not (x<=e.x<x+w and y<=e.y<y+h):return None
        return (max(0,min(iw-1,int((e.x-x)*iw/w))),max(0,min(ih-1,int((e.y-y)*ih/h))))
    def press(self,_,e):
        if self.app.source is None:return
        mode=self.app.mode.get_active_text()
        if e.button==3 and mode=="Outline subject":
            self.app.finish_outline();return
        if e.button!=1:return
        p=self.point(e)
        if p is None:return
        if mode=="Click point":
            self.app.hotspot=map_hotspot(p,self.geometry[4],self.app.target_size());self.app.refresh(False)
        elif mode=="Crop":self.start=self.end=p;self.queue_draw()
        elif mode=="Outline subject":
            # A double-click completes the outline without adding a duplicate vertex.
            if e.type==Gdk.EventType.DOUBLE_BUTTON_PRESS:
                self.app.finish_outline()
            else:self.outline.append(p);self.app.update_undo_controls();self.queue_draw()
        elif mode=="Erase":
            if self.app.push():
                self.start=p;self.hover=p;self.app.erase(p,self.brush_radius())
    def motion(self,_,e):
        mode=self.app.mode.get_active_text()
        p=self.point(e,clamp=self.start is not None)
        self.hover=p
        if self.start is not None and p is not None:
            if mode=="Crop":self.end=p
            elif mode=="Erase":self.app.erase(p,self.brush_radius(),self.start);self.start=p
        self.queue_draw()
    def release(self,_,e):
        if self.start is not None and self.app.mode.get_active_text()=="Crop":
            p=self.point(e,clamp=True) or self.end
            if p is not None:
                a,b=self.start;c,d=p
                if abs(a-c)>1 and abs(b-d)>1:self.app.replace_source(self.app.source.crop((min(a,c),min(b,d),max(a,c)+1,max(b,d)+1)))
        self.start=self.end=None;self.queue_draw()
    def leave(self,_,e):
        self.hover=None;self.queue_draw()

class PointDrop(Gtk.Window):
    def __init__(self):
        super().__init__(title="Point Drop"); self.set_default_size(980,680); self.set_size_request(760,600)
        self.connect("destroy",self.on_destroy)
        self.lib=Library();self.source=None;self.history=EditHistory();self.edit_key=None;self.hotspot=(0,0);self.last_size=48;self.quick_window=None;self.dark=True
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",True)
        outer=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=0);self.add(outer)
        side=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);side.set_size_request(155,-1);side.set_border_width(12);outer.pack_start(side,False,False,0)
        brand=label("↖  Point Drop");brand.set_markup("<big><b>↖  Point Drop</b></big>");side.pack_start(brand,False,False,10)
        self.stack=Gtk.Stack();self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE);self.stack.set_transition_duration(120);outer.pack_start(self.stack,True,True,0)
        for name,title in [("create","Create"),("library","My cursors"),("roles","Cursor roles"),("settings","Settings")]:
            side.pack_start(button(title,lambda n=name:self.navigate(n)),False,False,0)
        side.pack_end(label("Offline · Linux\nv0.2.1"),False,False,0)
        for n in ["create","library","roles","settings"]:
            page=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);page.set_border_width(18);self.stack.add_named(page,n);setattr(self,n+"_page",page)
        self.build_create();self.build_library();self.build_roles();self.build_settings();self.navigate("create")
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
        if n=="library":self.update_library()
        if n=="roles":self.update_roles()
        self.stack.set_visible_child_name(n)
    def on_destroy(self,*_):
        self.history.close();Gtk.main_quit()
    def build_create(self):
        p=self.create_page
        self.edit_title=label("Create a new cursor")
        heading=Gtk.Box(spacing=8);heading.pack_start(self.edit_title,True,True,0);heading.pack_start(button("New cursor",self.new_cursor),False,False,0);p.pack_start(heading,False,False,0)
        self.editor=Editor(self);self.editor.drag_dest_set(Gtk.DestDefaults.ALL,[Gtk.TargetEntry.new("text/uri-list",0,0)],Gdk.DragAction.COPY)
        self.editor.connect("drag-data-received",self.drop);p.pack_start(self.editor,True,True,0)
        self.name=Gtk.Entry();self.name.set_placeholder_text("Cursor name")
        self.size=Gtk.ComboBoxText()
        for size in (16,24,32,48,64,96,128,192,256):self.size.append_text(str(size))
        self.size.set_active(3);self.size.connect("changed",lambda *_:self.resize_cursor())
        self.mode=Gtk.ComboBoxText()
        for mode in ("Click point","Crop","Erase","Outline subject"):self.mode.append_text(mode)
        self.mode.set_active(0);self.mode.connect("changed",lambda *_:self.mode_changed())
        self.status=label("Choose or drop a local image to begin.")
        self.undo_button=button("Undo (0)",self.undo);self.undo_button.set_sensitive(False)
        p.pack_start(hbox(button("Browse",self.browse),button("Paste image",self.paste),self.undo_button,button("Rotate",self.rotate),button("Enhance",self.enhance)),False,False,0)
        p.pack_start(hbox(label("Size"),self.size,label("Tool"),self.mode,button("Auto click point",lambda:self.refresh()),button("Trim",self.trim)),False,False,0)
        self.brush=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,4,120,2)
        self.brush.set_value(30);self.brush.set_digits(0);self.brush.set_size_request(140,-1)
        self.brush.set_tooltip_text("Eraser diameter in editor screen pixels.")
        self.brush.connect("value-changed",lambda *_:self.editor.queue_draw())
        self.brush_row=hbox(label("Eraser diameter (px)"),self.brush)
        p.pack_start(self.brush_row,False,False,0)
        self.outline_button=button("Finish outline",self.finish_outline)
        self.cancel_outline=button("Clear outline",self.clear_outline)
        self.outline_row=hbox(self.outline_button,self.cancel_outline)
        p.pack_start(self.outline_row,False,False,0)
        self.help_text=label("Click the desired hotspot on the full-resolution image.")
        self.help_text.set_line_wrap(True);p.pack_start(self.help_text,False,False,0)
        self.save_button=button("Save cursor",self.save_cursor)
        self.copy_button=button("Save as copy",lambda:self.save_cursor(True));self.copy_button.set_sensitive(False)
        row=Gtk.Box(spacing=8);row.pack_start(self.name,True,True,0);row.pack_start(self.save_button,False,False,0);row.pack_start(self.copy_button,False,False,0);row.pack_start(button("Export Xcursor",self.export_xcursor),False,False,0);p.pack_start(row,False,False,0)
        p.pack_start(self.status,False,False,0)
        self.preview=Gtk.Image();self.preview.set_size_request(96,96)
        self.preview_title=label("Actual-size preview")
        self.detail=Gtk.CheckButton(label="Small cursor detail");self.detail.set_active(True);self.detail.connect("toggled",lambda *_:self.refresh(False))
        p.pack_start(hbox(self.preview_title,self.preview,self.detail),False,False,0)
        # no_show_all stops hidden tool-specific controls being revealed by Window.show_all.
        self.brush_row.show_all();self.outline_row.show_all()
        self.brush_row.set_no_show_all(True);self.outline_row.set_no_show_all(True)
        self.mode_changed()
    def target_size(self):return int(self.size.get_active_text())
    def editor_image(self):
        if self.source is None:return None
        return canvas_image(self.source,max(512,max(self.source.size))) if self.mode.get_active_text()=="Click point" else self.source
    def resize_cursor(self):
        new_size=self.target_size();self.hotspot=map_hotspot(self.hotspot,self.last_size,new_size);self.last_size=new_size
        self.refresh(False)
    def mode_changed(self):
        self.editor.reset()
        mode=self.mode.get_active_text()
        tips={"Click point":"Click the desired hotspot on the full-resolution image.","Crop":"Drag a box around the area to keep.","Erase":"Set the brush size, then drag. The white ring shows what will be erased.","Outline subject":"Click around the subject, then Finish outline (or right-click). Undo removes a point before finishing."}
        self.help_text.set_text(tips.get(mode,""))
        self.brush_row.set_visible(mode=="Erase")
        self.outline_row.set_visible(mode=="Outline subject")
        self.update_undo_controls()
    def update_undo_controls(self):
        count=len(self.history)
        points=len(self.editor.outline) if self.mode.get_active_text()=="Outline subject" else 0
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
        self.attempt(lambda:self.replace_source(polygon_cutout(self.source,self.editor.outline)))
    def trim(self):
        if self.source is not None:self.attempt(lambda:self.replace_source(trim_transparency(self.source)))
    def push(self):
        if self.source is None:return False
        try:self.history.push(self.source,self.hotspot,self.target_size())
        except OSError as exc:
            self.message("Unable to record Undo history; edit was not applied. "+str(exc),True);return False
        self.update_undo_controls();return True
    def undo(self):
        if self.mode.get_active_text()=="Outline subject" and self.editor.outline:
            self.editor.outline.pop();self.editor.queue_draw();self.update_undo_controls();return
        if len(self.history):
            def work():
                self.source,hotspot,size=self.history.pop()
                self.hotspot=map_hotspot(hotspot,size,self.target_size()) if size!=self.target_size() else hotspot
                self.editor.reset();self.refresh(False);self.update_undo_controls()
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
        self.history.clear();self.source=None;self.editor.reset()
        self.set_edit_target(None);self.name.set_text("");self.mode.set_active(0);self.hotspot=(0,0)
        self.preview.clear();self.status.set_text("Choose or drop a local image to begin.")
        self.update_undo_controls()
    def load_new(self,im,name):
        self.new_cursor();self.source=im;self.source.thumbnail((1600,1600),Image.Resampling.LANCZOS);self.name.set_text(name);self.refresh()
    def open(self,path):
        self.load_new(load_image(path),Path(path).stem)
    def browse(self):
        path=self.choose("Choose an image")
        if path:self.attempt(lambda:self.open(path))
    def drop(self,_,context,x,y,data,info,time):
        uris=data.get_uris();success=False
        if uris:
            try:
                path,_host=GLib.filename_from_uri(uris[0]);self.open(path);success=True
            except Exception as e:self.message(e,True)
        Gtk.drag_finish(context,success,False,time)
    def paste(self):
        cb=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD);p=cb.wait_for_image()
        if not p:return self.message("No image found on clipboard.")
        ok,raw=p.save_to_bufferv("png",[],[])
        if ok:self.attempt(lambda:self.load_new(load_image(io.BytesIO(raw)),"Clipboard image"))
    def refresh(self,auto=True):
        if self.source is None:return
        image=canvas_image(self.source,self.target_size(),self.detail.get_active())
        if auto:self.hotspot=suggest_hotspot(image)
        preview=image.copy();preview.thumbnail((96,96),Image.Resampling.LANCZOS)
        self.preview_title.set_text("Actual-size preview" if image.width<=96 else "Scaled preview (96 px)")
        self.preview.set_from_pixbuf(pixbuf(preview))
        self.editor.invalidate();warning=" • Large cursors may be limited by display hardware." if image.width>96 else ""
        self.status.set_text(f"{image.width} × {image.height} px · click point {self.hotspot[0]}, {self.hotspot[1]}"+warning)
    def rotate(self):
        if self.source is not None:self.replace_source(self.source.rotate(-90,expand=True))
    def enhance(self):
        if self.source is not None:self.replace_source(ImageEnhance.Sharpness(ImageEnhance.Contrast(self.source).enhance(1.12)).enhance(1.4))
    def erase(self,p,radius,previous=None):
        if self.source is None:return
        erase_stroke(self.source,p,radius,previous);self.refresh(False)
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
        p=self.library_page;p.pack_start(label("My cursors"),False,False,0)
        self.listbox=Gtk.ListBox();self.listbox.set_selection_mode(Gtk.SelectionMode.NONE);p.pack_start(scrolled(self.listbox),True,True,0)
        self.favorites=Gtk.CheckButton(label="Favorites only");self.favorites.connect("toggled",lambda *_:self.update_library())
        p.pack_start(hbox(self.favorites,button("Import package",self.import_pack),button("Export collection",self.export_pack)),False,False,0)
    def update_library(self):
        for row in self.listbox.get_children():self.listbox.remove(row)
        for key,meta in self.lib.data["items"].items():
            if self.favorites.get_active() and not meta["favorite"]:continue
            im=self.lib.image(key);im.thumbnail((48,48));preview=Gtk.Image.new_from_pixbuf(pixbuf(im));row=Gtk.Box(spacing=8);row.set_border_width(6);row.pack_start(preview,False,False,0)
            row.pack_start(label(f"{meta['name']}\n{meta['size']} px · rev {meta.get('revision',1)}"),True,True,0)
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
        if p:self.attempt(lambda:(self.message(f"Imported {self.lib.import_pack(p)} cursors."),self.update_library()))
    def export_pack(self):
        p=self.choose("Export collection",True,"pointdrop-collection.pdrop")
        if p:self.attempt(lambda:self.lib.export(p))
    def export_one(self,key):
        p=self.choose("Export cursor package",True,"cursor.pdrop")
        if p:self.lib.export(p,[key])
    def build_roles(self):
        p=self.roles_page;p.pack_start(label("Cursor roles — choose an image for each system cursor"),False,False,0)
        self.roles_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6);p.pack_start(scrolled(self.roles_box),True,True,0)
        p.pack_start(hbox(button("Apply checked roles",self.activate),button("Restore original",self.restore),button("Quick panel",self.quick_panel)),False,False,0)
        self.role_status=label("Changes may require reopening applications or signing out and in.");p.pack_start(self.role_status,False,False,0)
    def update_roles(self):
        for child in self.roles_box.get_children():self.roles_box.remove(child)
        self.checks={};self.combos={}
        for role in ROLES:
            row=Gtk.Box(spacing=10);check=Gtk.CheckButton(label=role);check.set_size_request(165,-1);combo=Gtk.ComboBoxText();combo.append("","System default")
            for key,meta in self.lib.data["items"].items():combo.append(key,f"{meta['name']} · {meta['size']} px · rev {meta.get('revision',1)}")
            current=self.lib.data["roles"].get(role,"");combo.set_active_id(current);check.set_active(bool(current) and (not self.lib.data.get("active") or role in self.lib.data.get("enabled",[])));self.checks[role]=check;self.combos[role]=combo
            combo.connect("changed",lambda c,r=role,ch=check:(self.lib.assign(r,c.get_active_id() or None),ch.set_active(bool(c.get_active_id()))))
            row.pack_start(check,False,False,0);row.pack_start(combo,True,True,0);self.roles_box.pack_start(row,False,False,0)
        self.roles_box.show_all()
    def activate(self):
        def work():
            enabled={r for r,c in self.checks.items() if c.get_active()};apply(self.lib,enabled);self.message("Settings updated. Some applications may need reopening.")
        self.attempt(work)
    def restore(self):
        self.attempt(lambda:(apply(self.lib,set()),self.update_roles(),self.message("Original cursor settings restored.")))
    def quick_panel(self):
        if self.quick_window:self.quick_window.present();return
        w=Gtk.Window(title="Point Drop Quick Panel");w.set_default_size(280,120);w.set_keep_above(True);w.set_resizable(False)
        box=vbox(label("Point Drop"),button("Open cursor roles",lambda:(self.navigate("roles"),self.present())),button("Restore original",self.restore));box.set_border_width(12);w.add(box)
        w.connect("destroy",lambda *_:setattr(self,"quick_window",None));self.quick_window=w;w.show_all()
    def build_settings(self):
        p=self.settings_page;p.pack_start(label("Settings"),False,False,0)
        ch=Gtk.CheckButton(label="Dark theme");ch.set_active(True);ch.connect("toggled",lambda c:Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",c.get_active()));p.pack_start(ch,False,False,0)
        p.pack_start(button("Open quick panel",self.quick_panel),False,False,0)
        p.pack_start(label("Local collection: "+str(self.lib.path)),False,False,0)
        p.pack_start(label("No network connections or accounts required."),False,False,0)
        p.pack_start(label("Linux Mint / XFCE X11 · Point Drop 0.2.1"),False,False,0)

def main():
    win=PointDrop();win.show_all();Gtk.main()
if __name__=="__main__":main()
