"""Distribution diagnostics, portable-user uninstall, and compatibility tests."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from pointdrop import __version__
from pointdrop import cli
from pointdrop.core import LANCZOS, canvas_image
from pointdrop.user_install import uninstall

class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.data=Path(self.temp.name)
        self.root=self.data/"pointdrop-app"
        (self.root/"pointdrop").mkdir(parents=True)
        (self.root/"pointdrop"/"__init__.py").write_text("version")
        (self.root/"pointdrop"/"app.py").write_text("app")
        (self.root/"launch.sh").write_text("launch")
        self.lib=self.data/"pointdrop"
        self.lib.mkdir()
        (self.lib/"library.json").write_text(json.dumps({"items":{"cursor":{}},"active":None}))
    def tearDown(self):self.temp.cleanup()
    def test_version_needs_no_gui_or_library(self):
        env=dict(os.environ,XDG_DATA_HOME=str(self.data/"fresh"))
        r=subprocess.run([sys.executable,"-m","pointdrop.cli","--version"],env=env,capture_output=True,text=True,check=True)
        self.assertIn(__version__,r.stdout)
        self.assertFalse((self.data/"fresh").exists())
    def test_diagnostics_no_session(self):
        checks=[(True,"test")]*5
        with patch.object(cli,"installation_checks",return_value=checks),patch.object(cli,"session_checks",return_value=[(False,"X11")]),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--check-install"]),0)
            self.assertEqual(cli.main(["--doctor"]),1)
    def test_failed_runtime_check_returns_nonzero(self):
        with patch.object(cli,"installation_checks",return_value=[(False,"Pillow")]),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--check-install"]),1)
    def test_older_pillow_lanczos_compatibility(self):
        self.assertEqual(LANCZOS,1)
        self.assertEqual(canvas_image(Image.new("RGBA",(30,40),"red"),16).size,(16,16))
    def test_uninstall_preserves_data_and_unknown_files(self):
        unknown=self.root/"notes.txt";unknown.write_text("Personal note")
        before=(self.lib/"library.json").read_bytes()
        with patch.dict(os.environ,{"DISPLAY":""}),contextlib.redirect_stdout(io.StringIO()):
            uninstall(self.data,self.root)
        self.assertFalse((self.root/"launch.sh").exists())
        self.assertFalse((self.root/"pointdrop"/"app.py").exists())
        self.assertEqual((self.lib/"library.json").read_bytes(),before)
        self.assertEqual(unknown.read_text(),"Personal note")
    def test_uninstall_refuses_active_cursor(self):
        (self.lib/"library.json").write_text(json.dumps({"active":"PointDrop-abcdef123456"}))
        with self.assertRaises(ValueError):uninstall(self.data,self.root)
        self.assertTrue((self.root/"launch.sh").exists())
    def test_uninstall_refuses_recorded_reactive_engine(self):
        (self.lib/"reactive").mkdir();(self.lib/"reactive"/"process.json").write_text("{}")
        with self.assertRaises(ValueError):uninstall(self.data,self.root)
        self.assertTrue((self.root/"launch.sh").exists())
    def test_uninstall_refuses_system_package(self):
        with self.assertRaises(ValueError):uninstall(self.data,self.data/"system-app")
    def test_uninstall_keeps_custom_launcher(self):
        desktop=self.data/"applications"/"pointdrop.desktop";desktop.parent.mkdir()
        desktop.write_text("My customized launcher")
        with patch.dict(os.environ,{"DISPLAY":""}),contextlib.redirect_stdout(io.StringIO()):
            uninstall(self.data,self.root)
        self.assertEqual(desktop.read_text(),"My customized launcher")
    def test_uninstall_does_not_follow_symlinked_icon_dir(self):
        outside=self.data/"other";outside.mkdir();file=outside/"pointdrop.png";file.write_text("keep")
        (self.root/"pointdrop"/"icons").symlink_to(outside,target_is_directory=True)
        with patch.dict(os.environ,{"DISPLAY":""}),contextlib.redirect_stdout(io.StringIO()):
            uninstall(self.data,self.root)
        self.assertEqual(file.read_text(),"keep")

if __name__=="__main__":unittest.main()
