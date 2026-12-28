"""Offline reactive cursor sequences and lifecycle of the small native helper."""
import json, os, signal, subprocess, time, uuid
from pathlib import Path
from PIL import Image
from .core import Library, ROLES, atomic_json, canvas_image, load_image, encode_xcursor, MAX_IMAGE_PIXELS

MAX_FRAMES=32
MAX_ROLES=4
MAX_SIZE=96
DEFAULT_DELAY=100

class ReactiveProject:
    def __init__(self, path):
        self.path=Path(path)/"reactive"
        self.path.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.assets=self.path/"frames";self.assets.mkdir(exist_ok=True)
        self.manifest=self.path/"project.json"
        self.data=json.loads(self.manifest.read_text()) if self.manifest.exists() else {"idle":None,"frames":[],"speed":100}
        self.data.setdefault("roles",["Normal"])
    def save(self):atomic_json(self.manifest,self.data)
    def selected_roles(self):
        return tuple(self.data.get("roles",["Normal"]))
    def set_roles(self,roles):
        roles=list(dict.fromkeys(roles))
        if any(r not in ROLES for r in roles):raise ValueError("Unknown cursor role.")
        if len(roles)>MAX_ROLES:raise ValueError(f"Select up to {MAX_ROLES} reactive roles.")
        old=self.data["roles"];self.data["roles"]=roles
        try:self.save()
        except Exception:self.data["roles"]=old;raise
    def aliases(self):
        roles=self.selected_roles()
        if not roles:raise ValueError("Select at least one reactive role.")
        if len(roles)>MAX_ROLES or any(r not in ROLES for r in roles):raise ValueError("Invalid reactive role selection.")
        return tuple(dict.fromkeys(a for r in roles for a in ROLES[r]))
    def assign_idle(self,lib):
        self.aliases()
        key=self.data.get("idle")
        if key not in lib.data["items"]:raise ValueError("Choose a saved released cursor.")
        old=lib.data["roles"].copy()
        try:
            for role in self.selected_roles():lib.data["roles"][role]=key
            lib.save()
        except Exception:lib.data["roles"]=old;raise
        return set(self.selected_roles())
    def set_idle(self,key):
        self.data["idle"]=key;self.save()
    def set_speed(self,speed):
        self.data["speed"]=max(25,min(200,int(speed)));self.save()
    def add_image(self,image,name,delay=DEFAULT_DELAY):
        if len(self.data["frames"])>=MAX_FRAMES:raise ValueError(f"Up to {MAX_FRAMES} reactive frames are supported.")
        ident=uuid.uuid4().hex;canvas_image(image,MAX_SIZE).save(self.assets/(ident+".png"))
        frame={"id":ident,"name":str(name)[:100],"delay":max(25,min(2000,int(delay or DEFAULT_DELAY)))}
        self.data["frames"].append(frame)
        self.save();return frame
    def set_pressed(self,image,name):
        """Replace the held sequence with one image, preserving old data on save failure."""
        ident=uuid.uuid4().hex;path=self.assets/(ident+".png")
        canvas_image(image,MAX_SIZE).save(path)
        old=self.data["frames"]
        self.data["frames"]=[{"id":ident,"name":str(name)[:100],"delay":DEFAULT_DELAY}]
        try:self.save()
        except Exception:
            self.data["frames"]=old;path.unlink(missing_ok=True);raise
        for frame in old:
            (self.assets/(frame["id"]+".png")).unlink(missing_ok=True)
        return self.data["frames"][0]
    def add_gif(self,source):
        """Decode composed GIF frames one by one and retain a bounded 96px master."""
        with Image.open(source) as im:
            if im.width*im.height>MAX_IMAGE_PIXELS:raise ValueError("GIF exceeds image size limit.")
            count=getattr(im,"n_frames",1)
            if count+len(self.data["frames"])>MAX_FRAMES:
                raise ValueError(f"GIF would exceed the {MAX_FRAMES}-frame limit. Remove frames or use a shorter GIF.")
            frames=[]
            for i in range(count):
                im.seek(i)
                frames.append((canvas_image(im.convert("RGBA"),MAX_SIZE),f"{Path(source).stem} {i+1}",im.info.get("duration",DEFAULT_DELAY)))
        for image,name,delay in frames:self.add_image(image,name,delay)
        return count
    def remove(self,index):
        frame=self.data["frames"].pop(index)
        (self.assets/(frame["id"]+".png")).unlink(missing_ok=True);self.save()
    def move(self,index,delta):
        n=index+delta
        if not 0<=n<len(self.data["frames"]):return index
        self.data["frames"][index],self.data["frames"][n]=self.data["frames"][n],self.data["frames"][index]
        self.save();return n
    def clear(self):
        for frame in self.data["frames"]:(self.assets/(frame["id"]+".png")).unlink(missing_ok=True)
        self.data["frames"]=[];self.save()
    def frame_image(self,index):
        key=self.data["frames"][index]["id"]
        if len(key)!=32 or any(c not in "0123456789abcdef" for c in key):raise ValueError("Invalid frame identifier.")
        return load_image(self.assets/(key+".png"))
    def render(self,lib):
        key=self.data.get("idle")
        if key not in lib.data["items"]:raise ValueError("Choose a saved idle cursor.")
        idle=lib.image(key);size=idle.width
        if size>MAX_SIZE:raise ValueError(f"Reactive cursors are limited to {MAX_SIZE} px to keep memory low. Choose a smaller idle cursor.")
        hotspot=tuple(lib.data["items"][key]["hotspot"])
        frames=[]
        for i,frame in enumerate(self.data["frames"]):
            im=canvas_image(self.frame_image(i),size)
            if not im.getchannel("A").getbbox():raise ValueError(f"Frame {i+1} is fully transparent.")
            delay=max(25,min(2000,round(frame["delay"]*100/self.data["speed"])))
            frames.append((im,hotspot,delay))
        if not frames:raise ValueError("Add at least one active frame.")
        return (idle,hotspot,0),frames
    def write_native(self,lib):
        idle,frames=self.render(lib)
        a=self.path/"idle.xcursor";b=self.path/"active.xcursor"
        a.write_bytes(encode_xcursor([idle]));b.write_bytes(encode_xcursor(frames))
        return a,b

class ReactiveController:
    def __init__(self, project, helper=None):
        self.project=project
        self.helper=Path(helper or Path(__file__).with_name("pointdrop-reactive")).resolve()
        self.pidfile=project.path/"process.json"
        self.log=project.path/"engine.log"
        self.process=None
    @staticmethod
    def proc_info(pid):
        try:
            raw=Path(f"/proc/{pid}/stat").read_text()
            fields=raw.rsplit(")",1)[1].split()
            if fields[0]=="Z":return None
            return str(fields[19]),os.readlink(f"/proc/{pid}/exe").removesuffix(" (deleted)")
        except (OSError,IndexError,ValueError):return None
    def record(self):
        try:
            rec=json.loads(self.pidfile.read_text())
            pid=int(rec["pid"])
            if pid<=1:return None
            info=self.proc_info(pid)
            if info!=(rec["start"],rec["exe"]):return None
            args=Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            if os.fsencode(str(self.project.path/"idle.xcursor")) not in args:return None
            return rec
        except (OSError,ValueError,KeyError,TypeError):return None
    def running(self):
        if self.process is not None:self.process.poll()
        return self.record() is not None
    def probe(self):
        if os.environ.get("XDG_SESSION_TYPE","").lower()=="wayland":raise RuntimeError("Reactive cursors currently require an X11 session, not Wayland.")
        if not self.helper.is_file():raise RuntimeError("Native reactive helper is missing. Reinstall this release or build native/build.sh.")
        try:
            result=subprocess.run([str(self.helper),"--probe"],capture_output=True,text=True,timeout=3)
        except (OSError,subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"Cannot start the native reactive helper: {e}") from e
        if result.returncode:raise RuntimeError(result.stderr.strip() or "X11 reactive helper unavailable.")
    def stop(self):
        rec=self.record()
        if rec:
            try:os.kill(rec["pid"],signal.SIGTERM)
            except ProcessLookupError:pass
            limit=time.monotonic()+2
            while self.record() and time.monotonic()<limit:
                if self.process:self.process.poll()
                time.sleep(.025)
            if self.record():raise RuntimeError("Reactive helper is still stopping. Please try again.")
        if self.process:self.process.poll()
        self.pidfile.unlink(missing_ok=True)
    def start(self,lib):
        aliases=self.project.aliases()
        self.probe();self.stop()
        idle,active=self.project.write_native(lib)
        with open(self.log,"w") as log:
            proc=subprocess.Popen([str(self.helper),"--run",str(idle),str(active),*aliases],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
        self.process=proc
        try:
            deadline=time.monotonic()+2.5
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError(self.log.read_text().strip() or "Reactive helper exited.")
                if "READY" in self.log.read_text():break
                time.sleep(.025)
            else:raise RuntimeError("Reactive helper did not become ready.")
            info=self.proc_info(proc.pid)
            if info is None:raise RuntimeError("Reactive helper exited before its identity could be recorded.")
            atomic_json(self.pidfile,{"pid":proc.pid,"start":info[0],"exe":info[1]})
        except Exception:
            if proc.poll() is None:proc.terminate()
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:pass
            raise
