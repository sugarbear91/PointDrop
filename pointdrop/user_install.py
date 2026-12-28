"""Conservative removal of a per-user ZIP installation (never personal data)."""
import json
import os
import shutil
import subprocess
from pathlib import Path
from .profile import ProfileLock

MODULES=("__init__.py","app.py","appearance.py","cli.py","core.py","portable.py",
         "reactive.py","recover.py","user_install.py","viewport.py","profile.py")
ICONS=("pointdrop.png","application-x-pointdrop.png")
TYPES=("pointdrop","pointdropset","pointdropanime")

def local_file(path,base):
    """Refuse to traverse a symlinked subdirectory or delete a symlink."""
    if not path.is_relative_to(base):return False
    return not any(p.is_symlink() for p in (path,*[p for p in path.parents if p!=base and p.is_relative_to(base)]))

def remove_matching(target,reference,base):
    if local_file(target,base) and target.is_file() and reference.is_file() and target.read_bytes()==reference.read_bytes():
        target.unlink()

def uninstall(data=None,source=None):
    if os.getuid()==0:raise ValueError("Uninstall the ZIP version as your normal user.")
    data=Path(data or os.environ.get("XDG_DATA_HOME",Path.home()/".local/share")).resolve()
    root=data/"pointdrop-app"
    source=Path(source or Path(__file__).parent.parent).resolve()
    if root.is_symlink() or source!=root or not (root/"pointdrop"/"__init__.py").is_file() or (root/"pointdrop").is_symlink():
        raise ValueError("This is not the installed ZIP version. For the Debian package, restore original cursors then use sudo apt remove pointdrop.")
    with ProfileLock(data/"pointdrop"):
        _uninstall_locked(data,root)

def _uninstall_locked(data,root):
    library=data/"pointdrop"
    db=library/"library.json"
    if db.exists():
        state=json.loads(db.read_text())
        if not isinstance(state,dict) or state.get("active"):
            raise ValueError("Restore your original cursor in Point Drop before uninstalling.")
    if (library/"reactive"/"process.json").exists():
        raise ValueError("Stop reactive and restore original cursors before uninstalling.")
    # If an XFCE session is available, also check the actual current theme.
    if shutil.which("xfconf-query") and os.environ.get("DISPLAY"):
        try:
            result=subprocess.run(["xfconf-query","-c","xsettings","-p","/Gtk/CursorThemeName"],capture_output=True,text=True,timeout=3)
            if result.returncode==0 and result.stdout.strip().startswith("PointDrop-"):
                raise ValueError("Restore your original cursor theme before uninstalling.")
        except (OSError,subprocess.TimeoutExpired):pass
    # Match the generated desktop file precisely; preserve any customized one.
    desktop=data/"applications"/"pointdrop.desktop"
    expected=f"""[Desktop Entry]
Name=Point Drop
Comment=Create and manage custom mouse cursors
Exec="{root}/launch.sh" %f
Icon=pointdrop
MimeType=application/x-pointdrop;application/x-pointdropset;application/x-pointdropanime;
Type=Application
Terminal=false
Categories=Graphics;Utility;
"""
    if local_file(desktop,data) and desktop.is_file() and desktop.read_text()==expected:desktop.unlink()
    elif desktop.exists():print("Custom launcher retained; remove it from your menu manually if desired.")
    theme=data/"icons"/"hicolor"/"256x256"
    remove_matching(theme/"apps"/"pointdrop.png",root/"pointdrop"/"icons"/"pointdrop.png",data)
    for kind in TYPES:
        remove_matching(theme/"mimetypes"/f"application-x-{kind}.png",root/"pointdrop"/"icons"/"application-x-pointdrop.png",data)
    remove_matching(data/"mime"/"packages"/"pointdrop.xml",root/"pointdrop-mime.xml",data)

    # Delete only known application filenames, not arbitrary files placed here.
    package=root/"pointdrop"
    paths=[package/name for name in MODULES]+[package/"icons"/name for name in ICONS]+[
        package/"pointdrop-reactive",root/"launch.sh",root/"restore.sh",root/"pointdrop-mime.xml"]
    cache=package/"__pycache__"
    if local_file(cache,data) and cache.is_dir():
        stems={Path(name).stem for name in MODULES}
        paths.extend(p for p in cache.glob("*.pyc") if p.name.split(".",1)[0] in stems)
    for path in paths:
        if local_file(path,data) and path.is_file():path.unlink()
    for folder in (cache,package/"icons",package,root):
        if local_file(folder,data):
            try:folder.rmdir()
            except OSError:pass # unknown files and old launcher backups remain
    for cmd,folder,extra in (("update-desktop-database",data/"applications",[]),
                            ("update-mime-database",data/"mime",[]),
                            ("gtk-update-icon-cache",data/"icons"/"hicolor",["-f","-t"])):
        if shutil.which(cmd) and local_file(folder,data) and folder.is_dir():
            try:subprocess.run([cmd,*extra,str(folder)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
            except (OSError,subprocess.TimeoutExpired):pass
    print("ZIP-installed Point Drop removed. Your personal cursor collection was retained.")
