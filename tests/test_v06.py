"""Performance invariants and save-failure stability."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from types import SimpleNamespace
import cairo
from PIL import Image
from pointdrop.app import PointDrop, ThumbnailCache, checkerboard
from pointdrop.core import Library, encode_xcursor
from pointdrop.reactive import ReactiveProject, MAX_FRAMES

class PerformanceTests(unittest.TestCase):
    def test_native_alpha_conversion_is_byte_identical(self):
        im=Image.new("RGBA",(256,256))
        im.putdata([(x,y,255-x,y) for y in range(256) for x in range(256)])
        expected=bytes(c for r,g,b,a in im.getdata() for c in ((b*a+127)//255,(g*a+127)//255,(r*a+127)//255,a))
        self.assertEqual(encode_xcursor([(im,(4,5),0)])[64:],expected)

    def test_checkerboard_repeats_and_clips(self):
        surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,100,100)
        checkerboard(cairo.Context(surface),8,8,74,60)
        surface.flush();data=bytes(surface.get_data());stride=surface.get_stride()
        def at(x,y):return data[y*stride+x*4:y*stride+x*4+4]
        self.assertEqual(at(10,10),at(34,34))
        self.assertNotEqual(at(10,10),at(22,10))
        self.assertEqual(at(0,0),b"\0"*4)
        self.assertEqual(at(83,69),b"\0"*4)

    def test_eraser_preview_coalesces_events_and_flushes(self):
        app=SimpleNamespace(preview_timer=None,refresh_preview=Mock(),editor=Mock(),source=Image.new("RGBA",(100,100),"white"))
        app.queue_preview=lambda:PointDrop.queue_preview(app)
        app.cancel_preview=lambda:PointDrop.cancel_preview(app)
        app._preview_tick=lambda:PointDrop._preview_tick(app)
        with patch("pointdrop.app.GLib.timeout_add",return_value=9) as timer,patch("pointdrop.app.GLib.source_remove") as remove:
            for x in range(10,90):PointDrop.erase(app,(x,40),1,(x-1,40))
            timer.assert_called_once_with(40,app._preview_tick)
            app.refresh_preview.assert_not_called()
            self.assertEqual(app.source.getpixel((40,40))[3],0)
            PointDrop.flush_preview(app)
            remove.assert_called_once_with(9)
            app.refresh_preview.assert_called_once_with(False)
            self.assertIsNone(app.preview_timer)

    def test_preview_tick_does_not_invalidate_editor(self):
        app=SimpleNamespace(preview_timer=9,refresh_preview=Mock(),editor=Mock())
        self.assertFalse(PointDrop._preview_tick(app))
        self.assertIsNone(app.preview_timer)
        app.refresh_preview.assert_called_once_with(False)
        app.editor.invalidate.assert_not_called()

    def test_thumbnail_cache_reuses_and_evicts(self):
        cache=ThumbnailCache(2);load=Mock(side_effect=["a","b","c","d"])
        self.assertEqual(cache.get(("id",1),load),"a")
        self.assertEqual(cache.get(("id",1),load),"a")
        self.assertEqual(load.call_count,1)
        self.assertEqual(cache.get(("id",2),load),"b")
        cache.get("other",load)
        self.assertNotIn(("id",1),cache.entries)
        self.assertEqual(len(cache.entries),2)

    def test_nonreactive_navigation_clears_timer_without_loading_images(self):
        app=SimpleNamespace(reactive_timer=9,reactive_preview_frames=[1],lib=Mock(),reactive_project=Mock())
        with patch("pointdrop.app.GLib.source_remove") as remove:
            PointDrop.stop_reactive_preview(app,False)
        remove.assert_called_once_with(9)
        self.assertEqual(app.reactive_preview_frames,[])
        app.lib.image.assert_not_called()
        app.reactive_project.frame_image.assert_not_called()

class SaveStabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.lib=Library(self.root);self.image=Image.new("RGBA",(32,32),"red")
        self.key=self.lib.add("Example",self.image,(2,3),self.image)
        self.project=ReactiveProject(self.root)
    def tearDown(self):self.temp.cleanup()
    def test_failed_add_keeps_library_and_files(self):
        with patch.object(self.lib,"save",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):self.lib.add("New",self.image,(0,0),self.image)
        self.assertEqual(list(self.lib.data["items"]),[self.key])
        self.assertEqual(len(list(self.lib.images.glob("*.png"))),1)
        self.assertEqual(len(list(self.lib.masters.glob("*.png"))),1)
    def test_failed_delete_keeps_original_assets_and_roles(self):
        self.lib.assign("Normal",self.key)
        with patch.object(self.lib,"save",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):self.lib.delete(self.key)
        self.assertIn(self.key,self.lib.data["items"])
        self.assertEqual(self.lib.data["roles"],{"Normal":self.key})
        self.assertEqual(self.lib.master(self.key).tobytes(),self.image.tobytes())
        self.assertEqual(self.lib.image(self.key).tobytes(),self.image.tobytes())
    def test_failed_role_assignment_rolls_back(self):
        with patch.object(self.lib,"save",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):self.lib.assign("Normal",self.key)
        self.assertEqual(self.lib.data["roles"],{})
    def test_unchanged_settings_do_not_touch_disk(self):
        self.lib.assign("Normal",self.key);self.project.set_idle(self.key)
        with patch.object(self.lib,"save") as lib_save,patch.object(self.project,"save") as project_save:
            self.lib.assign("Normal",self.key);self.project.set_idle(self.key);self.project.set_speed(100)
        lib_save.assert_not_called();project_save.assert_not_called()
    def test_gif_batch_single_commit_and_failure_rollback(self):
        path=self.root/"sample.gif"
        self.image.save(path,save_all=True,append_images=[Image.new("RGBA",(32,32),"blue")],duration=[80,120])
        with patch.object(self.project,"save",wraps=self.project.save) as save:
            self.assertEqual(self.project.add_gif(path),2)
        save.assert_called_once()
        old=self.project.data["frames"].copy()
        with patch.object(self.project,"save",side_effect=OSError("disk full")):
            with self.assertRaises(OSError):self.project.add_gif(path)
        self.assertEqual(self.project.data["frames"],old)
        self.assertEqual(len(list(self.project.assets.glob("*.png"))),2)
    def test_frame_limit_does_not_partially_import(self):
        path=self.root/"long.gif"
        frames=[Image.new("RGB",(4,4),(i,0,0)) for i in range(MAX_FRAMES+1)]
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=80)
        with self.assertRaises(ValueError):self.project.add_gif(path)
        self.assertEqual(self.project.data["frames"],[])
        self.assertEqual(list(self.project.assets.glob("*.png")),[])
    def test_failed_frame_removal_keeps_order_and_images(self):
        self.project.add_image(self.image,"One");self.project.add_image(self.image,"Two")
        old=self.project.data["frames"].copy()
        with patch.object(self.project,"save",side_effect=OSError("disk full")):
            for fn in (lambda:self.project.remove(0),lambda:self.project.move(0,1),self.project.clear):
                with self.assertRaises(OSError):fn()
                self.assertEqual(self.project.data["frames"],old)
                self.assertEqual(len(list(self.project.assets.glob("*.png"))),2)

if __name__=="__main__":unittest.main()
