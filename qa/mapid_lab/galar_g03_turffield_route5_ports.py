"""Join only the two known audited Route 5/Turffield mouths in isolated scratch."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import galar_g02_sonia_native_pages as pages
import galar_postwick_pilot as native
from galar_g02_six_map_bundle import check_cell

DOORS={
    "turffield_to_route5":(7003,7526,(61,33),(60,33),6,(7015,1,12,6)),
    "route5_to_turffield":(7015,7516,(0,12),(1,12),4,(7003,60,33,4)),
}
def sha(b):return sha256(b).hexdigest()
def must(v,msg):
    if not v:raise ValueError(msg)
def receipt(d):return json.loads((d/"receipt.json").read_bytes())
def read(p,digest):
    must(p.is_file() and not p.is_symlink(),"missing exact input")
    b=p.read_bytes()
    must(sha(b)==digest,"changed "+p.name)
    return b
def stage(world,route,pair,out):
    temp=Path(os.environ["RUNNER_TEMP"]).resolve()
    must(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==temp and
      not out.exists() and not out.is_symlink(),"detached CI directory only")
    # 7003 supplied by the exact early campaign projection, not redraw.
    w=receipt(world)
    must(w["candidate_maps"]==22 and w["rekeyed_first_mine"] and not (
         w["native"] or w["mounted"] or w["installer"]),"wrong exact 22-map input")
    def world_file(rel):return read(world/rel,w["files"][rel])
    tm=world_file("Data/Map7003.rxdata")
    home=native.loads(tm).attrs
    tr=native.loads(world_file("Data/Tilesets.rxdata"))[home["@tileset_id"]]
    must(tr and tr.attrs["@tileset_name"]==b"QA_Galar03_turffield","wrong signed Turffield role")
    r=receipt(route);linked=receipt(pair)
    must(r["map"]==7015 and linked["from"]==7015 and linked["to"]==7004 and
      linked["route5_source_sha256"]==r["map_sha256"] and
      linked["western_return_compiled"] and not (linked["mounted"] or linked["native"] or linked["installer"]) and
      r["dry_bridge"]==83 and r["grass_count"]==159,"wrong sealed Route 5 version")
    rm=read(pair/"Map7015-east-action.candidate.rxdata",linked["route5_candidate_sha256"])
    role=native.loads(read(route/"candidate-role.rxdata",r["role_sha256"]))[1]
    must(role.attrs["@tileset_name"]==b"QA_Galar04_Route5","wrong Route 5 tileset")
    originals={7003:(tm,tr),7015:(rm,role)}
    result={}; evidence={}
    for key,(mid,eid,cap,stand,face,target) in DOORS.items():
        b,raw=originals[mid]
        check_cell(b,raw,cap,stand,face)
        base=native.loads(b)
        atlas_events=base.attrs["@events"]
        must(eid not in atlas_events and not any((e.attrs["@x"],e.attrs["@y"]) in (cap,stand)
          for e in atlas_events.values()),"staged page overlaps another event")
        if mid==7015:
            must(set(atlas_events)==set(range(7511,7516)),"existing Route 5 story or east door changed")
        command=("defined?(BlueGalarTurffieldRoute5Gate) && "+
          f"BlueGalarTurffieldRoute5Gate.authorize!(:{key},self)").encode()
        page=pages.action(eid,*cap,"GALAR_FIELD_ROAD_"+key.upper(),[
          pages.cmd(111,0,12,command),pages.cmd(201,1,0,*target,0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        final=pages.mount_only_pages(b,{eid:page})
        body=native.loads(final)
        must(body.attrs["@events"].pop(eid)==page and body==base,"changed unrelated geometry/events")
        result[mid]=final
        evidence[key]={"map":mid,"action":eid,"cap":cap,"stand":stand,"face":face,
          "target":target,"before":sha(b),"after":sha(final),"preserved_events":sorted(atlas_events)}
    root=Path(__file__).resolve().parents[2]
    gate=(root/"scripts/regions/GalarTurffieldRoute5Gate.rb").read_bytes()
    seed=(route/"receipt.json").read_bytes()+(pair/"receipt.json").read_bytes()+(world/"receipt.json").read_bytes()
    cohort=sha(seed+b"\x00"+b"\x00".join(bytes.fromhex(sha(b)) for _,b in sorted(result.items())))
    before=b"  PINS={}.freeze"
    pins=",".join(f'{mid}=>"{sha(b)}".freeze' for mid,b in sorted(result.items()))
    must(gate.count(before)==1,"production gate authority is forbidden")
    signed=gate.replace(before,f'  PINS={{"{cohort}".freeze=>{{{pins}}}.freeze}}.freeze'.encode(),1)
    out.mkdir()
    (out/"GalarTurffieldRoute5Gate.rb").write_bytes(signed)
    for mid,b in result.items():(out/f"Map{mid}.candidate.rxdata").write_bytes(b)
    (out/"receipt.json").write_text(json.dumps(dict(doors=evidence,route5_terraintag_unchanged=True,
      hulbury_east_preserved=True,native=False,armed=False,installer=False,cohort=cohort,
      gate_sha256=sha(signed)),sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G03_TURFFIELD_ROUTE5_PAGES_OK reciprocal=2 east_preserved=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
