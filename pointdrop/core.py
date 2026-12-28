"""Portable image processing and Xcursor encoding; no GUI imports."""
import io, json, os, struct, subprocess, uuid, zipfile, shutil
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance
from collections import deque

ROLES = {
 "Normal": ("left_ptr","default","arrow","top_left_arrow"),
 "Link": ("hand2","hand1","pointer","pointing_hand","e29285e634086352946a0e7090d73106","9d800788f1b08800ae810202380a0822"),
 "Text": ("xterm","text","ibeam"),
 "Busy": ("watch","wait","0426c94ea35c87780ff01dc239897213"),
 "Working": ("left_ptr_watch","progress","3ecb610c1bf2410f44200f48c40d3599","08e8e1c95fe2fc01f976f1e063a24ccd"),
 "Move": ("fleur","move","all-scroll","all-resize","size_all","4498f0e0c1937ffe01fd06f973665830"),
 "Precision": ("crosshair","cross"),
 "Unavailable": ("not-allowed","forbidden","crossed_circle","no-drop","03b6e0fcb3499374a867c041f52298f0"),
 "Horizontal resize": ("sb_h_double_arrow","ew-resize","size_hor","col-resize","028006030e0e7ebffc7f7070c0600140","14fef782d02440884392942c11205230"),
 "Vertical resize": ("sb_v_double_arrow","ns-resize","size_ver","row-resize","00008160000006810000408080010102","2870a09082c103050810ffdffffe0204"),
 "Diagonal NE/SW": ("nesw-resize","fd_double_arrow","size_bdiag","fcf1c3c7cd4491d801f1e1c78f100000"),
 "Diagonal NW/SE": ("nwse-resize","bd_double_arrow","size_fdiag","c7088f0f3e6c8088236ef8e1e3e70000"),
 "Help": ("question_arrow","help","d9ce0ab605698f320427677b458ad60b"),
 "Grab": ("grab","openhand"),
 "Grabbing": ("grabbing","closedhand"),
 "Copy": ("copy","dnd-copy","1081e37283d90000800003c07f3ef6bf"),
}
MAX_IMAGE_PIXELS = 20_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
DATA = Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"pointdrop"

def load_image(source):
    with Image.open(source) as im:
        if im.width*im.height > MAX_IMAGE_PIXELS: raise ValueError("Image too large (20 megapixel limit).")
        return ImageOps.exif_transpose(im).convert("RGBA")

def canvas_image(im, size):
    im=im.copy()
    im.thumbnail((size,size),Image.Resampling.LANCZOS)
    # Upscale too, for explicitly chosen oversized cursors.
    if max(im.size)<size:
        scale=size/max(im.size)
        im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
    out=Image.new("RGBA",(size,size))
    out.alpha_composite(im,((size-im.width)//2,(size-im.height)//2))
    return out

def suggest_hotspot(im):
    alpha=im.getchannel("A")
    bounds=alpha.getbbox()
    if not bounds: return (0,0)
    x0,y0,x1,y1=bounds
    for s in range((x1-x0)+(y1-y0)):
        for y in range(y0,min(y1,y0+s+1)):
            x=x0+s-(y-y0)
            if x<x1 and alpha.getpixel((x,y))>48: return x,y
    return x0,y0

def remove_background(im,tolerance=38):
    """Flood-fill edge-connected pixels similar to the four corner colors."""
    im=im.convert("RGBA")
    if max(im.size)>1600: im.thumbnail((1600,1600),Image.Resampling.LANCZOS)
    w,h=im.size
    px=im.load()
    colors=[px[x,y] for x,y in [(0,0),(w-1,0),(0,h-1),(w-1,h-1)]]
    q=deque([(x,0) for x in range(w)]+[(x,h-1) for x in range(w)]+[(0,y) for y in range(h)]+[(w-1,y) for y in range(h)])
    seen=bytearray(w*h)
    while q:
        x,y=q.popleft()
        if not (0<=x<w and 0<=y<h): continue
        i=y*w+x
        if seen[i]: continue
        seen[i]=1
        p=px[x,y]
        if p[3]==0 or any(max(abs(p[j]-c[j]) for j in range(3))<=tolerance for c in colors):
            px[x,y]=(p[0],p[1],p[2],0)
            q.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
    return im

def encode_xcursor(frames):
    """Create native little-endian Xcursor bytes from (RGBA, hotspot, delay) frames."""
    if not frames: raise ValueError("At least one frame required.")
    chunks=[]; toc=[]; pos=16+12*len(frames)
    for im,(x,y),delay in frames:
        im=im.convert("RGBA"); w,h=im.size
        if not (1<=w<=256 and 1<=h<=256 and 0<=x<w and 0<=y<h): raise ValueError("Invalid cursor dimensions or hotspot.")
        typ=0xfffd0002; nominal=max(w,h)
        header=struct.pack("<9I",36,typ,nominal,1,w,h,x,y,int(delay))
        pixels=bytearray()
        for r,g,b,a in im.getdata():
            pixels.extend(((b*a+127)//255,(g*a+127)//255,(r*a+127)//255,a))
        chunk=header+pixels
        toc.append(struct.pack("<3I",typ,nominal,pos)); chunks.append(chunk); pos+=len(chunk)
    return struct.pack("<4I",0x72756358,16,0x10000,len(frames))+b"".join(toc)+b"".join(chunks)

def atomic_json(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,indent=2),encoding="utf-8")
    tmp.replace(path)

class Library:
    def __init__(self, path=DATA):
        self.path=Path(path); self.path.mkdir(parents=True,exist_ok=True)
        self.images=self.path/"images"; self.images.mkdir(exist_ok=True)
        self.db=self.path/"library.json"
        self.data=json.loads(self.db.read_text()) if self.db.exists() else {"items":{},"roles":{},"original":None,"active":None,"enabled":[]}
    def save(self): atomic_json(self.db,self.data)
    def add(self,name,im,hotspot):
        key=uuid.uuid4().hex; im.save(self.images/(key+".png"))
        self.data["items"][key]={"name":name.strip()[:100] or "Untitled","size":im.width,"hotspot":list(hotspot),"favorite":False}
        self.save(); return key
    def image(self,key): return load_image(self.images/(key+".png"))
    def delete(self,key):
        self.data["roles"]={r:k for r,k in self.data["roles"].items() if k!=key}
        self.data["items"].pop(key); (self.images/(key+".png")).unlink(missing_ok=True); self.save()
    def assign(self,role,key):
        if role not in ROLES: raise ValueError("Unknown cursor role")
        if key is None: self.data["roles"].pop(role,None)
        elif key in self.data["items"]: self.data["roles"][role]=key
        else: raise ValueError("Unknown cursor")
        self.save()
    def export(self,path,keys=None):
        keys=list(self.data["items"]) if keys is None else list(keys)
        manifest={"format":"pointdrop-1","items":{k:self.data["items"][k] for k in keys},"roles":{r:k for r,k in self.data["roles"].items() if k in keys}}
        with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.json",json.dumps(manifest))
            for k in keys: z.write(self.images/(k+".png"),"images/"+k+".png")
    def import_pack(self,path):
        with zipfile.ZipFile(path) as z:
            if len(z.infolist())>1001 or sum(i.file_size for i in z.infolist())>100_000_000: raise ValueError("Package exceeds size limit.")
            manifest=json.loads(z.read("manifest.json"))
            if manifest.get("format")!="pointdrop-1": raise ValueError("Not a Point Drop package.")
            # Validate entire archive before changing the local collection.
            staged=[]
            for key,meta in manifest["items"].items():
                if len(key)!=32 or any(c not in "0123456789abcdef" for c in key): raise ValueError("Invalid image ID.")
                im=load_image(io.BytesIO(z.read("images/"+key+".png")))
                h=meta["hotspot"]
                if im.width!=im.height or im.width>256 or len(h)!=2 or not all(type(v)==int for v in h) or not(0<=h[0]<im.width and 0<=h[1]<im.height): raise ValueError("Invalid cursor data.")
                if not isinstance(meta.get("name"),str): raise ValueError("Invalid name.")
                staged.append((key,meta,im,h))
            mapping={}
            for key,meta,im,h in staged:
                new=self.add(meta["name"],im,h); mapping[key]=new
                self.data["items"][new]["favorite"]=bool(meta.get("favorite"))
            # Imported role assignments fill empty slots only.
            for role,key in manifest.get("roles",{}).items():
                if role in ROLES and key in mapping: self.data["roles"].setdefault(role,mapping[key])
            self.save(); return len(mapping)

def xfce_get():
    return subprocess.check_output(["xfconf-query","-c","xsettings","-p","/Gtk/CursorThemeName"],text=True,stderr=subprocess.STDOUT).strip()

def xfce_set(name):
    subprocess.run(["xfconf-query","-c","xsettings","-p","/Gtk/CursorThemeName","-s",name],check=True,capture_output=True,text=True)

def build_theme(lib,base,root=None,role_map=None):
    root=Path(root or Path.home()/".icons")
    name="PointDrop-"+uuid.uuid4().hex[:12]
    folder=root/name; cur=folder/"cursors"; cur.mkdir(parents=True)
    base=base if base and "\n" not in base and "\r" not in base and not base.startswith("PointDrop-") else "Adwaita"
    (folder/"index.theme").write_text("[Icon Theme]\nName=Point Drop\nInherits="+base+"\n",encoding="utf-8")
    for role,key in (lib.data["roles"] if role_map is None else role_map).items():
        if role not in ROLES or key not in lib.data["items"]: continue
        im=lib.image(key); meta=lib.data["items"][key]; aliases=ROLES[role]
        (cur/aliases[0]).write_bytes(encode_xcursor([(im,tuple(meta["hotspot"]),0)]))
        for alias in aliases[1:]:
            p=cur/alias
            if not p.exists(): p.symlink_to(aliases[0])
    return name

def apply(lib,enabled):
    current=xfce_get()
    original=lib.data["original"] if current==lib.data["active"] and lib.data["original"] else current
    if not enabled:
        if current==lib.data["active"] and lib.data["original"]: xfce_set(lib.data["original"])
        lib.data.update(active=None,original=None,enabled=[]); lib.save(); return
    roles={r:k for r,k in lib.data["roles"].items() if r in enabled}
    if not roles: return apply(lib,set())
    name=build_theme(lib,original,role_map=roles)
    old=lib.data["active"]
    previous_enabled=lib.data.get("enabled",[])
    # Record recovery information before changing settings.
    lib.data.update(original=original,active=name,enabled=list(roles)); lib.save()
    try: xfce_set(name)
    except Exception:
        lib.data.update(original=original if old else None,active=old,enabled=previous_enabled); lib.save(); raise

