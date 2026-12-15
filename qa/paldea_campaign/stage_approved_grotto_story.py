"""Add a sealed upper Grotto corridor with three story blockers and a rescue."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_inlet_grotto import ART,DIGEST,MID,MOUTH_CAP,SPAWN
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child,require
from stage_approved_physical_starters import validate_source

BANDS=[(29,31,38,39),(28,31,28,36),(27,29,23,26),(25,28,15,21)]
PHASES=[
    ((30,37),(30,38),"Paldea: guide breaks first rock [QA]","ROCK"),
    ((29,27),(29,28),"Paldea: guide disperses Houndour [QA]","HOUNDOUR"),
    ((28,22),(28,23),"Paldea: guide breaks second rock [QA]","ROCK"),
    ((26,14),(26,15),"Paldea: Houndoom rescue [QA]","HOUNDOOM"),
]
PINS={"ROCK":"e54be8fa2c06ec2dfc3bd13876a1643f5afa3ad5",
      "HOUNDOUR":"40d7a487e75936107f093cd6f6df8da165aff661",
      "HOUNDOOM":"4dfd00f64b890a1cec8d09e8a038e2f128d13024"}

def picked_cells(im):
    picks={(x,y) for l,r,t,b in BANDS for x in range(l,r+1) for y in range(t,b+1)}
    picks.update(xy for xy,_,_,_ in PHASES)
    require(all(all(68<=r<=210 and 1<=r-g<=55 and 2<=g-b<=45 for r,g,b in samples(im,xy))
                for xy in picks),"Story corridor crosses a cliff or unreviewed floor")
    return picks

def stage(base,archive,donor,out):
    base,archive,donor=(p.resolve(strict=True) for p in (base,archive,donor))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected fresh QA output")
    cove=json.loads(child(base,"cove-descent-receipt.json").read_bytes())
    require(cove["lower_return"]["mapid"]==MID and cove["cave_mouth_requires_sandwich"] and
            not cove["upper_exit_open"] and not cove["campaign_installed"],"Expected sealed Grotto entry")
    p=child(archive,ART)
    require(sha256(p.read_bytes()).hexdigest()==DIGEST,"Wrong approved map raster")
    with Image.open(p) as src:
        picks=picked_cells(src.convert("RGB"))
    relative=f"Data/Map{MID}.rxdata"
    raw=child(base,relative).read_bytes()
    cave,(w,h),tiles=read_cells(raw)
    previous,_,before=read_cells(raw)
    events=cave.attrs["@events"]
    require((w,h)==(48,54) and set(events)=={cove["lower_return"]["event"]} and
            not cave.attrs["@encounter_list"],"Unexpected cave actors")
    for x,y in picks:
        i=x+y*w
        require(tiles[i]==384 and tiles[i+w*h]==tiles[i+2*w*h]==0,"Colliding existing tile")
        tiles[i]=385
    floor={(i%w,i//w) for i,v in enumerate(tiles[:w*h]) if v==385}
    barriers={xy for xy,_,_,_ in PHASES}
    proof=[]
    for i,(loc,approach,label,sprite) in enumerate(PHASES):
        reachable=connected(floor-barriers,SPAWN)
        require(approach in reachable and loc not in reachable and
                all(a not in reachable for _,a,_,_ in PHASES[i+1:]),"Event can be bypassed or is unreachable")
        barriers.remove(loc)
        page=event_page(script=f"PaldeaOpeningGrotto.on_interact({i}, @event_id, get_character(0))",
                        sprite=f"PaldeaQACave_{sprite}")
        page.attrs["@graphic"].attrs["@direction"]=2
        clear=event_page(script="nil")
        clear.attrs["@list"]=[command(0,0,[])]
        clear.attrs["@through"]=True
        clear.attrs["@condition"].attrs["@self_switch_valid"]=True
        eid=actor(events,loc,label.encode(),[page,clear])
        require(not page.attrs["@through"] and page.attrs["@trigger"]==0,"Story event is not a real blocker")
        proof.append({"index":i,"event":eid,"coordinate":loc,"approach":approach})
    require(floor==connected(floor,SPAWN) and {(x,y) for x,y in floor
             if x in (0,w-1) or y in (0,h-1)}=={MOUTH_CAP},"Unreviewed opening or disconnected corridor")
    cave.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(tiles))+
                         struct.pack(f"<{len(tiles)}H",*tiles))
    payload=serialize(cave,EVENT_CLASSES)
    parsed,_,current=read_cells(payload)
    require(parsed==cave and all(events[i]==r for i,r in previous.attrs["@events"].items())
            and {j for j,(a,b) in enumerate(zip(before,current)) if a!=b}=={x+y*w for x,y in picks},
            "Existing return or other cave tiles changed")
    assets={s:validate_source(donor,s,sha) for s,sha in PINS.items()}
    shutil.copytree(base,out)
    (out/relative).write_bytes(payload)
    for s,(data,_) in assets.items():
        to=out/f"Graphics/Characters/PaldeaQACave_{s}.png"
        require(not to.exists(),"Sprite alias collision")
        to.write_bytes(data)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name!=relative),"Another map or shared data changed")
    script=child(out,"paldea-opening-starter.rb")
    extra=(ROOT/"qa/paldea_campaign/paldea_opening_grotto.rb").read_text(encoding="utf-8")
    script.write_text(script.read_text(encoding="utf-8")+"\n"+extra,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"grotto-story-receipt.json").write_text(json.dumps({
        "mapid":MID,"phases":proof,"dry_floor_added":len(picks),
        "lower_return_preserved":True,"upper_exit_open":False,"battle_activated":False,
        "guide_animation_mounted":False,"engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_GROTTO_STORY_STATIC_OK",MID,len(picks),"upper_exit_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","donor","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.donor,a.out)
