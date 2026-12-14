"""Repin projected contact descriptors to the new 24-map Marshal world.

Does not register the scope, enable the restaurant, or load RPG Maker.
"""
from hashlib import sha256
from pathlib import Path
import json,os,sys
import galar_postwick_pilot as native
from galar_g02_south_delta import load_checked

ROOT=Path(__file__).resolve().parents[2]
def sha(raw):return sha256(raw).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(ok,m):
    if not ok:raise ValueError(m)
def stage(world,delta,west,route,east,cast,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       x.resolve().parent==tmp and not x.is_symlink() for x in (world,delta,west,route,east,cast,out)),"sealed hosted inputs only")
    wb=(world/"receipt.json").read_bytes(); w=json.loads(wb)
    db=(delta/"receipt.json").read_bytes();d=json.loads(db)
    ws,r,e,c=map(lambda p:json.loads((p/"receipt.json").read_bytes()),(west,route,east,cast))
    ck(w["candidate_maps"]==d["maps"]==24 and w["rekeyed_hulbury"] and w["hulbury_delta_sha256"]==sha(db) and
       [w[k] for k in ("native","mounted","expanded_boot_permitted","hulbury_source_armed")]==[False]*4 and
       [ws["native"],ws["armed"],r["ports_mounted"],e["mounted"],c["mount_permitted"],c["restaurant_open"]]==[False]*6,
       "wrong candidate version or prematurely armed host")
    def read_world(rel):return load_checked(world,rel,w["files"][rel])
    maps={m:read_world(f"Data/Map{m}.rxdata") for m in (7003,7004,7015)}
    p={m:sha(b) for m,b in maps.items()}
    roles=native.loads(read_world("Data/Tilesets.rxdata"))
    hc=native.loads(maps[7004]);hi=hc.attrs["@tileset_id"];hr=roles[hi]
    proof=enc({"map_sha256":p[7004],"role_sha256":sha(native.serialize([None,hr])),
                "atlas_sha256":sha(read_world("Graphics/Tilesets/QA_Galar03_Hulbury.png"))})
    land=json.loads(proof)
    old=load_checked(cast,"story-contact-bound-candidate.json",c["story_contact_candidate_sha256"])
    contacts={**json.loads(old),**land};contact_bytes=enc(contacts)
    candidate_west=ws["doors"]["turffield_to_route5"]
    ck(candidate_west["after"]==p[7003] and
       p[7004]==d["new_maps"]["7004"] and p[7015]==d["new_maps"]["7015"] and
       land["role_sha256"]==d["role_table"]["7004"]["hash"] and
       land["atlas_sha256"]==d["role_table"]["7004"]["atlas"] and
       set(hc.attrs["@events"])=={7520,7521,7522} and c["west_action_map_sha256"]==e["hulbury_candidate_sha256"],
       "new stage changed actors or role")
    # Predecessor linkage west_action_map_sha256 remains the same historical
    # projection. Actual current runtime role hashes below use only new body.
    cast_rekey={**c,"candidate_map_sha256":p[7004],"story_contact_candidate_sha256":sha(contact_bytes)}
    east_rekey={**e,"route5_candidate_sha256":p[7015]}
    route_rekey={**r,"map_sha256":p[7015]}
    cohort=sha(wb+db+enc(p))
    gate=(ROOT/"scripts/regions/GalarTurffieldRoute5Gate.rb").read_bytes()
    ck(gate.count(b"  PINS={}.freeze")==1,"on-disk production auth")
    pins=",".join(f'{mid}=>"{p[mid]}".freeze' for mid in (7003,7015))
    gate=gate.replace(b"  PINS={}.freeze",f'  PINS={{"{cohort}".freeze=>{{{pins}}}.freeze}}.freeze'.encode(),1)
    files={"hulbury-cast.json":enc(cast_rekey),"hulbury-contacts.json":contact_bytes,"hulbury-doors.json":enc(east_rekey),
      "route5-story.json":enc(route_rekey),"GalarTurffieldRoute5Gate.rb":gate}
    out.mkdir()
    for name,blob in files.items():(out/name).write_bytes(blob)
    (out/"receipt.json").write_bytes(enc({"world":sha(wb),"delta":sha(db),"world_count":24,"cohort":cohort,
      "map_pins":p,"files":{k:sha(v) for k,v in files.items()},"restaurant_open":False,
      "scopes_published":0,"native":False,"installer":False}))
    print("MAPID_GALAR_G03_HULBURY_24_STORY_PINS_OK west_east_guarded=true actors=6 sources=5 armed=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
