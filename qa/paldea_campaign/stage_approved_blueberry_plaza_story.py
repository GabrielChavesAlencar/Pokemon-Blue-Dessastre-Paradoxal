"""Mount Carmine and Drayton on the signed 8086 court, without opening the cafeteria."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT, RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_blueberry_opening import draw
from stage_approved_cove_descent import actor, samples
from stage_approved_opening_art import child, require

MAPID=8086
START=(30,19)
COLORS={(162,209,209),(114,188,199)}
ACTORS={
    "carmine":((23,23),(24,23),"Carmine at the Central Plaza court","trainer_PALDEA_QA_BB_CARMINE"),
    "drayton":((23,24),(24,24),"Drayton at the Central Plaza court","PaldeaQADrayton"),
}

def stage(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA destination required")
    receipt=json.loads(child(base,"blueberry-coastal-class-source.json").read_bytes())
    require(receipt["actors"]["teacher"]["mapid"]==8083 and receipt["requires_new_local_alolan_capture"] and not receipt["campaign_installed"],"Coastal data required")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==MAPID]==["paldea:sv:central_plaza"],"Wrong owner")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    art,meta=crop(archive,index,"exteriores/58-praca-central-terario/mapa.png")
    art=art.convert("RGB")
    require(meta["sha256"]=="6fe3bf74e5f8c7cfe324e74d9b1e776023506694ffc1c4a9dc6ec95b95423b54",
            "Central Plaza is not the approved crop")
    rel=f"Data/Map{MAPID}.rxdata"
    m,(w,h),cells=read_cells(child(base,rel).read_bytes())
    require((w,h)==tuple(meta["tiles"]),"Map shape changed")
    old=deepcopy(m.attrs["@events"])
    occupied={(event.attrs["@x"],event.attrs["@y"]) for event in old.values()}
    points={row[0] for row in ACTORS.values()}
    prior={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
    signed={(x,y) for x in range(19,35) for y in range(19,26)
            if sum(color in COLORS for color in samples(art,(x,y)))>=28}
    require(not occupied&points and points<=signed,"Court does not safely fit both characters")
    free=connected((prior|signed)-occupied-points,START)
    require({(29,19),(24,23),(24,24)}<=free and prior-occupied<=free and 20<=len(free-prior)<=80,
            "Court does not connect to the existing entrance and exits")
    for x,y in (free|points)-prior:
        i=y*w+x
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"A court tile already belongs to another layer")
        cells[i]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    rows={}
    for kind,(xy,stand,label,sprite) in ACTORS.items():
        name="Paldea: "+label+" [QA]"
        page=event_page(sprite=sprite,script=f"PaldeaBlueberryPlazaStory.{kind}(@event_id,get_character(0))")
        require(page.attrs["@trigger"]==0 and not page.attrs["@through"],"Wrong event trigger")
        eid=actor(m.attrs["@events"],xy,name.encode("ascii"),[page])
        rows[kind]={"mapid":MAPID,"id":eid,"xy":xy,"stance":stand,"name":name}
    raw=serialize(m,EVENT_CLASSES)
    actual,shape,checked=read_cells(raw)
    require(actual==m and shape==(w,h) and cells==checked and all(actual.attrs["@events"][k]==v
            for k,v in old.items()),"Existing public plaza events changed")

    runtime=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaBlueberryCoastalClass\n" in runtime and "module PaldeaBlueberryPlazaStory\n" not in runtime,
            "Wrong plaza input")
    shutil.copytree(base,out)
    (out/rel).write_bytes(raw)
    for path in ("Graphics/Trainers/PALDEA_QA_CARMINE.png","Graphics/Characters/trainer_PALDEA_QA_CARMINE.png"):
        dst=out/path.replace("PALDEA_QA_CARMINE","PALDEA_QA_BB_CARMINE")
        require(not dst.exists(),"Existing original character would be replaced")
        shutil.copyfile(child(base,path),dst)
    draw(out,{"PaldeaQADrayton":("#565193","#d7d3cf","#ddb18e")})
    table="BLUE_PALDEA_BB_PLAZA_STORY={\n"+",\n".join(f'  {k}:[{MAPID},{json.dumps(r["stance"])}.freeze,'
            f'{json.dumps(r["name"])}.freeze].freeze' for k,r in rows.items())+"\n}.freeze\n"
    story=(ROOT/"qa/paldea_campaign/paldea_blueberry_plaza_story.rb").read_text(encoding="utf-8")
    (out/"paldea-opening-starter.rb").write_text(runtime+"\n"+table+story,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"paldea-opening-starter.rb")],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes()
                for p in (base/"Data").iterdir() if "Data/"+p.name!=rel),"Unrelated game data changed")
    (out/"blueberry-plaza-story-source.json").write_text(json.dumps({
        "events":rows,"added_floor":len(free-prior),"map_sha256":sha256(raw).hexdigest(),
        "carmine_double_battle":True,"drayton_intro":True,"cafeteria":False,
        "campaign_installed":False,"engine_tested":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_BB_CARMINE_DRAYTON_STATIC_OK",len(rows),len(free-prior))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
