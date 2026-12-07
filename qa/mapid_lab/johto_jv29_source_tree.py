"""Compose real pinned draft bytes in scratch only. No event, target, or victory."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

import johto_jv25_dance_theater_geometry as geom
import johto_jv26_dance_theater_rocket as trainer
from server.ruby_marshal import loads

Q=Path(__file__).resolve().parent
HGT="49a2dee8d19757920bea053e04b552cbaef54f1108af59f34de229f5abd50e25"
PINS={"johto_jv25_dance_theater_geometry.json":"b87bb51b59a16c9453261ad58aa551dc9cf1cb70",
      "johto_jv26_dance_theater_trainer.json":"7df121e7612b0184f4d27868395abe2ef23f9237",
      "johto_jv26_dance_theater_trainer.pbs.txt":"cc78c8ca36082eb9c3bbecd5dfc373a34f704a97"}
OLD=b'return false unless TrainerBattle.start(DANCE_ROCKET_TYPE, "Rocket", 0) == true'
STRICT=b'return false unless true.equal?(TrainerBattle.start(DANCE_ROCKET_TYPE, "Rocket", 0))'
ROOM="draft/theater.mapdraft"
ROSTER="draft/rocket.pbsdraft"
GUARD="draft/ecruteak.rbdraft"
PILOT="draft/johto-pilot.rbdraft"
RECEIPT="draft/kanto-palette-metadata.json"
MANIFEST="manifest.json"
KEY="johto:hgss:ecruteak_dance_theater"


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,msg):
    geom.require(ok,msg)


def jsonbytes(x):
    return (json.dumps(x,sort_keys=True)+"\n").encode()


def read_here(name):
    return trainer.read(Q/name,PINS[name])


def guard_from_exact(cache):
    before=trainer.read(cache/"jv23.rb","61fca0b0882024a231372737fbc38c6e8c05c577")
    need(before.count(OLD)==1,"JV23 exact strict winner edit path not unique")
    after=before.replace(OLD,STRICT)
    need(after.replace(STRICT,OLD)==before and
         b"DANCE_ROCKET_TYPE = :BLUE_JOHTO_DANCE_ROCKET" in after and
         after.index(b"unless trainers_ready?",after.index(b"def self.dance_theater_rocket")) <
         after.index(STRICT) < after.index(b'flags["dance_theater_rocket_defeated"] = true'),
         "exact guard is not ordered readiness then literal-true battle then reward possibility")
    return after


def packed(cache):
    d=json.loads(read_here("johto_jv25_dance_theater_geometry.json"))
    t=json.loads(read_here("johto_jv26_dance_theater_trainer.json"))
    p=geom.pinned(cache,"kanto-interior-receipt.json")
    slot=geom.palette(p)
    g=geom.prove(d,slot)
    need(g["map_sha256"]==HGT and g["connected_dry_cells"]==396 and not t["compiled_profile"]
         and t["map_id"] is None and t["npc_binding"] is None and not t["enabled"] and
         t["hgss"]["party"]==[["KOFFING",12]] and t["hgss"]["index"]==601,"wrong exact JV25/JV26 source")
    w,h,rows=(d["room"][k] for k in ("width","height","rows"))
    assets={}
    data={
         ROOM:geom.detached_map(w,h,rows,0),
         ROSTER:read_here("johto_jv26_dance_theater_trainer.pbs.txt"),
         GUARD:guard_from_exact(cache),
         PILOT:trainer.read(Q.parents[1]/"scripts/regions/JohtoPilot.rb","f979a02711a8e5606fbb88757bfd0598f6146682"),
         RECEIPT:p,
    }
    for role,(src,blob) in trainer.FACES.items():
        n=Path(src).name
        raw=trainer.read(cache/n,blob)
        target="art-references/"+n
        assets[role]={"path":target,"source_stock_path":src,"source_blob":blob,"bound":False}
        data[target]=raw
    st=d["stance"]
    doc={"schema":"johto-theater-detached-source-pack-v1","map_key":KEY,"map_id":None,
         "external_landing":None,"target_profile":None,"runtime_palette_binding":None,
         "compiled_trainer_binding":None,"runtime_actor_event_bindings":[],
         "blocked_exterior_author_frontage":"JV28_47845466462_no_unique_anchor", "enabled":False,
         "geometry":ROOM,"original_geometry_sealed_sha256":HGT,
         "logical_palette_metadata_only":RECEIPT,"guard":GUARD,"pilot_guard_dependency":PILOT,
         "encounter":{"fragment":ROSTER,"story_lookup":["BLUE_JOHTO_DANCE_ROCKET","Rocket",0],
                      "original_trainer_index":601,"party":[["KOFFING",12]],"mounted":False},
         "asset_references":assets,
         "reserved_approaches":{
          "rocket":{"at":st["rocket_facing_space"],"face":8,"symbolic_role_site":st["rocket_space"],
                    "asset_role":"rocket_field","encounter_role":"rocket_only"},
          "miki":{"at":st["miki_facing_space"],"face":8,"symbolic_role_site":st["miki_space"],
                  "asset_role":"kimono_field","encounter_role":None}},
         "entrance":{"sealed":st["sealed_entry"],"return_stance":st["return_approach"],"transfer":None},
         "files":{k:digest(raw) for k,raw in data.items()}}
    data[MANIFEST]=jsonbytes(doc)
    return data,doc,d,slot


def verify(root,doc,orig,slot):
    fresh=json.loads((root/MANIFEST).read_bytes())
    need(fresh==doc and not fresh["enabled"] and
         all(fresh[k] is None for k in ("map_id","external_landing","target_profile","runtime_palette_binding","compiled_trainer_binding"))
         and fresh["runtime_actor_event_bindings"]==[] and fresh["entrance"]["transfer"] is None,
         "detached scratch document cannot carry live links or bindings")
    need(set(fresh["files"])|{MANIFEST}=={x.relative_to(root).as_posix() for x in root.rglob("*") if x.is_file()},
         "unexpected payload exists")
    for p,sha in fresh["files"].items():
        need(not (root/p).is_symlink() and digest((root/p).read_bytes())==sha,"detached entry hash differs: "+p)
    map_=loads((root/ROOM).read_bytes())
    a=map_.attrs
    w,h=a["@width"],a["@height"]
    need(map_.name=="RPG::Map" and (w,h)==(35,26) and a["@tileset_id"]==0 and
         a["@events"]=={} and a["@encounter_list"]==[] and geom.palette((root/RECEIPT).read_bytes())==slot,
         "detached dry map or logical palette declined: no live slot allowed")
    a["@tileset_id"]=slot
    from stage import serialize
    need(digest(serialize(map_))==doc["original_geometry_sealed_sha256"],"source geometry differs from JV25")
    cells=struct.unpack_from(f"<{w*h*3}H",a["@data"].data,20)
    dry={(x,y) for y in range(h) for x in range(w) if cells[x+y*w]==760}
    need(len(dry)==396 and not set(cells[w*h:])-{0},"dry floor or overlay changed")
    marked={k:tuple(v) for k,v in orig["stance"].items()}
    live={marked[k] for k in geom.MOVING}
    floors=dry-live
    distances=geom.reachable(marked["return_approach"],floors)
    checks={}
    for who,r in fresh["reserved_approaches"].items():
        at,site=tuple(r["at"]),tuple(r["symbolic_role_site"])
        need(site in live and at in distances and (at[0],at[1]-1)==site and r["face"]==8 and
             (r["encounter_role"]=="rocket_only")== (who=="rocket") and
             r["asset_role"]=={"rocket":"rocket_field","miki":"kimono_field"}[who],
             "stage approach does not address the exact symbolic actor or implies Miki fights")
        checks[who]=distances[at]
    need((17,25) not in dry and marked["left_descent"] in distances and marked["right_descent"] in distances,
         "one of the formal approach paths or sealed door changed")
    r=(root/ROSTER).read_text()
    s=[l.strip() for l in r.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    need(s==["[BLUE_JOHTO_DANCE_ROCKET,Rocket,0]","Pokemon = KOFFING,12"] and
          doc["encounter"]["party"]==[["KOFFING",12]] and not doc["encounter"]["mounted"],
          "does not resolve exact single-Koffing draft")
    sheet_refs={}
    for name,ref in fresh["asset_references"].items():
        src,blob=trainer.FACES[name]
        raw=trainer.read(root/ref["path"],blob)
        need((ref["source_stock_path"],ref["source_blob"],ref["bound"])==(src,blob,False),"unbound asset changed")
        with Image.open(BytesIO(raw)) as sheet:
            count=1 if name.endswith("_portrait") else 16
            need(sheet.mode=="RGBA" and sheet.format=="PNG" and
                 sheet.size==((160,160) if count==1 else (256,256)),"art reference format changed")
            a=sheet.getchannel("A")
            need(a.getbbox() is not None and (count==1 or all(a.crop((x,y,x+64,y+64)).getbbox()
                 for x in range(0,256,64) for y in range(0,256,64))),"empty expected original frame")
            sheet_refs[name]=count
    return {"dry_approach_steps_with_all_symbolic_actors_blocking":checks,
            "reference_frame_counts":sheet_refs,"roof_or_exterior_landing":None,
            "trainer_party":[["KOFFING",12]],"ready_or_victory_written":0,"actual_npc_events":0,"native":False}


def main(cache):
    data,doc,geom_,slot=packed(cache)
    with TemporaryDirectory(prefix="blue-johto-jv29-") as d:
        root=Path(d)
        for p,raw in data.items():
            fn=root/p
            fn.parent.mkdir(parents=True,exist_ok=True)
            with fn.open("xb") as out:
                out.write(raw)
        report=verify(root,doc,geom_,slot)
        subprocess.run(["ruby",str(Q/"johto_jv29_no_mount_guard.rb"),GUARD,PILOT,
                        doc["files"][GUARD],doc["files"][PILOT]],cwd=root,check=True,timeout=20)
        errors=0
        for p in (ROOM,ROSTER,GUARD,doc["asset_references"]["kimono_field"]["path"]):
            (root/p).write_bytes(data[p]+b"\0")
            try:
                verify(root,doc,geom_,slot)
            except ValueError as exc:
                need("hash differs" in str(exc),"tamper detection failure")
                errors+=1
            else:
                raise ValueError("detached bytes were changed without rejection")
            (root/p).write_bytes(data[p])
        need(errors==4 and verify(root,doc,geom_,slot)==report,"scratch restore drift")
    need(not root.exists(),"scratch tree not deleted")
    print(json.dumps({**report,"marker":"JOHTO_JV29_THEATER_DETACHED_SOURCE_TREE_OK","map_id":None,
                     "guard_hash":doc["files"][GUARD],"verified_manifest_entries":len(doc["files"]),
                     "tamper_rejections":errors,"temporary_tree_deleted":True,"external_artifacts":0,
                     "runtime_palette_loader_verified":False,"source_files_published":False},sort_keys=True),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
