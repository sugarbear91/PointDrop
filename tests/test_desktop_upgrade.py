"""Disposable X11/GTK integration tests, enabled only by CI's isolated display."""
import ctypes as C
import ctypes.util
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from pointdrop.core import Library, ROLES, encode_xcursor
from pointdrop.reactive import ReactiveProject, ReactiveController, MAX_FRAMES
from pointdrop.app import PointDrop, CUTOUT_MODES
from gi.repository import Gtk, Gdk


def events():
    # GTK allocations happen on the frame clock; an initially empty event
    # queue is not proof that the stack transition or resize has settled.
    end=time.monotonic()+.25
    while time.monotonic()<end:
        for _ in range(100):
            if not Gtk.events_pending():break
            Gtk.main_iteration_do(False)
        time.sleep(.005)


@unittest.skipUnless(os.environ.get("POINTDROP_CI_DESKTOP")=="1","Disposable X11 display only")
class DesktopUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(Gtk.init_check()[0],"CI must supply an isolated X11 display")
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.lib=Library(self.root/"library")
        self.im=Image.new("RGBA",(96,96),"yellow")
        self.key=self.lib.add("Released",self.im,(0,0),self.im)

    def test_gtk_workspace(self):
        with patch("pointdrop.app.Library",return_value=self.lib),patch("pointdrop.app.Gtk.main_quit"):
            app=PointDrop()
            app.message=lambda message,error=False: self.fail(str(message)) if error else None
            try:
                app.stack.set_transition_duration(0)
                app.resize(960,625);app.show_all();events()
                app.navigate("reactive");events()
                grid=app.frame_grid
                self.assertGreaterEqual(grid.get_allocated_height(),100)
                app.reactive_project.set_idle(self.key)
                app.reactive_project.add_images([(Image.new("RGBA",(32,32),c),c,n)
                    for c,n in (("red",100),("green",150),("blue",200),("white",300),("orange",400))])
                app.update_frames([]);events()
                self.assertEqual(len(grid.photos),5)
                self.assertTrue(all(grid.photos.values()))
                self.assertGreaterEqual(grid.columns,3)
                def event(i,state=0,grip=False):
                    x0,y0,x1,y1=grid.bounds(i)
                    return SimpleNamespace(x=x1-10 if grip else (x0+x1)//2,
                                           y=y0+10 if grip else (y0+y1)//2,
                                           button=1,state=state,type=Gdk.EventType.BUTTON_PRESS)
                def click(i,state=0):
                    e=event(i,state);grid.press(None,e);grid.release(None,e)
                click(0);click(2,Gdk.ModifierType.CONTROL_MASK)
                self.assertEqual(grid.indices(),[0,2])
                click(1,Gdk.ModifierType.SHIFT_MASK)
                self.assertEqual(grid.indices(),[1,2])
                grid.select([])
                start=SimpleNamespace(x=1,y=1,button=1,state=0,type=Gdk.EventType.BUTTON_PRESS)
                _,_,x1,y1=grid.bounds(2)
                end=SimpleNamespace(x=x1-3,y=y1-3,button=1)
                grid.press(None,start);grid.drag(None,end);grid.release(None,end)
                self.assertEqual(grid.indices(),[0,1,2])
                original=[f["id"] for f in app.reactive_project.data["frames"]]
                grid.select([0]);start=event(0,grip=True);end=event(2);end.x=grid.bounds(2)[2]-5
                grid.press(None,start);grid.drag(None,end);grid.release(None,end)
                self.assertEqual([f["id"] for f in app.reactive_project.data["frames"]][:3],original[1:3]+original[:1])
                app.reactive_undo()
                self.assertEqual([f["id"] for f in app.reactive_project.data["frames"]],original)
                grid.select_all();self.assertEqual(grid.indices(),list(range(5)))
                app.reactive_project.set_delays(grid.indices(),125);app.update_frames()
                self.assertEqual(grid.delays,[125]*5)
                app.reactive_project.clear();app.update_frames([]);app.reactive_undo()
                self.assertEqual(len(app.reactive_project.data["frames"]),5)
                self.assertEqual(app.reactive_project.data["idle"],self.key)
                app.choose_reactive_roles(True);self.assertEqual(len(app.reactive_project.selected_roles()),16)
                app.choose_reactive_roles(False);self.assertFalse(app.reactive_project.selected_roles())
                app.choose_reactive_roles(True)
                app.reactive_project.add_images([(self.im,str(i),100) for i in range(MAX_FRAMES-5)])
                app.update_frames([]);events();self.assertEqual(len(grid.photos),MAX_FRAMES)
                self.assertGreater(grid.get_vadjustment().get_upper(),grid.get_vadjustment().get_page_size())
                grid.see(MAX_FRAMES-1);self.assertGreater(grid.get_vadjustment().get_value(),0)
                app.change_appearance(False);events();app.change_appearance(True)
                app.navigate("create");events()
                app.load_new(Image.new("RGBA",(100,100),"red"),"Test")
                app.mode.set_active(4);events()
                app.editor.outline=[(10,10),(50,10),(50,50),(10,50)]
                original=app.source.tobytes();spot=app.hotspot
                app.finish_outline();self.assertEqual(app.source.size,(100,100))
                self.assertEqual(app.source.getpixel((20,20))[3],0);self.assertEqual(app.hotspot,spot)
                app.undo();self.assertEqual(app.source.tobytes(),original)
                app.mode.set_active(3);app.editor.outline=[(10,10),(50,10),(50,50),(10,50)]
                app.finish_outline();self.assertEqual(app.source.size,(41,41))
                app.undo();self.assertEqual(app.source.tobytes(),original)
                split=app.editor_split;guide=app.deferred_split
                pos=split.get_position();maximum=split.get_property("max-position");minimum=split.get_property("min-position")
                delta=-25 if pos-minimum>=25 else 25
                self.assertTrue(guide.press(None,SimpleNamespace(button=1,window=split.get_handle_window(),y_root=300)))
                guide.motion(None,SimpleNamespace(y_root=300+delta))
                self.assertEqual(split.get_position(),pos)
                expected=max(minimum,min(maximum,pos+delta))
                guide.release(None,SimpleNamespace(button=1,y_root=300+delta))
                self.assertEqual(split.get_position(),expected)
            finally:app.destroy();events()

    def test_native_held_animation_and_full_capacity(self):
        # Create a disposable X11 client with a named cursor. The test only
        # synthesizes pointer input on the dedicated CI X server.
        x11=C.CDLL(C.util.find_library("X11"))
        fixes=C.CDLL(C.util.find_library("Xfixes"))
        cursor=C.CDLL(C.util.find_library("Xcursor"))
        xtst=C.CDLL(C.util.find_library("Xtst"))
        P=C.c_void_p;U=C.c_ulong;I=C.c_int
        def fn(lib,name,restype,*args):
            f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
        op=fn(x11,"XOpenDisplay",P,C.c_char_p);d=op(None);self.assertTrue(d)
        close=fn(x11,"XCloseDisplay",I,P)
        root=fn(x11,"XDefaultRootWindow",U,P)(d)
        window=fn(x11,"XCreateSimpleWindow",U,P,U,I,I,C.c_uint,C.c_uint,C.c_uint,U,U)(d,root,10,10,300,250,0,0,0)
        sync=fn(x11,"XSync",I,P,I)
        fn(x11,"XMapWindow",I,P,U)(d,window);sync(d,0)
        fn(x11,"XWarpPointer",I,P,U,U,I,I,C.c_uint,C.c_uint,I,I)(d,0,window,0,0,0,0,100,100)
        imagefile=self.root/"idle.cur"
        imagefile.write_bytes(encode_xcursor([(self.im,(0,0),0)]))
        cur=fn(cursor,"XcursorFilenameLoadCursor",U,P,C.c_char_p)(d,bytes(imagefile));self.assertTrue(cur)
        fn(fixes,"XFixesSetCursorName",None,P,U,C.c_char_p)(d,cur,b"left_ptr")
        fn(x11,"XDefineCursor",I,P,U,U)(d,window,cur);sync(d,0)
        fake=fn(xtst,"XTestFakeButtonEvent",I,P,C.c_uint,I,U)
        class ImageInfo(C.Structure):
            _fields_=[("x",C.c_short),("y",C.c_short),("width",C.c_ushort),("height",C.c_ushort),
                      ("xhot",C.c_ushort),("yhot",C.c_ushort),("serial",U),("pixels",C.POINTER(U))]
        get=fn(fixes,"XFixesGetCursorImage",C.POINTER(ImageInfo),P)
        free=fn(x11,"XFree",I,P)
        def pixel():
            ret=get(d);self.assertTrue(ret)
            try:
                info=ret.contents
                return info.pixels[(info.height//2)*info.width+info.width//2]&0xffffff
            finally:free(ret)
        def wait_color(want,timeout=4):
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                if pixel()==want:return True
                time.sleep(.025)
            return False
        p=ReactiveProject(self.lib.path);p.set_idle(self.key);p.set_roles(list(ROLES))
        controller=ReactiveController(p)
        try:
            p.add_images([(Image.new("RGBA",(96,96),c),c,100) for c in ("red","green","blue")])
            controller.start(self.lib);self.assertTrue(wait_color(0xffff00))
            time.sleep(.12);fake(d,1,1,0);sync(d,0)
            colors=[];start=time.monotonic()
            while time.monotonic()-start<1.6:
                color=pixel()
                if not colors or colors[-1]!=color:colors.append(color)
                time.sleep(.035)
            self.assertTrue({0xff0000,0x008000,0x0000ff}.issubset(colors),colors)
            self.assertGreaterEqual(colors.count(0xff0000),2,colors)
            fake(d,1,0,0);sync(d,0);self.assertTrue(wait_color(0xffff00))
            controller.stop();p.clear()
            p.add_images([(Image.new("RGBA",(96,96),(i,40,120,255)),str(i),50) for i in range(MAX_FRAMES)])
            t=time.monotonic();controller.start(self.lib);load=time.monotonic()-t
            self.assertTrue(controller.running());time.sleep(.12)
            t=time.monotonic();fake(d,1,1,0);sync(d,0)
            end=t+5
            while time.monotonic()<end and pixel()==0xffff00:time.sleep(.03)
            self.assertNotEqual(pixel(),0xffff00)
            print(f"X11 BENCH: {MAX_FRAMES} frames, {len(ROLES)} roles, {len(p.aliases())} aliases; start {load:.3f}s, held visible {time.monotonic()-t:.3f}s",flush=True)
            fake(d,1,0,0);sync(d,0);self.assertTrue(wait_color(0xffff00))
            self.assertTrue(ReactiveController(p).running())
        finally:
            fake(d,1,0,0);sync(d,0);controller.stop();close(d)


if __name__=="__main__":unittest.main()
