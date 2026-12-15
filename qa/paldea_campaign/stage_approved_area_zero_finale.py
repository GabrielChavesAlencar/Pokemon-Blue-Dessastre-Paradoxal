"""Add the physical sealed Zero Lab battle chamber, leaving the Mesagoza outro pending."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import serialize
from mount_approved_player_home import connected
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_area_zero_stations import command,step
from stage_approved_opening_art import child,require

MAP = "Data/Map8056.rxdata"
PORTRAITS = {
 "Graphics/Trainers/PALDEAN_SV_PROFESSOR_SADA.png":("Graphics/Trainers/PALDEA_QA_ZERO_SADA.png","af1c64c783ac13dbf2f8b4e61083cbdebbc6025f"),
 "Graphics/Trainers/PALDEAN_SV_PROFESSOR_TURO.png":("Graphics/Trainers/PALDEA_QA_ZERO_TURO.png","7e304e049d679b122a38fb800f8516b669822024"),
 "Graphics/Characters/NPC_SV_Sada.png":("Graphics/Characters/trainer_PALDEA_QA_ZERO_SADA.png","4d9d2909c6087d611419f9127d2ee0a8a0257412"),
 "Graphics/Characters/NPC_SV_Turo.png":("Graphics/Characters/trainer_PALDEA_QA_ZERO_TURO.png","9200cf27674d11cecc075a9467d1c7110926c442"),
}

def stage(stations,geometry,donor,kit,out):
    stations,geometry,donor=(p.resolve(strict=True) for p in (stations,geometry,donor))
    require(not out.exists() and not out.resolve().is_relative_to(stations),"Expected fresh QA output")
    lock=json.loads(child(stations,"area-zero-station-stage.json").read_bytes())
    require(lock["qa_only"] and not lock["credits_enabled"] and not lock["professor_battle_installed"],
            "Expected sealed station stage")
    raw=child(stations,MAP).read_bytes()
    require(sha256(raw).hexdigest()==lock["files"][MAP],"Unexpected laboratory staging input")
    receipt=json.loads(child(geometry,"area-zero-terrain-receipt.json").read_bytes())
    row,=[r for r in receipt["maps"] if r["mapid"]==8056]
    require(len(row["sectors"])==2,"Expected exactly the lobby and time machine chamber")
    staged_m,(w,h),layers=read_cells(raw)
    require(tuple(row["grid"])==(w,h),"Unexpected laboratory shape")
    floor={(i%w,i//w) for i,v in enumerate(layers[:w*h]) if v==385}
    roots=[tuple(s["anchor"]) for s in row["sectors"]]
    sectors=[connected(floor,p) for p in roots]
    require([len(c) for c in sectors]==[s["dry_cells"] for s in row["sectors"]] and
            not (sectors[0]&sectors[1]),"Unexpected connected laboratory rooms")
    events=staged_m.attrs["@events"]
    event_xy={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    prior=json.loads(child(stations,"area-zero-station-stage.json").read_bytes())
    reserved={(v["target"][1],v["target"][2]) for v in prior["events"] if v["target"] and v["target"][0]==8056}
    require(len(event_xy)==1 and roots[0] in reserved,"Expected a guarded lab entrance and return")
    used=event_xy | reserved | set(roots)
    records=[]
    bindings=[]
    for role,sector,destination in (("elevator",0,1),("leave_chamber",1,0),("professor",1,None),
                                     ("protocol",1,None),("farewell",1,None)):
        point=None
        for candidate in sorted(sectors[sector]-used,key=lambda p:(-step(p,roots[sector]),p[1],p[0])):
            if step(candidate,roots[sector])<2:
                continue
            stand=next((p for p in sorted(sectors[sector]-used) if step(p,candidate)==1),None)
            if stand is not None:
                point=candidate
                used.update({candidate,stand})
                break
        require(point is not None,"No independent dry point for "+role)
        x,y=point
        eid=max(events,default=0)+1
        label="Paldea: Zero Lab "+role+" [QA]"
        if destination is None:
            f=f"PaldeaAreaZeroFinaleScene.act(:{role},@event_id,get_character(0))"
            page=event_page(script=f)
            page.attrs["@trigger"]=1
            page.attrs["@through"]=True
            bindings.append(f'[:{role},{eid},{json.dumps(label)},{x},{y}]')
        else:
            dx,dy=roots[destination]
            f=f"PaldeaAreaZeroFinaleScene.elevator?(:{role},@event_id,get_character(0))"
            page=event_page(warp=(8056,dx,dy),touch=True)
            page.attrs["@list"]=[command(111,0,[12,f.encode()]),command(201,1,[0,8056,dx,dy,2,0]),
                                 command(412,0,[]),(command(0,0,[]))]
        events[eid]=ruby("RPG::Event",id=eid,name=label.encode(),x=x,y=y,pages=[page])
        records.append({"role":role,"id":eid,"coordinate":[x,y],"stand":stand,
                        "arrival":roots[destination] if destination is not None else None})
    patched=serialize(staged_m,EVENT_CLASSES)
    final,_,new_layers=read_cells(patched)
    old=read_cells(raw)[0]
    require(final==staged_m and layers==new_layers and all(final.attrs["@events"][k]==v
            for k,v in old.attrs["@events"].items()) and
            {k:v for k,v in old.attrs.items() if k!="@events"}==
            {k:v for k,v in final.attrs.items() if k!="@events"},"Unrelated lab data changed")
    stock_kit=kit.read_bytes()
    require(sha1(f"blob {len(stock_kit)}\0".encode()+stock_kit).hexdigest()==
            "cb868c40e5a3509cb5aef09536cd677b0638c9fa","Unexpected authored battle helper")
    runtime="unless defined?(PaldeaGymBattleKit)\n"+stock_kit.decode("utf8")+"\nend\n"
    runtime+="\n".join(Path(__file__).with_name(n).read_text(encoding="utf8") for n in (
        "paldea_area_zero_finale.rb","paldea_area_zero_native_battle.rb","paldea_area_zero_finale_scene.rb"))
    runtime+="\nPaldeaAreaZeroFinale.bind!([\n"+",\n".join(bindings)+"\n])\n"
    gate_rows={p["role"]:p for p in records if p["arrival"]}
    runtime+="PaldeaAreaZeroFinaleScene.bind_gates!({\n"+",\n".join(
        f':{role}=>[{r["id"]},{json.dumps("Paldea: Zero Lab "+role+" [QA]")},{r["coordinate"][0]},{r["coordinate"][1]}]'
        for role,r in gate_rows.items())+"\n})\n"
    files={MAP:patched,"area-zero-finale-runtime.rb":runtime.encode()}
    for source,(target,digest) in PORTRAITS.items():
        b=child(donor,source).read_bytes()
        require(b.startswith(b"\x89PNG\r\n\x1a\n") and
                sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==digest,"Unexpected official donor portrait")
        files[target]=b
    for rel,body in files.items():
        p=out/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(body)
    (out/"area-zero-finale-stage.json").write_text(json.dumps({
        "qa_only":True,"map":8056,"events":records,"signed_portraits":len(PORTRAITS),
        "mesagoza_arrival_wired":False,"credits_enabled":False,"files":{
          n:sha256(b).hexdigest() for n,b in files.items()}},indent=2)+"\n",encoding="utf8")
    print("PALDEA_AREA_ZERO_ZERO_LAB_STATIC_OK", len(records), len(PORTRAITS))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("stations","geometry","donor","kit","out"):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    stage(a.stations,a.geometry,a.donor,a.kit,a.out)
