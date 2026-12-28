"""Native GTK 3 desktop front end for Linux Mint/Xfce."""
import io, os, sys
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from gi.repository import Gtk,Gdk,GdkPixbuf,GLib
from PIL import Image,ImageDraw,ImageEnhance
from .core import Library,ROLES,load_image,canvas_image,suggest_hotspot,remove_background,apply,build_theme,encode_xcursor,map_hotspot,remove_selected_color,trim_transparency,polygon_cutout,smart_cutout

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
        super().__init__(); self.app=app; self.set_size_request(300,220)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("draw",self.draw); self.connect("button-press-event",self.press); self.connect("button-release-event",self.release); self.connect("motion-notify-event",self.motion)
        self.start=None; self.end=None; self.geometry=None; self.outline=[]
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height()
        cr.set_source_rgb(.14,.15,.16);cr.paint()
        im=self.app.editor_image()
        if im is None:
            cr.set_source_rgb(.7,.74,.77);cr.select_font_face("Sans");cr.set_font_size(17)
            text="Drop an image here"; e=cr.text_extents(text); cr.move_to((w-e.width)/2,h/2);cr.show_text(text); return
        scale=min((w-24)/im.width,(h-24)/im.height)
        ww,hh=max(1,int(im.width*scale)),max(1,int(im.height*scale)); x=(w-ww)//2;y=(h-hh)//2
        self.geometry=(x,y,ww,hh,im.width,im.height)
        for j in range(0,hh,12):
            for i in range(0,ww,12):
                c=.68 if (i//12+j//12)%2 else .85;cr.set_source_rgb(c,c,c);cr.rectangle(x+i,y+j,min(12,ww-i),min(12,hh-j));cr.fill()
        p=pixbuf(im.resize((ww,hh),Image.Resampling.LANCZOS))
        Gdk.cairo_set_source_pixbuf(cr,p,x,y);cr.paint()
        if self.app.mode.get_active_text()=="Click point":
            hx,hy=self.app.hotspot
            size=self.app.target_size()
            hx=x+(hx+.5)*ww/size;hy=y+(hy+.5)*hh/size
            cr.set_source_rgb(.9,.2,.2);cr.set_line_width(2)
            cr.move_to(hx-9,hy);cr.line_to(hx+9,hy);cr.move_to(hx,hy-9);cr.line_to(hx,hy+9);cr.stroke()
        if self.start and self.end and self.app.mode.get_active_text() in ("Crop","Smart select"):
            a,b=self.start;c,d=self.end;cr.set_source_rgb(.2,.8,.55);cr.set_line_width(2)
            cr.rectangle(x+min(a,c)*ww/im.width,y+min(b,d)*hh/im.height,abs(a-c)*ww/im.width,abs(b-d)*hh/im.height);cr.stroke()
        if self.outline and self.app.mode.get_active_text()=="Outline subject":
            cr.set_source_rgb(.15,.95,.6);cr.set_line_width(2)
            for i,(a,b) in enumerate(self.outline):
                xx=x+(a+.5)*ww/im.width;yy=y+(b+.5)*hh/im.height
                if i:cr.line_to(xx,yy)
                else:cr.move_to(xx,yy)
            cr.stroke()
            for a,b in self.outline:
                cr.arc(x+(a+.5)*ww/im.width,y+(b+.5)*hh/im.height,3,0,6.29);cr.fill()
    def point(self,e):
        if not self.geometry:return None
        x,y,w,h,iw,ih=self.geometry
        return (max(0,min(iw-1,int((e.x-x)*iw/w))),max(0,min(ih-1,int((e.y-y)*ih/h))))
    def press(self,_,e):
        if e.button!=1 or self.app.source is None:return
        p=self.point(e); mode=self.app.mode.get_active_text()
        if p is None:return
        if mode=="Click point":
            self.app.hotspot=map_hotspot(p,self.geometry[4],self.app.target_size());self.app.refresh(False)
        elif mode in ("Crop","Smart select"):self.start=self.end=p;self.queue_draw()
        elif mode=="Pick background":self.app.pick_background(p)
        elif mode=="Outline subject":self.outline.append(p);self.queue_draw()
        elif mode=="Erase":self.app.push();self.start=p;self.app.erase(p)
    def motion(self,_,e):
        if self.start is None:return
        p=self.point(e)
        if p is None:return
        if self.app.mode.get_active_text() in ("Crop","Smart select"):self.end=p;self.queue_draw()
        elif self.app.mode.get_active_text()=="Erase":self.app.erase(p,self.start);self.start=p
    def release(self,_,e):
        if self.start is not None and self.app.mode.get_active_text() in ("Crop","Smart select") and self.end:
            a,b=self.start;c,d=self.end
            if abs(a-c)>1 and abs(b-d)>1:
                box=(min(a,c),min(b,d),max(a,c)+1,max(b,d)+1)
                if self.app.mode.get_active_text()=="Smart select":
                    self.app.attempt(lambda:self.app.replace_source(smart_cutout(self.app.source,box)))
                else:self.app.replace_source(self.app.source.crop(box))
        self.start=self.end=None;self.queue_draw()

class PointDrop(Gtk.Window):
    def __init__(self):
        super().__init__(title="Point Drop"); self.set_default_size(980,680); self.set_size_request(760,600)
        self.connect("destroy",Gtk.main_quit)
        self.lib=Library();self.source=None;self.history=[];self.hotspot=(0,0);self.last_size=48;self.quick_window=None;self.dark=True
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",True)
        outer=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=0);self.add(outer)
        side=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);side.set_size_request(155,-1);side.set_border_width(12);outer.pack_start(side,False,False,0)
        brand=label("↖  Point Drop");brand.set_markup("<big><b>↖  Point Drop</b></big>");side.pack_start(brand,False,False,10)
        self.stack=Gtk.Stack();self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE);self.stack.set_transition_duration(120);outer.pack_start(self.stack,True,True,0)
        for name,title in [("create","Create"),("library","My cursors"),("roles","Cursor roles"),("settings","Settings")]:
            side.pack_start(button(title,lambda n=name:self.navigate(n)),False,False,0)
        side.pack_end(label("Offline · Linux\nv0.2.0"),False,False,0)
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
    def build_create(self):
        p=self.create_page;p.pack_start(label("Create a cursor"),False,False,0)
        self.editor=Editor(self);self.editor.drag_dest_set(Gtk.DestDefaults.ALL,[Gtk.TargetEntry.new("text/uri-list",0,0)],Gdk.DragAction.COPY)
        self.editor.connect("drag-data-received",self.drop);p.pack_start(self.editor,True,True,0)
        self.name=Gtk.Entry();self.name.set_placeholder_text("Cursor name")
        self.size=Gtk.ComboBoxText()
        for size in (16,24,32,48,64,96,128,192,256):self.size.append_text(str(size))
        self.size.set_active(3);self.size.connect("changed",lambda *_:self.resize_cursor())
        self.mode=Gtk.ComboBoxText()
        for mode in ("Click point","Crop","Erase","Pick background","Outline subject","Smart select"):self.mode.append_text(mode)
        self.mode.set_active(0);self.mode.connect("changed",lambda *_:self.mode_changed())
        self.status=label("Choose or drop a local image to begin.")
        p.pack_start(hbox(button("Browse",self.browse),button("Paste image",self.paste),button("Undo",self.undo),button("Rotate",self.rotate),button("Remove background",self.remove)),False,False,0)
        p.pack_start(hbox(label("Size"),self.size,label("Tool"),self.mode,button("Auto click point",lambda:self.refresh()),button("Enhance",self.enhance)),False,False,0)
        self.tolerance=Gtk.SpinButton.new_with_range(5,100,5);self.tolerance.set_value(25)
        self.all_matches=Gtk.CheckButton(label="All matching colors")
        self.all_matches.set_tooltip_text("May remove matching colors from the subject too.")
        self.detail=Gtk.CheckButton(label="Small cursor detail");self.detail.set_active(True);self.detail.connect("toggled",lambda *_:self.refresh(False))
        p.pack_start(hbox(label("Tolerance"),self.tolerance,self.all_matches,button("Finish outline",self.finish_outline),button("Trim",self.trim)),False,False,0)
        self.help_text=label("Click point: choose the precise location that clicks.")
        self.help_text.set_line_wrap(True);p.pack_start(self.help_text,False,False,0)
        row=Gtk.Box(spacing=8);row.pack_start(self.name,True,True,0);row.pack_start(button("Save cursor",self.save_cursor),False,False,0);row.pack_start(button("Export Xcursor",self.export_xcursor),False,False,0);p.pack_start(row,False,False,0)
        p.pack_start(self.status,False,False,0)
        self.preview=Gtk.Image();self.preview.set_size_request(96,96)
        self.preview_title=label("Actual-size preview")
        p.pack_start(hbox(self.preview_title,self.preview,self.detail),False,False,0)
    def target_size(self):return int(self.size.get_active_text())
    def editor_image(self):
        if self.source is None:return None
        return canvas_image(self.source,max(512,max(self.source.size))) if self.mode.get_active_text()=="Click point" else self.source
    def resize_cursor(self):
        new_size=self.target_size();self.hotspot=map_hotspot(self.hotspot,self.last_size,new_size);self.last_size=new_size
        self.refresh(False)
    def mode_changed(self):
        self.editor.outline=[];self.editor.start=None;self.editor.end=None
        tips={"Click point":"Click the desired hotspot on the full-resolution image.","Crop":"Drag a box around the area to keep.","Erase":"Drag to erase unwanted pixels; Undo restores them.","Pick background":"Click a background color. Use tolerance and All matching colors to control removal.","Outline subject":"Click points around the outline of the subject, then Finish outline.","Smart select":"Drag a rectangle around the subject, leaving some background outside (optional OpenCV)."}
        self.help_text.set_text(tips.get(self.mode.get_active_text(),""))
        self.editor.queue_draw()
    def replace_source(self,result):
        self.push();self.source=result;self.editor.outline=[];self.refresh()
    def finish_outline(self):
        if self.source is None:return
        self.attempt(lambda:self.replace_source(polygon_cutout(self.source,self.editor.outline)))
    def trim(self):
        if self.source is not None:self.attempt(lambda:self.replace_source(trim_transparency(self.source)))
    def pick_background(self,point):
        self.attempt(lambda:self.replace_source(remove_selected_color(self.source,point,self.tolerance.get_value_as_int(),self.all_matches.get_active())))
    def push(self):
        self.history.append(self.source.copy());self.history=self.history[-8:]
    def undo(self):
        if self.history:self.source=self.history.pop();self.refresh()
    def open(self,path):
        self.source=load_image(path);self.source.thumbnail((1600,1600),Image.Resampling.LANCZOS);self.name.set_text(Path(path).stem);self.history=[];self.editor.outline=[];self.mode.set_active(0);self.refresh()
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
        if ok:
            self.source=load_image(io.BytesIO(raw));self.source.thumbnail((1600,1600));self.history=[];self.editor.outline=[];self.name.set_text("Clipboard image");self.mode.set_active(0);self.refresh()
    def refresh(self,auto=True):
        if self.source is None:return
        image=canvas_image(self.source,self.target_size(),self.detail.get_active())
        if auto:self.hotspot=suggest_hotspot(image)
        preview=image.copy();preview.thumbnail((96,96),Image.Resampling.LANCZOS)
        self.preview_title.set_text("Actual-size preview" if image.width<=96 else "Scaled preview (96 px)")
        self.preview.set_from_pixbuf(pixbuf(preview))
        self.editor.queue_draw();warning=" • Large cursors may be limited by display hardware." if image.width>96 else ""
        self.status.set_text(f"{image.width} × {image.height} px · click point {self.hotspot[0]}, {self.hotspot[1]}"+warning)
    def rotate(self):
        if self.source is not None:self.push();self.source=self.source.rotate(-90,expand=True);self.refresh()
    def remove(self):
        if self.source is not None:self.attempt(lambda:self.replace_source(remove_background(self.source,self.tolerance.get_value_as_int())))
    def enhance(self):
        if self.source is not None:self.push();self.source=ImageEnhance.Sharpness(ImageEnhance.Contrast(self.source).enhance(1.12)).enhance(1.4);self.refresh()
    def erase(self,p,previous=None):
        if self.source is None:return
        draw=ImageDraw.Draw(self.source);r=max(2,min(self.source.size)//45);pts=(p[0]-r,p[1]-r,p[0]+r,p[1]+r)
        if previous:draw.line([previous,p],fill=(0,0,0,0),width=r*2)
        draw.ellipse(pts,fill=(0,0,0,0));self.refresh()
    def cursor(self):
        if self.source is None:raise ValueError("Import an image first.")
        im=canvas_image(self.source,self.target_size(),self.detail.get_active())
        if not im.getchannel("A").getbbox():raise ValueError("The cursor is completely transparent.")
        return im
    def save_cursor(self):
        def work():
            key=self.lib.add(self.name.get_text(),self.cursor(),self.hotspot,self.source);self.message("Cursor saved. Assign it to a role in Cursor roles.");self.navigate("library")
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
            row.pack_start(label(meta["name"]),True,True,0)
            row.pack_start(button("★" if meta["favorite"] else "☆",lambda k=key:self.favorite(k)),False,False,0)
            for title,fn in [("Edit",self.edit),("Rename",self.rename),("Duplicate",self.duplicate),("Export",self.export_one),("Delete",self.delete)]:
                row.pack_start(button(title,lambda k=key,f=fn:self.attempt(lambda:f(k))),False,False,0)
            self.listbox.add(row)
        if not self.listbox.get_children():self.listbox.add(label("No saved cursors yet."))
        self.listbox.show_all()
    def favorite(self,key):
        m=self.lib.data["items"][key];m["favorite"]=not m["favorite"];self.lib.save();self.update_library()
    def edit(self,key):
        m=self.lib.data["items"][key];self.source=self.lib.master(key);self.history=[];self.editor.outline=[];self.name.set_text(m["name"]);self.size.set_active([16,24,32,48,64,96,128,192,256].index(m["size"]) if m["size"] in (16,24,32,48,64,96,128,192,256) else 3);self.mode.set_active(0);self.hotspot=tuple(m["hotspot"]);self.refresh(False);self.navigate("create")
    def rename(self,key):
        d=Gtk.Dialog(title="Rename cursor",transient_for=self,modal=True);d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Save",Gtk.ResponseType.OK);e=Gtk.Entry();e.set_text(self.lib.data["items"][key]["name"]);d.get_content_area().add(e);d.show_all()
        if d.run()==Gtk.ResponseType.OK and e.get_text().strip():self.lib.data["items"][key]["name"]=e.get_text().strip()[:100];self.lib.save()
        d.destroy();self.update_library()
    def duplicate(self,key):
        m=self.lib.data["items"][key];self.lib.add(m["name"]+" copy",self.lib.image(key),m["hotspot"],self.lib.master(key));self.update_library()
    def delete(self,key):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.YES_NO,text="Delete this cursor from the collection?");answer=d.run();d.destroy()
        if answer==Gtk.ResponseType.YES:self.lib.delete(key);self.update_library()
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
            for key,meta in self.lib.data["items"].items():combo.append(key,meta["name"])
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
        p.pack_start(label("Linux Mint / XFCE X11 · Point Drop 0.2.0"),False,False,0)

def main():
    win=PointDrop();win.show_all();Gtk.main()
if __name__=="__main__":main()
