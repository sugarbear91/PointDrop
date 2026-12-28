"""Generate Point Drop's original small desktop and package icons."""
from pathlib import Path
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parents[1]/"pointdrop"/"icons"
out.mkdir(exist_ok=True)
scale=4
def graphic(document=False):
    im=Image.new("RGBA",(256*scale,256*scale),(0,0,0,0))
    draw=ImageDraw.Draw(im)
    def poly(points,fill):
        draw.polygon([(int(x*scale),int(y*scale)) for x,y in points],fill=fill)
    def rounded(b,r,fill):
        draw.rounded_rectangle(tuple(x*scale for x in b),radius=r*scale,fill=fill)
    if document:
        poly([(48,13),(161,13),(213,65),(213,236),(48,236)],"#182b39")
        poly([(52,17),(159,17),(209,67),(209,232),(52,232)],"#e5edf1")
        poly([(159,17),(159,67),(209,67)],"#9cb8c0")
        rounded((72,87,189,207),22,"#162f3b")
        poly([(90,101),(90,177),(112,159),(130,193),(149,182),(133,151),(166,151)],"#64e4be")
        poly([(166,101),(177,115),(166,129),(155,115)],"#ffffff")
    else:
        rounded((9,9,247,247),50,"#102d38")
        rounded((15,15,241,241),46,"#193f47")
        poly([(64,48),(64,187),(104,155),(132,212),(158,197),(130,145),(185,145)],"#74e6bd")
        # A compact falling drop, a nod to the app's name.
        poly([(195,43),(218,75),(218,91),(207,103),(190,103),(179,91),(179,75)],"#a4f6df")
        rounded((177,119,216,128),4,"#5ba6ac")
    return im.resize((256,256),Image.Resampling.LANCZOS)
graphic().save(out/"pointdrop.png")
graphic(True).save(out/"application-x-pointdrop.png")
