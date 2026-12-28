"""Portable image processing and Xcursor encoding; no GUI imports."""
import io, json, os, struct, subprocess, uuid, zipfile, shutil
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance, ImageChops, ImageDraw, ImageFilter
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

def canvas_image(im, size, sharpen=False):
    """Render from the master exactly once, preserving aspect ratio and alpha."""
    im=im.convert("RGBA")
    scale=size/max(im.size)
    dims=(max(1,round(im.width*scale)),max(1,round(im.height*scale)))
    if dims!=im.size:
        im=im.resize(dims,Image.Resampling.LANCZOS)
    if sharpen and size<=64:
        # Contrast enhancement should not destroy the antialiased alpha mask.
        alpha=im.getchannel("A")
        rgb=im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.65,percent=85,threshold=3))
        im=rgb.convert("RGBA");im.putalpha(alpha)
    out=Image.new("RGBA",(size,size))
    out.alpha_composite(im,((size-im.width)//2,(size-im.height)//2))
    return out

def map_hotspot(point, from_size, to_size):
    return tuple(max(0,min(to_size-1,int((v+.5)*to_size/from_size))) for v in point)

def trim_transparency(im):
    bounds=im.getchannel("A").getbbox()
    if not bounds: raise ValueError("Nothing remains. Undo the removal.")
    return im.crop(bounds)

def color_mask(im, color, tolerance):
    """Mask of pixels close to a selected RGB color."""
    rgb=im.convert("RGB")
    delta=ImageChops.difference(rgb,Image.new("RGB",rgb.size,tuple(color[:3])))
    r,g,b=delta.split()
    distance=ImageChops.lighter(ImageChops.lighter(r,g),b)
    return distance.point(lambda x:255 if x<=tolerance else 0)

def remove_selected_color(im, point, tolerance=30, all_matches=False):
    out=im.convert("RGBA")
    if out.getpixel(point)[3]==0: raise ValueError("Choose a visible background pixel.")
    mask=color_mask(out,out.getpixel(point),tolerance)
    if not all_matches:
        # Flood fill only the connected region selected by the user.
        ImageDraw.floodfill(mask,point,128)
        mask=mask.point(lambda x:255 if x==128 else 0)
    out.putalpha(ImageChops.multiply(out.getchannel("A"),ImageOps.invert(mask)))
    if not out.getchannel("A").getbbox():raise ValueError("Selection would remove the entire image. Reduce tolerance.")
    return out

def polygon_cutout(im,points):
    """Keep the area inside a user-drawn outline; soften the edge slightly."""
    if len(points)<3: raise ValueError("Click at least three points around the subject.")
    out=im.convert("RGBA")
    mask=Image.new("L",out.size)
    ImageDraw.Draw(mask).polygon(points,fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(radius=.65))
    out.putalpha(ImageChops.multiply(out.getchannel("A"),mask))
    return trim_transparency(out)

def smart_cutout(im,box):
    """Optional offline OpenCV GrabCut; user defines the foreground area."""
    try:
        import cv2
        import numpy as np
    except ImportError as e:
        raise RuntimeError("Smart select needs python3-opencv. Use Outline subject instead, or install it once with sudo apt install python3-opencv.") from e
    out=im.convert("RGBA")
    w,h=out.size
    x0,y0,x1,y1=box
    x0=max(0,x0);y0=max(0,y0);x1=min(w,x1);y1=min(h,y1)
    if x1-x0<3 or y1-y0<3 or (x0,y0,x1,y1)==(0,0,w,h):
        raise ValueError("Draw a rectangle around the subject, leaving some background outside.")
    rgb=np.array(out.convert("RGB"))
    mask=np.zeros((h,w),np.uint8)
    bg=np.zeros((1,65),np.float64);fg=np.zeros((1,65),np.float64)
    cv2.grabCut(rgb,mask,(x0,y0,x1-x0,y1-y0),bg,fg,5,cv2.GC_INIT_WITH_RECT)
    keep=np.where((mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD),255,0).astype(np.uint8)
    alpha=Image.fromarray(keep).filter(ImageFilter.GaussianBlur(radius=.65))
    out.putalpha(ImageChops.multiply(out.getchannel("A"),alpha))
    return trim_transparency(out)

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

def remove_background(im,tolerance=25):
    """Conservative automatic removal for consistent solid backgrounds.
    Complex scenes are left unchanged rather than deleting the subject.
    """
    out=im.convert("RGBA")
    w,h=out.size
    # Sample the edge, so a dark corner is not automatically a background class.
    step=max(1,max(w,h)//180)
    coords=list(dict.fromkeys([(x,0) for x in range(0,w,step)]+[(x,h-1) for x in range(0,w,step)]+[(0,y) for y in range(0,h,step)]+[(w-1,y) for y in range(0,h,step)]))
    samples=[(p,out.getpixel(p)) for p in coords if out.getpixel(p)[3]>128]
    if not samples:raise ValueError("Image edges already have transparency. Use Pick background for remaining areas.")
    # Find the most consistent edge color, require a strong majority.
    colors=[c for _,c in samples]
    match=lambda a,b:max(abs(a[j]-b[j]) for j in range(3))<=tolerance
    candidates=colors[::max(1,len(colors)//48)]
    best=max(candidates,key=lambda c:sum(match(c,p) for p in colors))
    count=sum(match(best,c) for c in colors)
    if count/len(colors)<.72:
        raise ValueError("Mixed photo background detected. Use Outline subject or Smart select instead.")
    mask=color_mask(out,best,tolerance)
    # Flood each matching edge region only. Do not remove similar subject colors in the interior.
    for x,y in coords:
        if mask.getpixel((x,y))==255:ImageDraw.floodfill(mask,(x,y),128)
    mask=mask.point(lambda x:255 if x==128 else 0)
    out.putalpha(ImageChops.multiply(out.getchannel("A"),ImageOps.invert(mask)))
    if not out.getchannel("A").getbbox():raise ValueError("Removal would erase the whole image. Use a lower tolerance.")
    return out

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
        self.masters=self.path/"masters"; self.masters.mkdir(exist_ok=True)
        self.db=self.path/"library.json"
        self.data=json.loads(self.db.read_text()) if self.db.exists() else {"items":{},"roles":{},"original":None,"active":None,"enabled":[]}
    def save(self): atomic_json(self.db,self.data)
    def add(self,name,im,hotspot,master=None):
        key=uuid.uuid4().hex; im.save(self.images/(key+".png"))
        if master is not None:master.save(self.masters/(key+".png"))
        self.data["items"][key]={"name":name.strip()[:100] or "Untitled","size":im.width,"hotspot":list(hotspot),"favorite":False}
        self.save(); return key
    def image(self,key): return load_image(self.images/(key+".png"))
    def master(self,key):
        path=self.masters/(key+".png")
        return load_image(path) if path.exists() else self.image(key)
    def delete(self,key):
        self.data["roles"]={r:k for r,k in self.data["roles"].items() if k!=key}
        self.data["items"].pop(key); (self.images/(key+".png")).unlink(missing_ok=True); (self.masters/(key+".png")).unlink(missing_ok=True); self.save()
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
            for k in keys:
                z.write(self.images/(k+".png"),"images/"+k+".png")
                master=self.masters/(k+".png")
                if master.exists():z.write(master,"masters/"+k+".png")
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
                master_name="masters/"+key+".png"
                master=load_image(io.BytesIO(z.read(master_name))) if master_name in z.namelist() else None
                if master is not None and max(master.size)>1600:raise ValueError("Invalid master image dimensions.")
                staged.append((key,meta,im,h,master))
            mapping={}
            for key,meta,im,h,master in staged:
                new=self.add(meta["name"],im,h,master); mapping[key]=new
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

