"""Stage Nemona and the nurse at the outdoor Los Platos Center on approved art."""
import argparse
from hashlib import sha1,sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from build_johto_events import EVENT_CLASSES,event_page
from stage_approved_cove_descent import actor,samples
from stage_approved_opening_art import child,require

MAP=8001
ART="exteriores/02-losplatos/mapa.png"
NURSE_GIT="48738162e9611f377cae56a40ca4d8cb76862a69"
NURSE_SHA="4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6"
ACTORS=(
 ((37,24),(37,25),"Paldea: Nemona introduces the Los Platos Center [QA]","on_nemona","NPC_SV_Nemona"),
 ((39,24),(39,25),"Paldea: Los Platos nurse [QA]","on_nurse","NPC_SV_Nurse"),
)
def stage(base,archive,nurse,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected fresh QA output")
    receipt=json.loads(child(base,"lighthouse-los-platos-road-receipt.json").read_bytes())
    require(not receipt["los_platos_services"] and not receipt["mesagoza_gate_open"] and
            any(g["to"]==MAP and g["spawn"]==[40,36] for g in receipt["gates"]),
            "Expected the staged south town road")
    f=child(archive,ART)
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    town,=[v for v in idx if any(s["file"]==ART for s in v["files"])]
    spec,=[v for v in town["files"] if v["file"]==ART]
    require(town["status"]=="aprovado-visual" and sha256(f.read_bytes()).hexdigest()==spec["sha256"],
            "Los Platos art changed")
    with Image.open(f) as src:
        im=src.convert("RGB")
    path=f"Data/Map{MAP}.rxdata"
    before=child(base,path).read_bytes()
    m,(w,h),tiles=read_cells(before)
    prev,_,raw_cells=read_cells(before)
    rows=m.attrs["@events"]
    require((w,h)==(50,38) and len(rows)==1 and not m.attrs["@encounter_list"],"Wrong Los Platos fixture")
    walk={(i%w,i//w) for i,k in enumerate(tiles[:w*h]) if k==385}
    path_from_south=connected(walk,(40,36))
    ids=[]
    for spot,approach,name,handler,sprite in ACTORS:
        colors=samples(im,spot)
        require(approach in path_from_south and spot not in walk and spot[0]==approach[0]
                and spot[1]==approach[1]-1 and sum((100<=r<=170 and 112<=g<=171 and 80<=b<=141) or
                        (155<=r<=235 and 125<=g<=215 and 90<=b<=180) for r,g,b in colors)>=27,
                "Counter or NPC crosses roof or blocks the road: "+name)
        p=event_page(script=f"PaldeaOpeningLosPlatos.{handler}(@event_id, get_character(0))",sprite=sprite)
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Actor must be action only")
        eid=actor(rows,spot,name.encode(),[p])
        ids.append({"event":eid,"spot":spot,"approach":approach,"visual":sprite})
    raw=serialize(m,EVENT_CLASSES)
    rebuilt,_,cells=read_cells(raw)
    require(rebuilt==m and cells==raw_cells and all(rows[k]==v for k,v in prev.attrs["@events"].items()),
            "Existing transfer or terrain was rewritten")
    a=nurse.read_bytes()
    require(len(a)==7981 and sha1(f"blob {len(a)}\0".encode()+a).hexdigest()==NURSE_GIT
       and sha256(a).hexdigest()==NURSE_SHA,"Wrong nurse sprite")
    with Image.open(BytesIO(a)) as sheet:
        require(sheet.format=="PNG" and sheet.size==(256,256),"Wrong nurse charset")
        sheet.verify()
    shutil.copytree(base,out)
    (out/path).write_bytes(raw)
    asset=out/"Graphics/Characters/NPC_SV_Nurse.png"
    require(not asset.exists(),"Nurse sprite unexpectedly already present")
    asset.write_bytes(a)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name!=path),"Shared or unrelated map data changed")
    bundle=child(out,"paldea-opening-starter.rb")
    bundle.write_text(bundle.read_text(encoding="utf-8")+"\n" +
        (ROOT/"qa/paldea_campaign/paldea_opening_los_platos.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(bundle)],check=True)
    (out/"los-platos-center-receipt.json").write_text(json.dumps({
        "mapid":MAP,"actors":ids,"lp":5000,"materials_each":10,"healing":True,
        "shop_open":False,"tm_crafting_open":False,"checkpoint_changed":False,"engine_tested":False,
        "campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_LOS_PLATOS_CENTER_STATIC_OK",MAP,"tutorial_and_nurse_only")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","nurse","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.nurse,a.out)
