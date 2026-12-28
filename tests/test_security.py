"""Regression tests for untrusted packages and personal data separation."""
import copy
import io
import json
import os
import stat
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image, PngImagePlugin
from pointdrop.core import Library, load_image, package_entries, package_manifest, package_png
from pointdrop.portable import export_animation, read_animation
from pointdrop.reactive import ReactiveProject

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.lib=Library(self.root/"source")
        self.key=self.lib.add("Private photo",Image.new("RGBA",(24,24),"blue"),(3,3))
        self.dest=Library(self.root/"dest")
        self.pack=self.root/"test.pdrop"
        self.lib.export(self.pack)
    def tearDown(self):
        self.temp.cleanup()
    def files(self):
        with zipfile.ZipFile(self.pack) as z:return {k:z.read(k) for k in z.namelist()}
    def write(self,files):
        with zipfile.ZipFile(self.pack,"w",zipfile.ZIP_DEFLATED) as z:
            for k,v in files.items():z.writestr(k,v)
    def assert_rejected(self):
        before=copy.deepcopy(self.dest.data)
        with self.assertRaises((ValueError, KeyError, OSError)):self.dest.import_pack(self.pack)
        self.assertEqual(self.dest.data,before)
        self.assertEqual(list(self.dest.images.iterdir()),[])
    def test_unsafe_archive_path_rejected(self):
        files=self.files();files["../outside.png"]=b"not an image";self.write(files)
        self.assert_rejected();self.assertFalse((self.root/"outside.png").exists())
    def test_duplicate_archive_name_rejected(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            with zipfile.ZipFile(self.pack,"a") as z:z.writestr("manifest.json","{}")
        self.assert_rejected()
    def test_duplicate_json_key_rejected(self):
        files=self.files();files["manifest.json"]=b'{"format":"pointdrop-1","items":{},"items":{}}'
        self.write(files);self.assert_rejected()
    def test_invalid_roles_do_not_partially_import(self):
        files=self.files();m=json.loads(files["manifest.json"]);m["roles"]={"Normal":[]}
        files["manifest.json"]=json.dumps(m);self.write(files);self.assert_rejected()
    def test_png_only_and_dimensions(self):
        files=self.files()
        for fmt,size in (("BMP",(24,24)),("PNG",(257,257))):
            buf=io.BytesIO();Image.new("RGB",size).save(buf,format=fmt)
            files["images/"+self.key+".png"]=buf.getvalue()
            self.write(files);self.assert_rejected()
    def test_oversize_master_rejected(self):
        files=self.files();buf=io.BytesIO();Image.new("RGB",(1601,1)).save(buf,format="PNG")
        files["masters/"+self.key+".png"]=buf.getvalue();self.write(files);self.assert_rejected()
    def test_unsupported_archive_entry_rejected(self):
        info=zipfile.ZipInfo("unexpected");info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
        with zipfile.ZipFile(self.pack,"a") as z:z.writestr(info,"../somewhere")
        self.assert_rejected()
    def test_import_disk_failure_rolls_back(self):
        with patch.object(self.dest,"save",side_effect=OSError("disk full")):
            self.assert_rejected()
        self.assertFalse(any(self.dest.path.glob("import-*")))
    def test_legacy_metadata_removed_on_export(self):
        # Simulate a pre-hardening saved master that still contains private metadata.
        path=self.lib.masters/(self.key+".png");info=PngImagePlugin.PngInfo();info.add_text("GPS","private")
        im=Image.new("RGBA",(100,100),"red");im.save(path,pnginfo=info)
        self.assertEqual(load_image(path).info,{})
        self.lib.export(self.pack)
        with zipfile.ZipFile(self.pack) as z:
            with Image.open(io.BytesIO(z.read("masters/"+self.key+".png"))) as exported:
                self.assertNotIn("GPS",exported.info)
                self.assertEqual(exported.tobytes(),im.tobytes())
        project=ReactiveProject(self.lib.path);project.set_idle(self.key)
        project.set_pressed(Image.new("RGBA",(96,96),"red"),"Held")
        animation=self.root/"test.pdropanime";export_animation(project,self.lib,animation)
        with zipfile.ZipFile(animation) as z:
            with Image.open(io.BytesIO(z.read("master.png"))) as exported:self.assertNotIn("GPS",exported.info)
    def test_private_local_data_and_empty_fresh_profile(self):
        self.lib.path.chmod(0o755)
        self.assertEqual(len(Library(self.lib.path).data["items"]),1)
        self.assertEqual(stat.S_IMODE(self.lib.path.stat().st_mode),0o700)
        self.assertEqual(stat.S_IMODE(self.lib.db.stat().st_mode),0o600)
        fresh=Library(self.root/"fresh")
        self.assertEqual(fresh.data["items"],{})
        self.assertEqual(fresh.data["roles"],{})
        self.assertEqual(ReactiveProject(fresh.path).data["frames"],[])
    def test_animation_rejects_unexpected_entries(self):
        project=ReactiveProject(self.lib.path);project.set_idle(self.key)
        project.set_pressed(Image.new("RGBA",(96,96),"red"),"Held")
        animation=self.root/"test.pdropanime";export_animation(project,self.lib,animation)
        with zipfile.ZipFile(animation,"a") as z:z.writestr("extra.sh","not executed")
        with self.assertRaises(ValueError):read_animation(animation)

if __name__=="__main__":unittest.main()
