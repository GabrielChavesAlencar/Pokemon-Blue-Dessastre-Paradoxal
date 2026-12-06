"""Technical pixel audit in RAM; never write a screenshot or donor PNG."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys

from PIL import Image
from source_inventory import loads, require
from un03_kanto_palette_inventory import PREFIX
from un03_kanto_corridor_draft import OUTSIDE_SHA, source_cases as outdoors
from un03_kanto_gym_source import GYM_SHA, source_cases as indoors
from un04_route3_kanto_source import proof as route3


def bitmap(archive,name,digest,expected):
    png=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+"Graphics/Tilesets/"+name],
                                 stderr=subprocess.PIPE,timeout=32)
    require(0<len(png)<4_000_000 and sha256(png).hexdigest()==digest,"unverified visual source")
    with Image.open(BytesIO(png)) as im:
        require(im.size==expected,"unexpected sheet dimensions")
        return im.convert("RGBA")


def render(world, sheet):
    attrs=world.attrs
    w,h=attrs["@width"],attrs["@height"]
    raw=attrs["@data"].data
    require(struct.unpack_from("<5I",raw)==(3,w,h,3,w*h*3),"wrong in-memory tile frame")
    canvas=Image.new("RGBA",(w*32,h*32))
    colors={}
    cells=struct.unpack_from(f"<{3*w*h}H",raw,20)
    for i,id in enumerate(cells):
        if id==0:
            continue
        # All current drawings intentionally use only static Kanto pieces.
        require(id>=384,"unreviewed autotile found")
        n=id-384
        px,py=(n%8)*32,(n//8)*32
        require(py+32<=sheet.height,"tile rendered outside the approved sheet")
        if id not in colors:
            tile=sheet.crop((px,py,px+32,py+32))
            require(tile.getchannel("A").getbbox() is not None,"blank indexed tile")
            colors[id]=tile
        g=i%(w*h)
        canvas.alpha_composite(colors[id],((g%w)*32,(g//w)*32))
    a=canvas.getchannel("A").histogram()
    total=canvas.width*canvas.height
    return {"size_px":list(canvas.size),"painted_tiles":len(colors),
            "transparent_pct":round(100*a[0]/total,3),"solid_pct":round(100*a[255]/total,3)}


def inspect(archive):
    exterior, gym, new_route={}, {}, {}
    outdoors(archive,detached_output=exterior)
    indoors(archive,detached_output=gym)
    route3(archive,detached_output=new_route)
    outside=bitmap(archive,"Outside.png",OUTSIDE_SHA,(256,16064))
    inside=bitmap(archive,"Gyms interior.png",GYM_SHA,(256,4608))
    scenes={key:(row[0],outside) for key,row in exterior.items()}
    scenes.update({"gym_"+key:(row[0],inside) for key,row in gym.items()})
    scenes["route3"]=(new_route["route3"],outside)
    results={key:render(loads(raw),sheet) for key,(raw,sheet) in scenes.items()}
    require(all(x["painted_tiles"]>=4 for x in results.values()),"layout lost its approved pixel set")
    # A transparent pixel can be a legitimate edge of a chosen tile.
    # Flag coverage for later compositional review; do not call it aesthetic acceptance.
    return {"rendered_in_memory":results,"source_palette_only":"KANTO_FRLG",
            "frames_written":0,"third_party_graphics_uploaded":0,"map_mounts":0,
            "native_screen_captured":False,"aesthetic_approval":False,"published":False}


if __name__=="__main__":
    print("UNOVA_UN03_KANTO_RGBA_VISUAL_INTEGRITY_SOURCE_ONLY",
          json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
