"""Small, offline, read-only installation diagnostics and GUI entry point."""
import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from . import __version__
from .security import protect_runtime, verify_runtime

HELPER=Path(__file__).with_name("pointdrop-reactive")
PACKAGES="python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-pil xfconf libx11-6 libxfixes3 libxcursor1"

def command_ok(args,timeout=4):
    try:
        result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
        return result.returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False

def installation_checks():
    checks=[]
    checks.append((sys.version_info >= (3,9),"Python 3.9 or newer ("+platform.python_version()+")"))
    try:
        protect_runtime()
        import PIL
        from .core import LANCZOS, canvas_image
        from PIL import Image
        canvas_image(Image.new("RGBA",(2,3)),16)
        checks.append((True,"Pillow image support ("+PIL.__version__+")"))
    except Exception:
        checks.append((False,"Pillow image support"))
    try:
        from .app import PointDrop
        from gi.repository import Gtk
        checks.append((True,f"GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()} and Cairo"))
    except Exception:
        checks.append((False,"GTK 3, PyGObject and Cairo"))
    checks.append((bool(shutil.which("xfconf-query")),"XFCE settings command"))
    try: checks.append((verify_runtime(),"Unused Pillow integer division/modulo disabled in Point Drop"))
    except (ImportError,RuntimeError): checks.append((False,"Pillow arithmetic protection"))
    checks.append((HELPER.is_file() and command_ok([str(HELPER),"--self-test"]),"Native cursor helper and X11 libraries"))
    return checks

def session_checks():
    session=os.environ.get("XDG_SESSION_TYPE","unknown").lower()
    x11=session!="wayland" and bool(os.environ.get("DISPLAY"))
    return [
        (x11,"X11 desktop session"),
        (x11 and command_ok([str(HELPER),"--probe"]),"X11 cursor extension (XFixes)"),
        (x11 and command_ok(["xfconf-query","-c","xsettings","-p","/Gtk/CursorThemeName"]),"XFCE cursor theme settings"),
    ]

def report(include_session):
    print(f"Point Drop {__version__} — installation check")
    print("System:",platform.system(),platform.machine())
    checks=installation_checks()
    if include_session:checks+=session_checks()
    for ok,name in checks:print(("PASS" if ok else "FAIL")+": "+name)
    if not all(ok for ok,_ in checks):
        if not all(ok for ok,_ in checks[:6]):
            print("On Mint/XFCE, install missing dependencies through APT:")
            print("sudo apt install "+PACKAGES)
            print("If the native helper still fails, verify architecture and reinstall the correct release.")
        if include_session:print("For system cursor changes, run from your logged-in XFCE X11 desktop.")
        return 1
    print("Checks passed. No cursor settings or personal files were changed.")
    return 0

def main(argv=None):
    parser=argparse.ArgumentParser(prog="pointdrop",description="Offline cursor creator for XFCE X11")
    parser.add_argument("--version",action="version",version="Point Drop "+__version__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--doctor",action="store_true",help="check dependencies and desktop session without changing them")
    group.add_argument("--check-install",action="store_true",help="check installed components without requiring a desktop")
    group.add_argument("--uninstall-user",action="store_true",help="remove the ZIP-installed application, retaining the personal library")
    parser.add_argument("package",nargs="?",help="optional local Point Drop package to import")
    args=parser.parse_args(argv)
    if args.package and (args.doctor or args.check_install or args.uninstall_user):parser.error("choose either a package or a maintenance option")
    if args.doctor or args.check_install:return report(args.doctor)
    if os.getuid()==0:
        print("Run Point Drop as your normal desktop user, not with sudo.",file=sys.stderr)
        return 1
    if args.uninstall_user:
        from .user_install import uninstall
        try:uninstall()
        except (OSError,ValueError,RuntimeError) as exc:print(str(exc),file=sys.stderr);return 1
        return 0
    try:
        protect_runtime()
        from .app import main as gui_main
        from gi.repository import Gtk
    except (ImportError,ValueError,RuntimeError) as exc:
        print(f"Could not load Point Drop: {exc}. Run pointdrop --doctor.",file=sys.stderr)
        return 1
    if not Gtk.init_check()[0]:
        print("Cannot open a graphical display. Run Point Drop from your desktop, or use --doctor.",file=sys.stderr)
        return 1
    return gui_main(args.package)

if __name__=="__main__":sys.exit(main())
