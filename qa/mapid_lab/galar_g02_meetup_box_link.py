"""Seat Sonia on the approved Meetup frontage without blocking either exit."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_south_land_seam_audit as south
import galar_g02_sonia_native_pages as story
SRC_MID=7038
ACTOR=7330
SPRITE=story.SPRITE
NAME="GALAR_MEETUP_SONIA_BOX_LINK"

def h(b):return sha256(b).hexdigest()
def ck(v,msg):
    if not v:raise ValueError(msg)

def stage(land,action,items,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==root for p in (land,action,out))
       and not out.exists(),"fresh scratch only")
    b=(land/"receipt.json").read_bytes()
    g=json.loads(b)
    a=json.loads((action/"receipt.json").read_bytes())
    ck(a["geometry"]==h(b) and a["prepared"]==6 and not a["armed"] and
       g["entire_land_corridor_reviewed"] is True,"require exact detached southern route")
    meta=items.read_bytes()
    ck(sha1_blob(meta)=="60a775df6b53c673a63b01bf662e86c27c91504e","wrong existing Box Link catalog")
    blob=meta.decode("utf-8-sig").replace("\r\n","\n").split("[POKEMONBOXLINK]\n",1)
    ck(len(blob)==2 and "Flags = KeyItem" in blob[1].split("\n[",1)[0],
       "missing stock item; never add a duplicate")
    p=south.Plane(land/"meetup","meetup","meetup-candidate.rxdata",SRC_MID,g["maps"]["meetup"]["body"])
    original=(action/f"Map{SRC_MID}.candidate.rxdata").read_bytes()
    ck(h(original)==a["maps"]["meetup"]["candidate"],"changed Meetup Action preimage")
    seats=g["contacts"]["meetup"]
    start,end=tuple(seats["in"]["stand"]),tuple(seats["out"]["stand"])
    fixed={tuple(row[f]) for row in seats.values() for f in ("action","stand")}
    local=[]
    for xy,f in p.flags.items():
        x,y=xy
        if f==15 or xy in fixed or xy in p.grass or abs(x-12)+abs(y-8)>7:continue
        reach=p.distances(start,[(tuple(seats["out"]["action"])),xy])
        if end not in reach:continue
        for face,dx,dy,_out,_back in south.DIR:
            approach=(x-dx,y-dy)
            if approach in reach and approach not in fixed and p.seat(approach,xy):
                local.append((abs(x-12)+abs(y-8),reach[end],abs(y-8),xy,approach,face))
    ck(bool(local),"no authentic dry seat near Meetup fence; no guessed actor position")
    _,steps,_,xy,stand,face=min(local)
    lines=("c=defined?(BlueGalarMeetupGift) && BlueGalarMeetupGift.active; "+
           "r=c && c.talk!(self); if r==:new_link; pbMessage('Sonia entregou o Pokémon Box Link!'.dup); "+
           "elsif r==:kept_existing; pbMessage('Você já tem um Pokémon Box Link.'.dup); "+
           "elsif r==:retry; pbMessage('Libere espaço na Bolsa e fale comigo de novo.'.dup); end").encode()
    e=story.action(ACTOR,*xy,NAME,[story.cmd(355,0,lines),story.cmd(0,0)],SPRITE)
    updated=story.mount_only_pages(original,{ACTOR:e})
    ck(sorted(south.GO.loads(updated).attrs["@events"])==[ACTOR,7331],"unreviewed Meetup actor or portal")
    out.mkdir()
    (out/"Map7038.candidate.rxdata").write_bytes(updated)
    se={"map":SRC_MID,"event":ACTOR,"actor_name":NAME,"sprite":SPRITE,"stand":stand,"action":xy,"face":face,
        "source":h(original),"candidate":h(updated),"stock_item":"POKEMONBOXLINK","dry_crossing_steps":steps,
        "meetup_rail_action_7305_needs_exact_rebase":True,"native":False,"mounted":False,"final_sprite":False}
    (out/"receipt.json").write_text(json.dumps(se,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_MEETUP_SONIA_BOX_LINK_STAGED actor=1 stock_item=1 through_path=true native=false")

def sha1_blob(data):
    from hashlib import sha1
    return sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
