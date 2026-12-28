"""Profile concurrency and local-data regression tests."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from pointdrop.profile import ProfileLock, ProfileBusyError
from pointdrop.core import Library, xfce_get, xfce_set
from pointdrop.reactive import ReactiveProject
from pointdrop.user_install import uninstall
from pointdrop import recover

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"pointdrop"
    def tearDown(self):
        self.temp.cleanup()
    def test_exclusive_then_reopen(self):
        with ProfileLock(self.path):
            with self.assertRaises(ProfileBusyError):
                with ProfileLock(self.path):pass
        with ProfileLock(self.path):pass
        self.assertEqual((self.path/"editor.lock").stat().st_mode & 0o777,0o600)
    def test_different_profiles(self):
        with ProfileLock(self.path), ProfileLock(self.path.parent/"other"):pass
    def test_crash_releases_lock(self):
        code="from pointdrop.profile import ProfileLock; import sys,time\nwith ProfileLock(sys.argv[1]):\n print('ready',flush=True);time.sleep(60)"
        p=subprocess.Popen([sys.executable,"-c",code,str(self.path)],stdout=subprocess.PIPE,text=True)
        try:
            self.assertEqual(p.stdout.readline().strip(),"ready")
            with self.assertRaises(ProfileBusyError):
                with ProfileLock(self.path):pass
        finally:
            p.kill();p.wait();p.stdout.close()
        with ProfileLock(self.path):pass
    def test_symlink_refused(self):
        self.path.mkdir()
        target=self.path.parent/"target";target.write_text("unchanged")
        (self.path/"editor.lock").symlink_to(target)
        with self.assertRaises(OSError):
            with ProfileLock(self.path):pass
        self.assertEqual(target.read_text(),"unchanged")
    def test_hardlink_refused(self):
        self.path.mkdir()
        target=self.path.parent/"target";target.write_text("unchanged")
        os.link(target,self.path/"editor.lock")
        with self.assertRaises(ValueError):
            with ProfileLock(self.path):pass
        self.assertEqual(target.read_text(),"unchanged")
    def test_uninstall_refuses_open_editor(self):
        root=self.path.parent/"pointdrop-app"
        (root/"pointdrop").mkdir(parents=True)
        (root/"pointdrop"/"__init__.py").write_text("app")
        with ProfileLock(self.path),self.assertRaises(ProfileBusyError):
            uninstall(self.path.parent,root)
        self.assertTrue((root/"pointdrop"/"__init__.py").exists())
    def test_restore_refuses_open_editor(self):
        with ProfileLock(self.path),patch.object(recover,"ProfileLock",lambda:ProfileLock(self.path)),self.assertRaises(ProfileBusyError):
            recover.main()
    def test_invalid_library_is_not_reset(self):
        lib=Library(self.path)
        for data in [b"not json",b"[]",b'{"items":{"../bad":{}},"roles":{}}']:
            lib.db.write_bytes(data)
            with self.assertRaises(ValueError):Library(self.path)
            self.assertEqual(lib.db.read_bytes(),data)
    def test_legacy_library_and_reactive_manifest(self):
        lib=Library(self.path);key=lib.add("Test",Image.new("RGBA",(32,32)),(2,3))
        del lib.data["items"][key]["favorite"];lib.save()
        p=ReactiveProject(self.path);p.set_idle(key);p.add_image(Image.new("RGBA",(32,32)),"Held")
        del p.data["roles"];p.save()
        before=lib.db.read_bytes();manifest=p.manifest.read_bytes()
        self.assertFalse(Library(self.path).data["items"][key]["favorite"])
        self.assertEqual(ReactiveProject(self.path).selected_roles(),("Normal",))
        self.assertEqual(lib.db.read_bytes(),before)
        self.assertEqual(p.manifest.read_bytes(),manifest)
    def test_invalid_reactive_not_reset(self):
        p=ReactiveProject(self.path)
        for data in [b"invalid",b"[]",b'{"frames":[{"id":"../bad"}],"speed":100}']:
            p.manifest.write_bytes(data)
            with self.assertRaises(ValueError):ReactiveProject(self.path)
            self.assertEqual(p.manifest.read_bytes(),data)
    def test_xfce_command_timeout(self):
        with patch("pointdrop.core.subprocess.check_output",return_value="Default\n") as get,patch("pointdrop.core.subprocess.run") as set_:
            self.assertEqual(xfce_get(),"Default")
            xfce_set("Default")
            self.assertEqual(get.call_args.kwargs["timeout"],5)
            self.assertEqual(set_.call_args.kwargs["timeout"],5)
