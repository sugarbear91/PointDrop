import ctypes, ctypes.util, os, struct, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw
from pointdrop.core import Library,canvas_image
from pointdrop.viewport import Viewport,image_point,brush_radius
from pointdrop.reactive import ReactiveProject,ReactiveController,MAX_FRAMES,MAX_SIZE

class ViewTests(unittest.TestCase):
    def test_zoom_stays_anchored(self):
        v=Viewport();g=v.geometry(800,600,800,400)
        p=image_point(g,450,300)
        g=v.zoom_at(2,450,300,800,600,800,400)
        self.assertEqual(p,image_point(g,450,300))
        self.assertAlmostEqual(v.zoom,2)
    def test_pan_and_fit(self):
        v=Viewport();g=v.zoom_at(3,400,300,800,600,800,600)
        before=image_point(g,400,300);v.pan_x+=100
        after=image_point(v.geometry(800,600,800,600),400,300)
        self.assertLess(after[0],before[0])
        v.fit();self.assertEqual((v.zoom,v.pan_x,v.pan_y),(1,0,0))
    def test_zoom_brush_precision(self):
        v=Viewport();g=v.geometry(400,300,1600,1200);r=brush_radius(g,20)
        g=v.zoom_at(4,200,150,400,300,1600,1200)
        self.assertLess(brush_radius(g,20),r)
        self.assertIsNone(image_point(g,-10000,-10000))
        self.assertEqual(image_point(g,-10000,-10000,True),(0,0))
    def test_zoom_bounds(self):
        v=Viewport();v.zoom_at(100,50,50,400,300,800,600);self.assertEqual(v.zoom,12)
        v.zoom_at(.0001,50,50,400,300,800,600);self.assertEqual(v.zoom,1)

class ReactiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.lib=Library(self.root)
        im=Image.new("RGBA",(32,32),"blue")
        self.key=self.lib.add("Idle",im,(7,9),im)
        self.project=ReactiveProject(self.root);self.project.set_idle(self.key)
    def tearDown(self):self.temp.cleanup()
    def test_frames_native_and_hotspot(self):
        self.project.add_image(Image.new("RGBA",(128,96),"red"),"Red",80)
        self.project.add_image(Image.new("RGBA",(96,128),"green"),"Green",140)
        self.project.set_speed(200)
        idle,frames=self.project.render(self.lib)
        self.assertEqual(idle[1],(7,9));self.assertEqual([f[2] for f in frames],[40,70])
        self.assertTrue(all(f[0].size==(32,32) and f[1]==(7,9) for f in frames))
        idle_path,active_path=self.project.write_native(self.lib)
        data=active_path.read_bytes();self.assertEqual(data[:4],b"Xcur")
        self.assertEqual(struct.unpack_from("<I",data,12)[0],2)
        libname=ctypes.util.find_library("Xcursor")
        if libname:
            lib=ctypes.CDLL(libname)
            class CursorImage(ctypes.Structure):
                _fields_=[(s,ctypes.c_uint) for s in ("version","size","width","height","xhot","yhot","delay")]+[("pixels",ctypes.POINTER(ctypes.c_uint32))]
            class Images(ctypes.Structure):
                _fields_=[("nimage",ctypes.c_int),("images",ctypes.POINTER(ctypes.POINTER(CursorImage))),("name",ctypes.c_char_p)]
            lib.XcursorFilenameLoadImages.argtypes=[ctypes.c_char_p,ctypes.c_int]
            lib.XcursorFilenameLoadImages.restype=ctypes.POINTER(Images)
            lib.XcursorImagesDestroy.argtypes=[ctypes.POINTER(Images)]
            ptr=lib.XcursorFilenameLoadImages(bytes(active_path),32);self.assertTrue(ptr)
            try:
                self.assertEqual(ptr.contents.nimage,2)
                self.assertEqual([ptr.contents.images[i].contents.delay for i in range(2)],[40,70])
            finally:lib.XcursorImagesDestroy(ptr)
    def test_gif_sequence(self):
        path=self.root/"sample.gif"
        a=Image.new("RGB",(40,30),"red");b=Image.new("RGB",(40,30),"green")
        a.save(path,save_all=True,append_images=[b],duration=[80,160],loop=0)
        self.assertEqual(self.project.add_gif(path),2)
        reopened=ReactiveProject(self.root)
        self.assertEqual([f["delay"] for f in reopened.data["frames"]],[80,160])
        self.assertEqual(reopened.frame_image(0).size,(96,96))
        reopened.move(0,1);self.assertEqual(reopened.data["frames"][0]["delay"],160)
        reopened.remove(0);self.assertEqual(len(reopened.data["frames"]),1)
        reopened.clear();self.assertEqual(len(reopened.data["frames"]),0)
    def test_limit(self):
        for i in range(MAX_FRAMES):self.project.add_image(Image.new("RGBA",(8,8),"red"),str(i))
        with self.assertRaises(ValueError):self.project.add_image(Image.new("RGBA",(8,8),"red"),"extra")
        big=self.lib.add("Large",Image.new("RGBA",(128,128),"blue"),(0,0))
        self.project.set_idle(big)
        with self.assertRaises(ValueError):self.project.render(self.lib)
    def test_controller_process_lifecycle(self):
        self.project.add_image(Image.new("RGBA",(32,32),"green"),"Pressed")
        helper=self.root/"fake-helper"
        # Test process bookkeeping without needing a live X display.
        helper.write_text("#!"+sys.executable+"\nimport sys,signal,time\nif '--probe' in sys.argv:sys.exit(0)\nsignal.signal(signal.SIGTERM,lambda *_:sys.exit(0))\nprint('READY',flush=True)\nwhile True:time.sleep(.02)\n")
        helper.chmod(0o755)
        ctl=ReactiveController(self.project,helper)
        try:
            with patch.dict(os.environ,{"XDG_SESSION_TYPE":"x11"}):
                ctl.start(self.lib)
                self.assertTrue(ctl.running());self.assertTrue(ReactiveController(self.project,helper).running())
            ctl.stop();self.assertFalse(ctl.running())
        finally:ctl.stop()
    def test_set_pressed_replaces_existing_frames(self):
        old=self.project.add_image(Image.new("RGBA",(32,32),"red"),"Old")
        self.project.add_image(Image.new("RGBA",(32,32),"green"),"Extra")
        self.project.set_pressed(Image.new("RGBA",(32,32),"blue"),"Cat")
        # Undo retains the former frames until the app closes.
        self.assertTrue(self.project.undo_frames())
        self.assertEqual([f["name"] for f in self.project.data["frames"]],["Old","Extra"])
        self.project.set_pressed(Image.new("RGBA",(32,32),"blue"),"Cat")
        self.project.discard_history()
        reopened=ReactiveProject(self.root)
        self.assertEqual([f["name"] for f in reopened.data["frames"]],["Cat"])
        self.assertEqual(len(list(reopened.assets.glob("*.png"))),1)
        self.assertFalse((reopened.assets/(old["id"]+".png")).exists())
        self.assertEqual(reopened.frame_image(0).getpixel((48,48)),(0,0,255,255))
        self.assertEqual(reopened.data["idle"],self.key)
    def test_set_pressed_save_failure_preserves_sequence(self):
        old=self.project.add_image(Image.new("RGBA",(32,32),"red"),"Old")
        with patch.object(self.project,"save",side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                self.project.set_pressed(Image.new("RGBA",(32,32),"blue"),"New")
        self.assertEqual(self.project.data["frames"],[old])
        self.assertEqual(len(list(self.project.assets.glob("*.png"))),1)
    def test_repeated_press_release_with_resource_remapping(self):
        import subprocess,shutil
        cc=shutil.which("cc")
        if not cc:self.skipTest("C compiler unavailable")
        root=Path(__file__).resolve().parents[1]
        helper=self.root/"mock-native"
        subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror",
                        str(root/"native/reactive.c"),str(root/"tests/fake_x11.c"),
                        "-o",str(helper)],check=True)
        result=subprocess.run([str(helper),"--run","idle","active","left_ptr","default"],
                              capture_output=True,text=True,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("READY",result.stdout)
        grouped=subprocess.run([str(helper),"--run","idle","active","left_ptr=left_ptr","default=left_ptr"],
                               capture_output=True,text=True,timeout=5,
                               env=dict(os.environ,POINTDROP_TEST_GROUPED="1"))
        self.assertEqual(grouped.returncode,0,grouped.stderr)
        self.assertIn("READY",grouped.stdout)
        restore=subprocess.run([str(helper),"--refresh-theme","Mint-Y","24","left_ptr","left_ptr","default","left_ptr"],
                               capture_output=True,text=True,timeout=5)
        self.assertEqual(restore.returncode,0,restore.stderr)
    def test_roles_migrate_and_persist(self):
        self.assertEqual(self.project.selected_roles(),("Normal",))
        self.project.set_roles(["Link","Text","Link"])
        reopened=ReactiveProject(self.root)
        self.assertEqual(reopened.selected_roles(),("Link","Text"))
        self.assertIn("hand2",reopened.aliases());self.assertIn("xterm",reopened.aliases())
        self.assertNotIn("left_ptr",reopened.aliases())
        other=self.lib.add("Other",Image.new("RGBA",(24,24),"green"),(0,0))
        self.lib.assign("Normal",other)
        self.assertEqual(reopened.assign_idle(self.lib),{"Link","Text"})
        self.assertEqual(self.lib.data["roles"]["Normal"],other)
        self.assertEqual(self.lib.data["roles"]["Link"],self.key)
    def test_invalid_roles(self):
        with self.assertRaises(ValueError):self.project.set_roles(["Unknown"])
        from pointdrop.core import ROLES
        self.project.set_roles(list(ROLES))
        self.assertEqual(len(self.project.selected_roles()),16)
        self.assertEqual(len(self.project.native_aliases()),63)
        self.assertIn("default=left_ptr",self.project.native_aliases())
        self.project.set_roles([])
        with self.assertRaises(ValueError):self.project.aliases()
    def test_native_helper_state(self):
        helper=Path(__file__).resolve().parents[1]/"pointdrop"/"pointdrop-reactive"
        if not helper.is_file():self.skipTest("build native helper first")
        import subprocess
        self.assertEqual(subprocess.run([str(helper),"--self-test"]).returncode,0)

if __name__=="__main__":unittest.main()
