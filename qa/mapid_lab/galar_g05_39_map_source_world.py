"""Compose 39 detached Galar maps; preserve older actions and closed elevated terrain."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked

INDEX,TILES="Data/MapInfos.rxdata","Data/Tilesets.rxdata"
ADD={7048:("motostoke_riverbank","Motostoke Riverbank"),7049:("bridge_field","Bridge Field"),
     7050:("stony_wilderness","Stony Wilderness"),7052:("giants_mirror","Giant's Mirror")}
OVER={7042:("east_lake_axewell",7576),7055:("hammerlocke_hills",7572)}
ALL=set(ADD)|set(OVER)
def sha(x):return sha256(x).hexdigest()
def ck(v,msg):
    if not v:raise ValueError(msg)
def pack(d):return(json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()
def num(p):
    m=re.fullmatch(r"Data/Map([0-9]+)\.rxdata",p)
    return int(m[1]) if m else None
def path(mid):return f"Data/Map{mid}.rxdata"
def gate_dest(attrs):
    seq=attrs["@pages"][0].attrs["@list"]
    ck([e.attrs["@code"] for e in seq]==[111,201,0,412,0] and seq[1].attrs["@indent"]==1,
       "new Action transfer is not held behind its signed condition")
    return seq[1].attrs["@parameters"]

def stage(world,north,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(x.resolve().parent==t and not x.is_symlink() for x in (world,north,out)),"hosted scratch only")
    base_proof=(world/"receipt.json").read_bytes()
    wild_proof=(north/"receipt.json").read_bytes()
    w,a=map(json.loads,(base_proof,wild_proof))
    ck(w["candidate_maps"]==35 and w["untouched_prior_maps"]==30 and set(a["maps"])=={str(x) for x in ALL} and
       a["blocked_viaduct_maps"]==[7048,7049,7050] and not (w["active_bindings"] or w["launch_permitted"] or
       a["launch_permitted"] or a["new_warps"] or w["native"] or a["native"]),"untrusted or active predecessor")
    records=a["held_transfers"]
    ck(len(records)==12,"expected all twelve held physical contacts")
    for mid in a["blocked_viaduct_maps"]:
        ck(a["walking_steps_between_contacts"][str(mid)] is None,"do not infer underpass from image")
    original={p:load_checked(world,p,s) for p,s in w["files"].items()}
    old_ids={i for p in original if (i:=num(p)) is not None}
    idx=native.loads(original[INDEX])
    tiles=native.loads(original[TILES])
    saved_idx=idx.copy()
    saved_tiles=tiles[:]
    ck(len(old_ids)==35 and set(OVER)<=old_ids and not set(ADD)&(set(idx)|old_ids),"occupied or missing authenticated identity")
    ck(all(not set(ADD)&{x[0],x[3]} for x in native.loads(original["Data/map_connections.dat"])),
       "unguarded continuous map connection to a new reserved map")
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    assets=original.copy()
    appended={}
    proof={}
    order=max(z.attrs["@order"] for z in idx.values())
    for mid in sorted(ALL):
        slug=(ADD.get(mid) or OVER[mid])[0]
        reg=registry["galar:swsh:"+slug]
        ck((reg["id"],reg["owner"],reg["state"])==(mid,"galar","reserved"),"changed MapID authority")
        packrow=a["maps"][str(mid)]
        from_mid=north/str(mid)
        body=load_checked(from_mid,"map.rxdata",packrow["map"])
        role=load_checked(from_mid,"role.rxdata",packrow["role"])
        m=native.loads(body)
        tr=native.loads(role)[1]
        old=native.loads(original[path(mid)]) if mid in OVER else None
        key=packrow["atlas_name"]
        ck(re.fullmatch(r"QA_Galar[A-Za-z0-9_-]+",key) and tr.attrs["@tileset_name"]==key.encode() and
           tr.attrs["@id"]==m.attrs["@tileset_id"]==1,"wrong role provenance")
        atlas=load_checked(from_mid,key+".png",packrow["atlas"])
        rel="Graphics/Tilesets/"+key+".png"
        found=[i for i,x in enumerate(tiles) if x and x.attrs["@tileset_name"]==key.encode()]
        eventset=m.attrs["@events"]
        ck(sorted(eventset)==packrow["event_ids"] and not m.attrs["@encounter_list"],"unexpected events or source wild tables")
        if old:
            baseline=old.attrs["@events"]
            extra=OVER[mid][1]
            ck(extra not in baseline and set(eventset)-set(baseline)=={extra} and
               all(baseline[k]==v for k,v in eventset.items() if k!=extra),"new map would overwrite an earlier story Action")
            ck((m.attrs["@width"],m.attrs["@height"])==(old.attrs["@width"],old.attrs["@height"]),
               "authored geometry grew outside original frame")
            if mid==7055:
                ck(m.attrs["@data"]==old.attrs["@data"] and found==[old.attrs["@tileset_id"]],
                   "Hills overlay changed prior tiles")
            old.attrs["@data"]=m.attrs["@data"]
            old.attrs["@events"]={**baseline,extra:eventset[extra]}
            m=old
        if found:
            ck(len(found)==1 and rel in original and original[rel]==atlas,"atlas role aliases incorrect stock bytes")
            n=found[0]
            tr.attrs["@id"]=n
            ck(tr==tiles[n],"attempt to override previously certified role")
        else:
            ck(rel not in assets,"atlas file already occupied")
            n=len(tiles);tr.attrs["@id"]=n;tiles.append(tr)
            assets[rel]=atlas
            appended[str(mid)]=n
        m.attrs["@tileset_id"]=n
        result=native.serialize(m,extra_classes=pages.RULES)
        for event,eo in native.loads(result).attrs["@events"].items():
            possible=[target for owner,eid,target in records.values() if owner==mid and event==eid]
            if possible:
                ck(len(possible)==1 and gate_dest(eo.attrs)==[0,*possible[0],0],"rekey altered a prior held warp")
        if mid in ADD:
            order+=1
            idx[mid]=native.obj("RPG::MapInfo",name=ADD[mid][1].encode(),parent_id=0,order=order,
                                expanded=False,scroll_x=0,scroll_y=0)
        assets[path(mid)]=result
        proof[str(mid)]={"old":sha(original[path(mid)]) if old else None,"cohort_body":sha(body),
                           "bound":sha(result),"tileset_slot":n,"exact_events":sorted(m.attrs["@events"])}
    assets[INDEX]=native.serialize(idx);assets[TILES]=native.serialize(tiles)
    ck({k:v for k,v in native.loads(assets[INDEX]).items() if k not in ADD}==saved_idx and
       native.loads(assets[TILES])[:len(saved_tiles)]==saved_tiles,"protected catalog rows changed")
    changed={p for p,v in original.items() if assets[p]!=v}
    ck(changed=={INDEX,TILES,*map(path,OVER)} and {num(p) for p in assets if num(p) is not None}==old_ids|set(ADD),
       "only exact sealed overlays may change earlier files")
    # Preserve frozen previous scripts byte-for-byte. A moved source hash cannot silently
    # adopt old runtime authority: 7042 south and 7055 north are declared stale for later host rekey.
    held_proof={k:{"origin":m,"event":e,"destination":d,"origin_body":sha(assets[path(m)]),
                  "destination_body":sha(assets[path(d[0])])} for k,(m,e,d) in records.items()}
    out.mkdir()
    for p,raw in assets.items():
        dst=out/p;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
    receipt={"maps":39,"unchanged_inherited_maps":33,"targeted_overlays":sorted(OVER),"added_maps":sorted(ADD),
        "root_source":sha(base_proof),"wild_source":sha(wild_proof),"roles":proof,"new_slots":appended,"held_rekeys":held_proof,
        "prior_runtime_pins_need_rekey":[7042,7055],"blocked_viaduct_maps":a["blocked_viaduct_maps"],
        "launch_permitted":False,"active_bindings":False,"native":False,"installer":False,
        "files":{p:sha(b) for p,b in sorted(assets.items())}}
    (out/"receipt.json").write_bytes(pack(receipt))
    print("MAPID_GALAR_G05_35_PLUS_4_WILD_SOURCE_WORLD_OK maps=39 prior_unchanged=33 exact_overlays=2 new_ids=4 held_transfers=12 viaducts_closed=3 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
