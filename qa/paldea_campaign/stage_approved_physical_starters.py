"""Place three source-pinned physical starter actors on the sealed QA map."""
import argparse
from hashlib import sha1,sha256
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_nemona_yard import MANSION
from paldea_cabo_poco import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import child, require

SPEC={
 "SPRIGATITO":("3aa88cf7cc99abad83437dee6ed3f0fd3f8c9fd1",(49,18)),
 "FUECOCO":("fe0b09b47de44885d5f4cc922ec27d4dcd1ab50f",(50,18)),
 "QUAXLY":("d8ed28a2d77675b661a26c86f1889339fcee4365",(51,18)),
}
MAP=8000
ROLE="Paldea: physical {} [QA]"

def validate_source(donor,species,expected):
    f=child(donor,f"{species}.png")
    raw=f.read_bytes()
    require(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==expected,"Wrong pinned follower sprite")
    with Image.open(f) as src:
        w,h=src.size
        require(src.format=="PNG" and 0<w<=512 and 0<h<=512 and w%4==h%4==0,
                "Sprite is not a supported 4x4 walking sheet")
        src.verify()
    return raw,[w,h]

def prepare(base,donor,out):
    base,donor=base.resolve(strict=True),donor.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need unrelated QA output")
    meta=json.loads(child(base,"nemona-yard-receipt.json").read_bytes())
    require(meta["mapid"]==MAP and tuple(meta["mansion_front"])==MANSION and not meta["court_open"]
            and not meta["poco_path_open"] and meta["intro_events_added"]==0,"Wrong sealed story fixture")
    n=f"Data/Map{MAP}.rxdata"
    m,(w,h),cells=read_cells(child(base,n).read_bytes())
    require((w,h)==(72,36) and set(m.attrs["@events"])=={1},"Refusing to replace existing NPCs")
    shutil.copytree(base,out)
    sprites=out/"Graphics/Characters"
    sprites.mkdir(parents=True,exist_ok=True)
    rows=[]
    for species,(pin,(x,y)) in SPEC.items():
        require(cells[x+(y-1)*w]==385 and cells[x+y*w]==384 and
                not any((x,y)==(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()),
                "Actor blocks the reviewed walk or another event")
        raw,shape=validate_source(donor,species,pin)
        sprite=f"PaldeaQAStarter_{species}"
        require(not (sprites/(sprite+".png")).exists(),"Existing sprite name collision")
        (sprites/(sprite+".png")).write_bytes(raw)
        present=event_page(script="PaldeaOpeningStarter.offer_physical(@event_id, get_character(0))",sprite=sprite)
        hidden=event_page(script="nil")
        hidden.attrs["@condition"].attrs["@self_switch_valid"]=True
        acts=hidden.attrs["@list"]
        hidden.attrs["@list"]=acts[-1:]
        hidden.attrs["@through"]=True
        eid=max(m.attrs["@events"])+1
        m.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=ROLE.format(species).encode(),x=x,y=y,pages=[present,hidden])
        rows.append({"species":species,"event":eid,"tile":[x,y],"approach":[x,y-1],
                     "source_git_blob":pin,"dimensions":shape,"sha256":sha256(raw).hexdigest()})
    b=serialize(m,EVENT_CLASSES)
    rebuilt,_,original=read_cells(b)
    require(rebuilt==m and original==cells and len(m.attrs["@events"])==4 and not m.attrs["@encounter_list"],
            "Terrain or unrelated events changed")
    (out/n).write_bytes(b)
    s=(ROOT/"qa/mapid_lab/paldea_a03_historical_first_partner.rb").read_text(encoding="utf-8")
    s+="\n"+(ROOT/"qa/paldea_campaign/paldea_opening_starter.rb").read_text(encoding="utf-8")
    (out/"paldea-opening-starter.rb").write_text(s,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"paldea-opening-starter.rb")],check=True)
    (out/"physical-starters-receipt.json").write_text(json.dumps({
        "mapid":MAP,"actors":rows,"intro_event_mounted":False,"party_award_wired":True,
        "poco_path_open":False,"engine_tested":False,"campaign_installed":False},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_PHYSICAL_STARTERS_STATIC_OK",MAP,*(row["species"] for row in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","donor","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.donor,a.out)
