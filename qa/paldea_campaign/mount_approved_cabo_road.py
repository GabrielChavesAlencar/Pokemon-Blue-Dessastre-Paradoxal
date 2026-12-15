"""Build Cabo Poco's driveway/bridge without opening the prologue bypass."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from PIL import Image
from compose_approved_opening_transfers import unpack_event
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import CABO
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from build_johto_events import EVENT_CLASSES
from stage_approved_opening_art import child, require

DIGEST="e314c638775832f44421e4671fda02514e93f104a1484cb17692c88deb8bd0f7"
POINTS=(
    (14,17),(15,17),(16,17),(17,17),(18,17),(18,16),(18,15),(18,14),
    *((x,14) for x in range(19,25)),(24,13),(24,12),
    *((x,12) for x in range(25,31)),(30,11),(31,11),(32,11),(32,12),(32,13),(32,14),
    *((x,14) for x in range(33,46)),
)
BRIDGE={(41,14),(42,14),(43,14)}
GRASS={(30,11),(31,11)}
MINOR={
    (24,12):12,(30,12):18,(32,11):12,(40,14):18,(44,14):18,(45,14):16,
}
REVERSE={
    8000:((32,0),(8028,23,65,8)),
    8028:((23,66),(8000,32,1,2)),
}

def inspect(archive):
    f=child(archive,"exteriores/01-cabo-poco/mapa.png")
    require(sha256(f.read_bytes()).hexdigest()==DIGEST,"Expected the exact approved Cabo art")
    with Image.open(f) as src:
        im=src.convert("RGB")
    require(im.size==(72*32,36*32),"Cabo pixel grid changed")
    require(len(POINTS)==len(set(POINTS)) and all(abs(a-c)+abs(b-d)==1
        for (a,b),(c,d) in zip(POINTS,POINTS[1:])),"Not a contiguous route")
    for x,y in POINTS:
        colors=[im.getpixel((x*32+a,y*32+b)) for a in range(6,27,4) for b in range(6,27,4)]
        if (x,y) in BRIDGE:
            palette={(244,245,233),(145,168,177),(201,218,223)}
            ok=sum(c in palette for c in colors)>=30
        elif (x,y) in GRASS:
            ok=sum(80<r<175 and 140<g<212 and 65<b<145 and g-r>=20 for r,g,b in colors)>=30
        else:
            ok=sum(c in CABO for c in colors)>=MINOR.get((x,y),19)
        require(ok,f"No unambiguous ground at {x},{y}")

def patch(base,mid):
    raw=child(base,f"Data/Map{mid}.rxdata").read_bytes()
    m,(w,h),cells=read_cells(raw)
    require((w,h)==((72,36) if mid==8000 else (52,67)),"Wrong approved geometry")
    expected=REVERSE[mid]
    x,y=expected[0]
    i=x+y*w
    require(cells[i]==385,"Expected explicit QA transfer, not a live gate")
    eid,=[k for k,v in m.attrs["@events"].items() if unpack_event(v)==expected]
    del m.attrs["@events"][eid]
    cells[i]=384
    edits={i}
    if mid==8000:
        require(len(m.attrs["@events"])==1 and unpack_event(next(iter(m.attrs["@events"].values())))[0]==(14,15),
                "Retained front door is missing")
        for x,y in POINTS:
            i=x+y*w
            require(0<x<w-1 and 0<y<h-1 and cells[i] in (384,385)
                    and cells[i+w*h]==cells[i+2*w*h]==0,"Occupied or non-dry route")
            if cells[i]==384:
                cells[i]=385
                edits.add(i)
        access=connected({(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385},(14,16))
        require(set(POINTS)<=access and all(0<a<w-1 and 0<b<h-1 for a,b in access),"Opening bypass")
    else:
        require(any(v==385 for v in cells[:w*h]) and not m.attrs["@events"],"Other Poco Path event found")
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                    struct.pack(f"<{len(cells)}H",*cells))
    blob=serialize(m,EVENT_CLASSES)
    after,_,out=read_cells(blob)
    prior,_,old=read_cells(raw)
    require(after==m and {i for i,(a,b) in enumerate(zip(old,out)) if a!=b}==edits and
            all(v==m.attrs["@events"][k] for k,v in prior.attrs["@events"].items() if k!=eid) and
            not m.attrs["@encounter_list"],"Unplanned event or geometry change")
    return blob,{"mapid":mid,"edits":len(edits),"closed_threshold":expected[0],"sha256":sha256(blob).hexdigest()}

def prepare(base,archive,out):
    base,archive=base.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected new QA output")
    old=json.loads(child(base,"home-stairs-receipt.json").read_bytes())
    require(old["front_door_preserved"] and not old["campaign_activated"] and len(old["stairs"])==2,
            "Expected isolated home/road fixture")
    inspect(archive)
    changes={mid:patch(base,mid) for mid in REVERSE}
    shutil.copytree(base,out)
    for mid,(raw,_) in changes.items():
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    for f in (base/"Data").iterdir():
        if f.name not in {f"Map{i}.rxdata" for i in changes}:
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Unrelated resource changed")
    (out/"cabo-road-receipt.json").write_text(json.dumps({
        "walk_from":POINTS[0],"walk_to":POINTS[-1],"road_waypoints":len(POINTS),
        "changes":[r for _,r in changes.values()],"poco_path_story_closed":True,
        "nemona_courtyard_connected":False,"engine_tested":False,"campaign_installed":False},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_CABO_ROAD_STATIC_OK",len(POINTS),"POCO_STORY_CLOSED")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.archive,a.out)
