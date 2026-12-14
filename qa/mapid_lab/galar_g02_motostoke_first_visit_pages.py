"""Place city story Actors and the Stadium registrar without opening exits."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_motostoke_city_layers as city
import galar_g02_motostoke_room_layers as rooms
import galar_g02_south_land_seam_audit as dry
import galar_g02_sonia_native_pages as pages

CAST={"center_sonia":(7347,"trainer_BLUE_GALAR_SONIA_QA"),
      "lower_leon":(7348,"NPC_SWSH_Leon"),
      "lobby_registrar":(7349,"trainer_BLUE_GALAR_MOTOSTOKE_REGISTRAR_QA")}
def sha(b):return sha256(b).hexdigest()
def ck(x,msg):
    if not x:raise ValueError(msg)

def seat(plane,role,actor_anchor,root,protected,fixtures):
    """Fit a real stand and actor without severing any required branch."""
    options=[]
    fixed=set(protected)|set(fixtures)
    for q in plane.flags:
        px,py=q
        gap=abs(px-actor_anchor[0])+abs(py-actor_anchor[1])
        if gap>5 or q in fixed or plane.flags[q]==15 or q in plane.grass:continue
        walk=plane.distances(root,(*fixtures,q))
        if not set(protected)<=walk.keys():continue
        for face,dx,dy,_out,_back in dry.DIR:
            pos=(q[0]-dx,q[1]-dy)
            if pos in walk and pos not in fixed and plane.seat(pos,q):
                options.append((gap,walk[pos],int(face!=8),q,pos,face))
    ck(options,"no dry, unobstructing contact at signed "+role+" landmark")
    _,_,_,q,pos,face=min(options)
    return q,pos,face

def actors(chosen):
    group={}
    for role,(tile,stand,face) in chosen.items():
        eid,sprite=CAST[role]
        name="GALAR_MOTOSTOKE_FIRST_"+role.upper()
        script=("defined?(BlueGalarMotostokeFirstVisit) && BlueGalarMotostokeFirstVisit.active && "+
                f"BlueGalarMotostokeFirstVisit.active.play(:{role}, self)").encode()
        e=pages.action(eid,*tile,name,[pages.cmd(355,0,script),pages.cmd(0,0)],sprite)
        group[eid]=e
    return group

def stage(south,lift,interiors,archive,out):
    scratch=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==scratch and not p.is_symlink()
       for p in (south,lift,out)) and not out.exists(),"use a fresh hosted scratch candidate")
    land=json.loads((south/"receipt.json").read_bytes())
    light=json.loads((lift/"receipt.json").read_bytes())
    raw=(lift/"Map7002.candidate.rxdata").read_bytes()
    ck(land["entire_land_corridor_reviewed"] and light["armed"] is False and
       light["candidate"]==sha(raw) and light["map"]==7002,"city draft closure changed")
    p=dry.Plane(south/"city","city","city-candidate.rxdata",7002,land["maps"]["city"]["body"])
    roots=(city.LOWER_ENTRY,city.LOWER,city.NAMED["lower_pokemon_center"])
    prev=[]
    city_contacts={}
    for key,anchor in (("center_sonia",(48,52)),("lower_leon",(52,24))):
        row=seat(p,key,anchor,city.LOWER_ENTRY,(*roots,*(m[1] for m in city_contacts.values())),
                 (*prev,(55,61),(55,21),(55,17)))
        city_contacts[key]=row
        prev.append(row[0])
    ck(city.UPPER not in p.distances(city.LOWER_ENTRY,prev),"possible physical lift bypass")
    new_city=pages.mount_only_pages(raw,actors(city_contacts))
    ck(sorted(dry.GO.loads(new_city).attrs["@events"])==[7336,7345,7346,7347,7348],
       "first visit changed an unrelated city event")
    out.mkdir()
    room=out/"rooms";rooms.stage(interiors,archive,room)
    room_info=json.loads((room/"receipt.json").read_bytes())
    l=room_info["rooms"]["lobby"]
    ck(l["map_id"] is None and l["dry"]==254 and not room_info["warps"],"not the sealed approved lobby")
    view=dry.Plane(room,"lobby","lobby.rxdata",None,l["compiled_sha256"])
    start=tuple(l["arrival_candidate"])
    valid_row=tuple(l["contacts"]["registration"][:2])
    # Put the registrar between the original seating and the desk approach;
    # art and wall closure are not changed, including the arena trigger.
    tile=seat(view,"lobby_registrar",valid_row,start,(start,valid_row,(12,3)),[(12,17),(12,2)])
    lobby=(room/"lobby.rxdata").read_bytes()
    new_lobby=pages.mount_only_pages(lobby,actors({"lobby_registrar":tile}))
    (out/"Map7002.candidate.rxdata").write_bytes(new_city)
    (out/"lobby.candidate.rxdata").write_bytes(new_lobby)
    exact_rooms={k:{label:sha((room/(k+suf)).read_bytes()) for label,suf in
      (("role_sha256","-role.rxdata"),("atlas_sha256","-atlas.png"))} for k in room_info["rooms"]}
    proof={}
    for k,(xy,st,f) in (*city_contacts.items(),("lobby_registrar",tile)):
        eid,sprite=CAST[k]
        proof[k]=dict(role="motostoke_lobby" if k=="lobby_registrar" else "city",id=eid,
            action=xy,stand=st,face=f,sprite=sprite)
    (out/"receipt.json").write_text(json.dumps(dict(city={"id":7002,"base":sha(raw),"candidate":sha(new_city)},
        lobby={"id":None,"base":sha(lobby),"candidate":sha(new_lobby)},contacts=proof,room_assets=exact_rooms,
        preserved_city_actions=[7336,7345,7346],lower_to_upper_walk=False,city_inn_active=False,
        stadium_active=False,placeholder_art=["center_sonia","lobby_registrar"],native=False,armed=False,installer=False),
        sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_MOTOSTOKE_FIRST_VISIT_STAGED actors=3 lower_return_preserved=true native=false armed=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
