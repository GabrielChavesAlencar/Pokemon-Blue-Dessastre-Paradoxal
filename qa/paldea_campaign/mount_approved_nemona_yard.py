"""Connect the approved mansion yard and the approach to the beach court."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_road import DIGEST, POINTS
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from build_johto_events import EVENT_CLASSES
from stage_approved_opening_art import child, require

MANSION=(50,17)
COURT=(57,16)
WALK=((45,15),(46,15),(46,16),(47,16),(48,16),*((x,17) for x in range(48,55)),
      (54,16),(55,16),(56,16),COURT)
MIN={(48,16):17,(46,15):20,(54,17):20,(54,16):21}

def prepare(base,archive,out):
    base,archive=base.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected isolated output")
    proof=json.loads(child(base,"cabo-road-receipt.json").read_bytes())
    require(proof["poco_path_story_closed"] and not proof["campaign_installed"],"Unsealed story route")
    f=child(archive,"exteriores/01-cabo-poco/mapa.png")
    require(sha256(f.read_bytes()).hexdigest()==DIGEST,"Wrong mansion artwork")
    with Image.open(f) as src:
        im=src.convert("RGB")
    require(im.size==(72*32,36*32) and all(abs(a-c)+abs(b-d)==1
       for (a,b),(c,d) in zip((POINTS[-1],*WALK),WALK)),"Yard has a nonphysical gap")
    name="Data/Map8000.rxdata"
    raw=child(base,name).read_bytes()
    m,(w,h),cells=read_cells(raw)
    before=list(cells)
    require((w,h)==(72,36) and len(m.attrs["@events"])==1 and not m.attrs["@encounter_list"],"Unexpected story activation")
    for x,y in WALK:
        i=x+y*w
        pixels=(im.getpixel((x*32+a,y*32+b)) for a in range(6,27,4) for b in range(6,27,4))
        count=sum(r>140 and 12<=r-g<=55 and 18<=g-b<=75 for r,g,b in pixels)
        require(0<x<w-1 and 0<y<h-1 and cells[i]==384 and not cells[i+w*h] and not cells[i+w*h*2]
             and count>=MIN.get((x,y),22),f"Yard ground proof failed at {x},{y}")
        cells[i]=385
    walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    ring=connected(walk,(14,16))
    require({MANSION,COURT}<=ring and all(0<x<w-1 and 0<y<h-1 for x,y in ring)
            and (58,16) not in walk and (32,0) not in walk,"Route skips an untested story checkpoint")
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                  struct.pack(f"<{len(cells)}H",*cells))
    b=serialize(m,EVENT_CLASSES)
    parsed,_,current=read_cells(b)
    old,_,_=read_cells(raw)
    require(parsed==m and {k:v for k,v in m.attrs.items() if k!="@data"}==
         {k:v for k,v in old.attrs.items() if k!="@data"} and
         {i for i,(a,z) in enumerate(zip(before,current)) if a!=z}=={x+y*w for x,y in WALK},
         "Unexpected yard edit")
    shutil.copytree(base,out)
    (out/name).write_bytes(b)
    for f in (base/"Data").iterdir():
        if f.name!="Map8000.rxdata":
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Touched an unrelated file")
    (out/"nemona-yard-receipt.json").write_text(json.dumps({
        "mapid":8000,"dry_tiles_added":len(WALK),"mansion_front":MANSION,"court_approach":COURT,
        "court_open":False,"poco_path_open":False,"intro_events_added":0,"engine_tested":False,
        "campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_NEMONA_YARD_STATIC_OK",len(WALK),"MANSION_TO_COURT_APPROACH")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.archive,a.out)
