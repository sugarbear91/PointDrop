import ctypes, ctypes.util, tempfile, unittest, struct, zipfile, json
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw
from pointdrop.core import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.lib=Library(self.root/"library")
        self.im=Image.new("RGBA",(32,32),(0,0,0,0));ImageDraw.Draw(self.im).rectangle((4,5,20,20),fill=(255,80,40,255))
        self.key=self.lib.add("Example",self.im,(4,5))
    def tearDown(self):self.temp.cleanup()
    def test_hotspot(self): self.assertEqual(suggest_hotspot(self.im),(4,5))
    def test_resize(self): self.assertEqual(canvas_image(self.im,128).size,(128,128))
    def test_pack(self):
        self.lib.assign("Normal",self.key);p=self.root/"backup.pdrop";self.lib.export(p)
        dest=Library(self.root/"imported");self.assertEqual(dest.import_pack(p),1)
        k=dest.data["roles"]["Normal"];self.assertEqual(dest.data["items"][k]["hotspot"],[4,5]);self.assertEqual(dest.image(k).tobytes(),self.im.tobytes())
    def test_native_xcursor(self):
        path=self.root/"test.xcursor";path.write_bytes(encode_xcursor([(self.im,(4,5),0)]))
        self.assertEqual(path.read_bytes()[:4],b"Xcur")
        libname=ctypes.util.find_library("Xcursor")
        if not libname:self.skipTest("libXcursor unavailable")
        lib=ctypes.CDLL(libname)
        class XImage(ctypes.Structure):
            _fields_=[(s,ctypes.c_uint) for s in ("version","size","width","height","xhot","yhot","delay")]+[("pixels",ctypes.POINTER(ctypes.c_uint32))]
        lib.XcursorFilenameLoadImage.argtypes=[ctypes.c_char_p,ctypes.c_int];lib.XcursorFilenameLoadImage.restype=ctypes.POINTER(XImage)
        lib.XcursorImageDestroy.argtypes=[ctypes.POINTER(XImage)]
        ptr=lib.XcursorFilenameLoadImage(bytes(path),32);self.assertTrue(ptr)
        try:
            self.assertEqual((ptr.contents.width,ptr.contents.height,ptr.contents.xhot,ptr.contents.yhot),(32,32,4,5))
            self.assertEqual(ptr.contents.pixels[5*32+4],0xffff5028)
        finally:lib.XcursorImageDestroy(ptr)
    def test_roles(self):
        self.lib.assign("Normal",self.key);self.lib.assign("Move",self.key)
        name=build_theme(self.lib,"Adwaita",self.root/"icons",{"Normal":self.key})
        p=self.root/"icons"/name
        self.assertTrue((p/"cursors"/"default").is_file());self.assertFalse((p/"cursors"/"fleur").exists())
        self.assertIn("Inherits=Adwaita",(p/"index.theme").read_text())
    def test_restore(self):
        self.lib.assign("Normal",self.key)
        with patch("pointdrop.core.xfce_get",side_effect=["Adwaita","PointDrop-test"]),patch("pointdrop.core.build_theme",return_value="PointDrop-test"),patch("pointdrop.core.xfce_set") as setter:
            apply(self.lib,{"Normal"});setter.assert_called_with("PointDrop-test")
        with patch("pointdrop.core.xfce_get",side_effect=["PointDrop-test","Adwaita"]),patch("pointdrop.core.xfce_set") as setter:
            apply(self.lib,set());setter.assert_called_with("Adwaita")
        self.assertIsNone(self.lib.data["active"])
    def test_restore_when_active_record_is_stale(self):
        self.lib.assign("Normal",self.key)
        self.lib.data.update(active="PointDrop-old",original="Mint-Y",enabled=["Normal"])
        with patch("pointdrop.core.xfce_get",side_effect=["PointDrop-other","Mint-Y"]),patch("pointdrop.core.xfce_set") as setter:
            self.assertEqual(apply(self.lib,set()),"Mint-Y")
            setter.assert_called_once_with("Mint-Y")
        self.assertEqual(self.lib.data["last_original"],"Mint-Y")
        self.assertEqual(self.lib.data["enabled"],[])
        self.assertEqual(self.lib.data["roles"]["Normal"],self.key)
    def test_recover_original_from_generated_theme(self):
        root=self.root/"icons";self.lib.assign("Normal",self.key)
        current=build_theme(self.lib,"DMZ-White",root)
        self.lib.data.update(active=None,original=None)
        self.assertEqual(original_theme(self.lib,current,root),"DMZ-White")
    def test_restore_failure_keeps_recovery_data(self):
        self.lib.data.update(active="PointDrop-old",original="Mint-Y",enabled=["Normal"])
        with patch("pointdrop.core.xfce_get",return_value="PointDrop-other"),patch("pointdrop.core.xfce_set"):
            with self.assertRaises(RuntimeError):apply(self.lib,set())
        self.assertEqual(self.lib.data["active"],"PointDrop-old")
        self.assertEqual(self.lib.data["original"],"Mint-Y")
    def test_generated_theme_cleanup_preserves_active_and_user_files(self):
        root=self.root/"icons";self.lib.assign("Normal",self.key)
        active=build_theme(self.lib,"Adwaita",root)
        stale=build_theme(self.lib,"Adwaita",root)
        modified=build_theme(self.lib,"Adwaita",root)
        (root/modified/"personal-note.txt").write_text("keep")
        personal=root/"My-Custom-Theme";personal.mkdir()
        unrelated=root/"PointDrop-0123456789ab";unrelated.mkdir()
        (unrelated/"index.theme").write_text("[Icon Theme]\nName=My theme\nInherits=Adwaita\n")
        self.assertEqual(cleanup_generated_themes(active,root),1)
        self.assertFalse((root/stale).exists())
        self.assertTrue((root/active).exists())
        self.assertTrue((root/modified).exists())
        self.assertTrue(personal.exists());self.assertTrue(unrelated.exists())
        self.assertIn(self.key,self.lib.data["items"])
        self.assertEqual(cleanup_generated_themes("Adwaita",root),1)
        self.assertFalse((root/active).exists())
    def test_unknown_original_never_guesses(self):
        with self.assertRaises(ValueError):original_theme(self.lib,"PointDrop-unknown",self.root/"icons")
    def test_hotspot_mapping(self):
        self.assertEqual(map_hotspot((511,511),512,24),(23,23))
        self.assertEqual(map_hotspot((0,0),512,24),(0,0))
        self.assertEqual(map_hotspot((12,12),24,48),(25,25))
    def test_small_cursor_render(self):
        im=Image.new("RGBA",(640,960),(0,0,0,0))
        ImageDraw.Draw(im).ellipse((20,20,600,900),fill=(160,80,40,255))
        original=im.tobytes()
        small=canvas_image(im,24,True)
        self.assertEqual(small.size,(24,24));self.assertEqual(im.tobytes(),original)
        self.assertEqual(small.getchannel("A").tobytes(),canvas_image(im,24,False).getchannel("A").tobytes())
        self.assertGreater(sum(0<a<255 for a in small.getchannel("A").getdata()),0)
    def test_outline(self):
        im=Image.new("RGBA",(60,60),"white")
        ImageDraw.Draw(im).rectangle((10,10,49,49),fill="black")
        out=polygon_cutout(im,[(10,10),(49,10),(49,49),(10,49)])
        self.assertLess(out.width,60)
        self.assertEqual(out.getpixel((out.width//2,out.height//2)),(0,0,0,255))
    def test_master_roundtrip(self):
        src=Image.new("RGBA",(400,250),"red")
        key=self.lib.add("Large master",canvas_image(src,24), (1,1),src)
        self.assertEqual(self.lib.master(key).size,(400,250))
        p=self.root/"backup-with-master.pdrop";self.lib.export(p,[key])
        dest=Library(self.root/"dest");dest.import_pack(p)
        k=next(iter(dest.data["items"]))
        self.assertEqual(dest.image(k).size,(24,24));self.assertEqual(dest.master(k).size,(400,250))
    def test_undo_50_steps(self):
        history=EditHistory(self.root/"cache")
        try:
            im=Image.new("RGBA",(64,64),"white")
            expected=[]
            for i in range(50):
                expected.append(im.tobytes());history.push(im,(4,5),48)
                erase_stroke(im,(i+2,20),1)
            self.assertEqual(len(history),50)
            for original in reversed(expected):
                restored,hot,size=history.pop()
                self.assertEqual(restored.tobytes(),original)
                self.assertEqual((hot,size),((4,5),48))
            self.assertEqual(len(history),0);self.assertIsNone(history.pop())
        finally:history.close()
    def test_eraser_sizes_and_continuous_stroke(self):
        im=Image.new("RGBA",(100,100),"white")
        erase_stroke(im,(50,50),3)
        self.assertEqual(im.getpixel((53,50))[3],0)
        self.assertEqual(im.getpixel((54,50))[3],255)
        erase_stroke(im,(70,70),10,(20,70))
        self.assertEqual(im.getpixel((45,70))[3],0)
        self.assertEqual(im.getpixel((70,80))[3],0)
        self.assertEqual(im.getpixel((70,81))[3],255)
    def test_update_keeps_role_and_favorite(self):
        self.lib.assign("Normal",self.key);self.lib.assign("Move",self.key)
        self.lib.data["items"][self.key]["favorite"]=True
        master=Image.new("RGBA",(300,180),"blue")
        self.lib.update(self.key,"Edited",canvas_image(master,48),(3,7),master,False)
        reopened=Library(self.root/"library")
        self.assertEqual(len(reopened.data["items"]),1)
        self.assertEqual(reopened.data["roles"],{"Normal":self.key,"Move":self.key})
        m=reopened.data["items"][self.key]
        self.assertEqual((m["name"],m["size"],m["revision"],m["hotspot"]),("Edited",48,2,[3,7]))
        self.assertTrue(m["favorite"]);self.assertFalse(m["detail"])
        self.assertEqual(reopened.master(self.key).size,(300,180))
    def test_copy_name_distinction(self):
        key2=self.lib.add("Example",self.im,(4,5))
        key3=self.lib.add("example",self.im,(4,5))
        self.assertEqual(self.lib.data["items"][key2]["name"],"Example (2)")
        self.assertEqual(self.lib.data["items"][key3]["name"],"example (3)")
        self.assertNotEqual(key2,self.key)
    def test_update_failure_rolls_back(self):
        before=self.lib.image(self.key).tobytes();meta=self.lib.data["items"][self.key].copy()
        with patch.object(self.lib,"save",side_effect=OSError("test failure")):
            with self.assertRaises(OSError):
                self.lib.update(self.key,"changed",Image.new("RGBA",(32,32),"red"),(1,1),self.im)
        self.assertEqual(self.lib.image(self.key).tobytes(),before)
        self.assertEqual(self.lib.data["items"][self.key],meta)
    def test_history_clears(self):
        history=EditHistory(self.root/"cache")
        path=history.path
        history.push(self.im,(4,5),32)
        history.clear();self.assertEqual(len(history),0);self.assertFalse(list(path.iterdir()))
        history.close();self.assertFalse(path.exists())
if __name__=="__main__":unittest.main()
