"""Mount the player's front door both ways in an isolated Paldea QA copy."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, loads, serialize, table
from paldea_poco_seam import can_step
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import child, require

# Reviewed on the full-resolution approved PNGs. Interior points include
# (+28,+2), the lower sector's origin on the only reserved house MapID.
EDGES={
    8027: ((51,16),(51,17),8000,(14,16),2,((51,16),(51,17))),
    8000: ((14,16),(14,15),8027,(51,16),8,((14,15),(14,16),(14,17))),
}
ART={
    8000: ("exteriores/01-cabo-poco/mapa.png",(72,36),((14,15),(14,16),(14,17))),
    8027: ("interiores/02-cabo-poco-terreo/mapa.png",(38,17),((23,14),(23,15))),
}

def check_drawings(archive):
    index=json.loads(child(archive,"index.json").read_bytes())
    for mid,(rel,(w,h),points) in ART.items():
        owner,=[r for r in index["maps"] if any(x["file"]==rel for x in r["files"])]
        art,=[f for f in owner["files"] if f["file"]==rel]
        f=child(archive,rel)
        require(owner["status"]=="aprovado-visual" and not owner["integrated"]
                and sha256(f.read_bytes()).hexdigest()==art["sha256"],"Door art is no longer the approved source")
        with Image.open(f) as png:
            im=png.convert("RGBA")
        require(im.size==(32*w,32*h) and tuple(art["tiles"])==(w,h),"Door art grid changed")
        for x,y in points:
            require(all(im.getpixel((x*32+i,y*32+j))[3]==255 for i in (8,16,24) for j in (8,16,24)),
                    f"Transparent or missing anchor at {mid}/{x},{y}")

def patch(raw,passage,mid):
    approach,step,target,arrival,facing,added=EDGES[mid]
    m,(w,h),cells=read_cells(raw)
    expected=(72,36) if mid==8000 else (68,21)
    require((w,h)==expected and not m.attrs["@events"] and not m.attrs["@encounter_list"],
            "Expected sealed door, not a gameplay or live build")
    require((target,arrival)==(next(i for i in EDGES if i!=mid), EDGES[target][0])
            and arrival!=EDGES[target][1],"Return is missing or retriggers")
    require(not can_step(cells,(w,h),passage,approach,facing),"Old entrance became walkable unexpectedly")
    for x,y in added:
        i=x+y*w
        require(0<x<w-1 and 0<y<h-1 and cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,
                "Refusing to clear an occupied or unreviewed tile")
        cells[i]=385
    require(can_step(cells,(w,h),passage,approach,facing),"New threshold is not reachable on foot")
    walk={(i%w,i//w) for i,val in enumerate(cells[:w*h]) if val==385}
    here=connected(walk,approach)
    require(step in here,"Entrance is outside its dry component")
    if mid==8000:
        require(here==set(added) and (32,1) not in here,"Unproven Cabo Poco through-route")
    else:
        require((50,15) in here and (13,13) not in here,"Downstairs path broken or shortcut to upper floor")
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
         struct.pack(f"<{len(cells)}H",*cells))
    event=event_page(warp=(target,*arrival),touch=True)
    event.attrs["@list"][0].attrs["@parameters"]=[0,target,*arrival,facing,0]
    x,y=step
    m.attrs["@events"]={1:ruby("RPG::Event",id=1,name=b"Cabo Poco home door [QA]",x=x,y=y,pages=[event])}
    blob=serialize(m,EVENT_CLASSES)
    checked,_,after=read_cells(blob)
    prior,_,before=read_cells(raw)
    require(checked==m and {i for i,(l,r) in enumerate(zip(before,after)) if l!=r}==
            {x+y*w for x,y in added},"Door changed unapproved terrain")
    require({k:v for k,v in checked.attrs.items() if k not in ("@data","@events")}==
            {k:v for k,v in prior.attrs.items() if k not in ("@data","@events")},
            "Map metadata changed")
    page=checked.attrs["@events"][1].attrs["@pages"][0].attrs
    require(page["@trigger"]==1 and page["@through"] and
            [(c.attrs["@code"],c.attrs["@parameters"]) for c in page["@list"]]==
            [(201,[0,target,*arrival,facing,0]),(0,[])],"Not a single physical transfer")
    return blob,{"mapid":mid,"local_approach":approach,"threshold":step,"to":target,
                 "arrival":arrival,"added_cells":added,"sha256":sha256(blob).hexdigest()}

def prepare(base,archive,out):
    base,archive=base.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected fresh QA output")
    check_drawings(archive)
    cave=json.loads(child(base,"inlet-grotto-receipt.json").read_bytes())
    require(cave["mapid"]==8029 and not cave["campaign_activated"] and not cave["events"],
            "Expected the sealed opening overlay")
    nt=loads(child(base,"Data/Tilesets.rxdata").read_bytes())
    files={}
    records=[]
    for mid in EDGES:
        name=f"Map{mid}.rxdata"
        raw=child(base,"Data/"+name).read_bytes()
        slot=loads(raw).attrs["@tileset_id"]
        passages=table(nt[slot].attrs["@passages"],1,386,1,1)
        files[name],r=patch(raw,passages,mid)
        records.append(r)
    shutil.copytree(base,out)
    for name,raw in files.items():
        (out/"Data"/name).write_bytes(raw)
    for f in (base/"Data").iterdir():
        if f.name not in files:
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Other map or shared data changed")
    (out/"home-door-receipt.json").write_text(json.dumps({
        "edges":records,"stairs_linked":False,"north_cabo_connected":False,
        "engine_tested":False,"campaign_activated":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_HOME_DOOR_STATIC_OK", "8027->8000", "8000->8027")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        a.add_argument("--"+key,type=Path,required=True)
    v=a.parse_args()
    prepare(v.base,v.archive,v.out)
