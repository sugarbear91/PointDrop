import subprocess
import sys
import unittest


class RuntimeSecurityTests(unittest.TestCase):
    def test_arithmetic_blocked_in_application_process(self):
        code = ("from pointdrop.security import protect_runtime,verify_runtime;"
                "protect_runtime(); protect_runtime(); assert verify_runtime();"
                "from PIL import Image,ImageDraw,ImageFilter,_imagingmath; assert not hasattr(_imagingmath, 'div_I') and not hasattr(_imagingmath, 'mod_I'); "
                "im=Image.new('RGBA',(8,8)); ImageDraw.Draw(im).rectangle((1,1,6,6),fill='red'); "
                "assert im.getpixel((3,3))==(255,0,0,255); "
                "import io; buf=io.BytesIO(); im.save(buf,format='GIF'); buf.seek(0); "
                "assert Image.open(buf,formats=['GIF']).convert('RGBA').getpixel((3,3))==(255,0,0,255)")
        subprocess.run([sys.executable,"-c",code],check=True)
