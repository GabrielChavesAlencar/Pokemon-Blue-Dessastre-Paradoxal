"""Mount the ten Sunflora in approved, connected Artazon town zones, not wild terrain."""
import argparse
from hashlib import sha1
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_artazon_road import ART, ARTAZON, TOWN_PATH, samples
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

SUNFLORA_BLOB = "b80e49a7ec6f294ebadfbcc68fd36964a7955cd5"
ZONES = [
  (26,30,38,41), # enrollment by the southern paved approach
  (4,8,28,30), (10,14,28,30), (16,18,27,29), (12,15,31,33), (17,19,34,37),
  (16,20,32,34), (23,27,35,37), (24,29,37,41), (28,33,40,45), (28,33,45,50),
]
PROTECT = {(1,29),(30,49)}
METHOD = "PaldeaArtazonSunflora"
MAP = f"Data/Map{ARTAZON}.rxdata"


def neighbors(p):
    x,y=p
    return [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]


def stage(base,archive,donor,out):
    base, archive = (p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base), "Use a fresh Artazon fixture")
    d=json.loads(child(base,"artazon-road-receipt.json").read_bytes())
    require(set(d["transfers"])=={"8014","8004"} and not d["campaign_installed"], "Missing both guarded road edges")
    raster,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],ART)
    image=raster.convert("RGB")
    blob=donor.read_bytes()
    require(sha1(b"blob "+str(len(blob)).encode()+b"\0"+blob).hexdigest()==SUNFLORA_BLOB,"Sprite origin changed")
    raw=child(base,MAP).read_bytes()
    m,(w,h),cells=read_cells(raw)
    old,_,rest=read_cells(raw)
    events=m.attrs["@events"]
    require(not m.attrs["@encounter_list"] and len(events)==1 and tuple(meta["tiles"])==(63,64),
            "City must still have its exact single west road and no ambient encounters")
    existing={(ev.attrs["@x"],ev.attrs["@y"]) for ev in events.values()}
    prior={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    origin=(1,29)
    original=connected(prior-existing,origin)
    zone={(x,y) for y in range(27,53) for x in range(1,36)
          if sum(value in TOWN_PATH for value in samples(image,(x,y)))>=43}
    active=connected((prior|zone)-existing,origin)
    sw,sh=meta["tiles"]
    require(PROTECT<=original and all(0<x<sw-1 and 0<y<sh-1 for x,y in active),
            "Town sidewalk would leak into sealed sectors")

    # One owner per reviewed neighborhood. Pick a solid paved cell that will
    # not block older paths, another Sunflora, or any already assigned stance.
    taken=set(existing)|PROTECT
    for item,(x0,x1,y0,y1) in enumerate(ZONES):
        possibilities=[]
        for pos in sorted(p for p in active & zone if x0<=p[0]<=x1 and y0<=p[1]<=y1 and p not in taken):
            nt=connected(active-{pos},origin)
            if nt != active-{pos}:
                continue
            for stance in neighbors(pos):
                if stance in nt and stance not in taken:
                    possibilities.append((pos in prior, pos, stance))
        require(possibilities,"No safe walk-up in Artazon neighborhood "+str(item)+
                " candidate cells="+repr(sorted(p for p in active & zone if x0<=p[0]<=x1 and y0<=p[1]<=y1)))
        _,pos,stance=min(possibilities)
        taken.update({pos,stance})
        active.remove(pos)
        step=":desk" if item==0 else str(item)
        label="Artazon Sunflora registration" if item==0 else f"Artazon Sunflora {item}"
        sprite="PaldeaQACortondoStaff" if item==0 else "PaldeaQAArtazonSunflora"
        p=event_page(script=f"{METHOD}.run(@event_id,get_character(0),{step})",sprite=sprite)
        pages=[p]
        if item:
            off=event_page(script="nil")
            off.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
            off.attrs["@list"]=[command(0,0,[])]
            off.attrs["@through"]=True
            pages.append(off)
        require(p.attrs["@trigger"]==0,"A Sunflora must be approached on purpose")
        actor(events,pos,("Paldea: "+label+" [QA]").encode(),pages)

    added=active-prior
    for x,y in added:
        k=x+y*w
        require(cells[k]==384 and cells[k+w*h]==cells[k+2*w*h]==0,"A sidewalk would overwrite authored layers")
        cells[k]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    raw=serialize(m,EVENT_CLASSES)
    new,_,seen=read_cells(raw)
    require(new==m and len(events)==12 and all(events[k]==v for k,v in old.attrs["@events"].items()) and
            {j for j,(x,y) in enumerate(zip(rest,seen)) if x!=y}=={x+y*w for x,y in added} and
            original-(taken-PROTECT)<=active,"An older Artazon event or sidewalk was lost")
    shutil.copytree(base,out)
    (out/MAP).write_bytes(raw)
    with Image.open(donor) as original_sprite:
        require(original_sprite.width%4==original_sprite.height%4==0 and original_sprite.convert("RGBA").getbbox(),
                "Invalid Sunflora sprite grid")
        original_sprite.convert("RGBA").save(out/"Graphics/Characters/PaldeaQAArtazonSunflora.png")
    script=child(out,"paldea-opening-starter.rb")
    script.write_text(script.read_text(encoding="utf-8")+"\n"+
        (ROOT/"qa/paldea_campaign/paldea_artazon_sunflora.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=MAP),"Shared data changed")
    (out/"artazon-sunflora-receipt.json").write_text(json.dumps({
        "mapid":ARTAZON,"count":10,"encounter_events":[3,7,10],"walkable_tiles_added":len(added),
        "leader_battle":False,"engine_tested":False,"campaign_installed":False,
        "reference":"https://www.youtube.com/watch?v=rkPoOZ5oYZU",
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_ARTAZON_SUNFLORA_STATIC_OK",len(events)-2,len(added))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","donor","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    stage(args.base,args.archive,args.donor,args.out)
