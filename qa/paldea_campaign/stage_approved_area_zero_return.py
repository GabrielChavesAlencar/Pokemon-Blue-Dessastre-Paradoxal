"""Mount the two-map Paldea outro without discarding earlier academy actors."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_area_zero_stations import command
from stage_approved_opening_art import child,require

LAB="Data/Map8056.rxdata"
CITY="Data/Map8002.rxdata"
CITY_ZIP="9824e1f3872072be4fb133b0d9082bb067a00034e84f654d4663f5a58e630368"
PAD=(49,69)
MEET=(49,70)
NAME="Paldea: The Way Home arrival [QA]"

def stage(finale,city_archive,out):
    finale=finale.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(finale),"Expected separate epilogue output")
    receipt=json.loads(child(finale,"area-zero-finale-stage.json").read_bytes())
    require(receipt["qa_only"] and not receipt["credits_enabled"] and receipt["map"]==8056,"Unreviewed Zero Lab")
    body=child(finale,LAB).read_bytes()
    require(sha256(body).hexdigest()==receipt["files"][LAB],"Unexpected Zero Lab body")
    lab,lab_grid,lab_floor=read_cells(body)
    old_lab,_,_=read_cells(body)
    marker,=[row for row in receipt["events"] if row["role"]=="farewell"]
    gate=lab.attrs["@events"][marker["id"]]
    require(gate.attrs["@name"]==b"Paldea: Zero Lab farewell [QA]" and
            [gate.attrs["@x"],gate.attrs["@y"]]==marker["coordinate"],
            "Expected exact owned exit")
    require(city_archive.stat().st_size<=100_000 and sha256(city_archive.read_bytes()).hexdigest()==CITY_ZIP,
            "Unrecognized Mesagoza stage")
    with ZipFile(city_archive) as src:
        map_members=[p for p in src.namelist() if p==CITY or p.endswith("/"+CITY)]
        require(len(map_members)==1,"Expected one physical Map8002")
        native=src.read(map_members[0])
    city,(w,h),floor=read_cells(native)
    events=city.attrs["@events"]
    roles={e.attrs["@name"] for e in events.values()}
    require({b"Paldea: Starfall clavell [QA]",b"Paldea: Starfall penny [QA]",b"Paldea: Starfall thanks [QA]"}<=roles,
            "The selected Mesagoza source lost its other story actors")
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    require(all(0<=x<w and 0<=y<h and floor[y*w+x]==385 and (x,y) not in blocked for x,y in (PAD,MEET)),
            "The epilogue would overlap a prior scene or land off the civic road")
    ident=max(events,default=0)+1
    page=event_page(sprite="NPC_SV_Nemona",
                    script="PaldeaAreaZeroReturnScene.credits(@event_id,get_character(0))")
    page.attrs["@graphic"].attrs["@direction"]=8
    events[ident]=ruby("RPG::Event",id=ident,name=NAME.encode(),x=MEET[0],y=MEET[1],pages=[page])
    gp,=gate.attrs["@pages"]
    code=b"PaldeaAreaZeroReturnScene.leave?(@event_id,get_character(0))"
    gp.attrs["@list"]=[command(111,0,[12,code]),command(201,1,[0,8002,*PAD,2,0]),command(412,0,[]),command(0,0,[])]
    runtime="\n".join(Path(__file__).with_name(n).read_text(encoding="utf8") for n in (
        "paldea_area_zero_return.rb","paldea_area_zero_return_scene.rb"))
    runtime+=f"\nPaldeaAreaZeroReturn.bind_arrival!([8002,{ident},{json.dumps(NAME)},{MEET[0]},{MEET[1]}])\n"
    outputs={LAB:serialize(lab,EVENT_CLASSES),CITY:serialize(city,EVENT_CLASSES),
             "area-zero-return-runtime.rb":runtime.encode()}
    new_lab,dims,tiles=read_cells(outputs[LAB])
    new_city,dn,f=read_cells(outputs[CITY])
    old_city,_,_=read_cells(native)
    require(tiles==lab_floor and dims==lab_grid and f==floor and dn==(w,h) and
            all(v==new_lab.attrs["@events"][k] for k,v in old_lab.attrs["@events"].items() if k!=marker["id"]) and
            all(v==new_city.attrs["@events"][k] for k,v in old_city.attrs["@events"].items()),
            "Unrelated Area Zero or Mesagoza scene changed")
    for rel,data in outputs.items():
        dest=out/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    handoff={"qa_only":True,"new_map":8002,"arrival":PAD,"actor":MEET,"actor_id":ident,
             "recipient_gameplay_tested":False,"preserves_starfall":True,"story_ending_set_only_after_local_credits":True,
             "files":{n:sha256(b).hexdigest() for n,b in outputs.items()}}
    (out/"area-zero-return-receipt.json").write_text(json.dumps(handoff,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_AREA_ZERO_SIGNED_RETURN_STATIC_OK",ident,8002)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("finale","city_archive","out"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    stage(a.finale,a.city_archive,a.out)
