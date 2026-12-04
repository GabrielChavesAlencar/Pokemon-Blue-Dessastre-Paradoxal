"""Adapt the exact SR04 Sinnoh event overlay to Gate B palette indices in scratch."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

from sinnoh_physical_prologue_crosswalk import loads,need
from sinnoh_physical_prologue_terrain import run
from sinnoh_lab_authored_stage import serialize
from build_johto_events import EVENT_CLASSES

HEAD="refs/heads/qa/mapid-sinnoh-integrated-palette-bridge"
MARKER="MAPID_SINNOH_IB02_PROJECTED_BYTES_OK"
IDS=(3000,3001,3002,3003,3005,3009)
CONTROL=(3004,)
MAPINFO="Data/MapInfos.rxdata"
TILESETS="Data/Tilesets.rxdata"
IB_MARKER="MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK"


def hash_(raw):
    return hashlib.sha256(raw).hexdigest()


def rel(mid):
    return f"Data/Map{mid}.rxdata"


def exact(raw,digest,name):
    need(type(raw) is bytes and hash_(raw)==digest,"unverified bytes: "+name)
    return loads(raw)


def same_except(before,after,key,message):
    need(before.name==after.name and set(before.attrs)==set(after.attrs) and
         all(before.attrs[k]==after.attrs[k] for k in before.attrs if k!=key),message)


def palette(pal,idx):
    need(type(idx) is int and 0<idx<len(pal) and pal[idx].name=="RPG::Tileset"
         and pal[idx].attrs["@id"]==idx,"invalid RPG::Tileset slot")
    return pal[idx]


def verify_projection(source, fingerprint, ib):
    need(ib["marker"]==IB_MARKER and ib["maps_indexed"]==990 and ib["hoenn"]==211 and ib["sinnoh"]==144 and
         ib["stock_unchanged"]==207 and ib["unmounted"]==[] and len(ib["sinnoh_palette_slots"])>0,
         "not the authenticated full Gate B report")
    stages=ib["staged_sha256"]
    mapping={int(k):v for k,v in ib["sinnoh_palette_slots"].items()}
    need(all(type(v) is int and k>0 and v>0 and k!=v for k,v in mapping.items()) and
         len(set(mapping.values()))==len(mapping),"ambiguous integrated Sinnoh allocation")
    base_infos=exact(source[MAPINFO],fingerprint[MAPINFO],MAPINFO)
    base_pal=exact(source[TILESETS],fingerprint[TILESETS],TILESETS)
    checked={}
    for mid in (*IDS,*CONTROL):
        raw=source[rel(mid)]
        m=exact(raw,fingerprint[rel(mid)],rel(mid))
        original=m.attrs["@tileset_id"]
        dest=mapping[original]
        source_row=palette(base_pal,original)
        row=deepcopy(source_row)
        row.attrs["@id"]=dest
        m.attrs["@tileset_id"]=dest
        packed=serialize(m)
        need(hash_(packed)==stages[rel(mid)] and packed!=raw,
             f"{rel(mid)} does not reproduce exact published IB02 bytes from remap")
        need(base_infos[mid].name=="RPG::MapInfo",f"{mid} missing owned MapInfo")
        checked[mid]=(m,row,base_infos[mid],packed)
    return checked


def graft_events(name,prior,world,template):
    original_events=world.attrs["@events"]
    need(bool(template.attrs["@events"]),f"{name}: approved overlay is empty")
    needed={e.attrs["@name"] for e in template.attrs["@events"].values()}
    occupied={e.attrs["@name"] for e in original_events.values()}
    xy={(e.attrs["@x"],e.attrs["@y"]) for e in original_events.values()}
    need(not needed&occupied and len(needed)==len(template.attrs["@events"]),
         f"{name}: event name already used")
    need(serialize(world,EVENT_CLASSES)==prior,f"{name}: original integrated map bytes are not reversibly serialized")
    additions=[]
    for old_id,row in sorted(template.attrs["@events"].items()):
        event=deepcopy(row)
        pos=(event.attrs["@x"],event.attrs["@y"])
        need(pos not in xy and row.attrs["@id"]==old_id,f"{name}: event cell overlaps current runtime owner")
        xy.add(pos)
        new_id=old_id
        if new_id in world.attrs["@events"]:
            new_id=max(world.attrs["@events"])+1
        need(type(new_id) is int and 0<new_id<=9999,f"{name}: refused unreviewed event id")
        event.attrs["@id"]=new_id
        world.attrs["@events"][new_id]=event
        additions.append(new_id)
    raw=serialize(world,EVENT_CLASSES)
    restored=loads(raw)
    for new_id in additions:
        del restored.attrs["@events"][new_id]
    need(serialize(restored,EVENT_CLASSES)==prior,
         f"{name}: removed only added events but original bytes differ")

    return raw


def integrated_overlay(source, fingerprint, ib, integrated, current_hashes, candidate, candidate_hashes):
    """Return only exact affected map paths; caller owns graphs, sprites and boot.

    All supplied bytes and expected SHA-256 live in read-only scratch/receipts.
    Verify ctrl tables against independent current hashes supplied by the
    actual staged verifier, and compare Sinnoh's indices/palettes to SR04.
    Never return or rewrite MapInfos, Tilesets, Map3004 or other regions.
    """
    checked=verify_projection(source,fingerprint,ib)
    need({rel(i) for i in IDS}==set(candidate)==set(candidate_hashes),"candidate map scope changed")
    actual_infos=exact(integrated[MAPINFO],current_hashes[MAPINFO],MAPINFO)
    actual_pal=exact(integrated[TILESETS],current_hashes[TILESETS],TILESETS)
    out={}
    for mid,(reference,projected_row,source_info,official_ib02) in checked.items():
        name=rel(mid)
        prior=integrated[name]
        world=exact(prior,current_hashes[name],name)
        # The integrated slots may shift again in a later guarded build.
        # Honor the actual world's slot, but prove its complete palette payload.
        slot=world.attrs["@tileset_id"]
        same_except(projected_row,palette(actual_pal,slot),"@id",f"{name}: current palette table or graphic names changed")
        same_except(source_info,actual_infos[mid],"@order",f"{name}: owner title or hierarchy changed")
        for table in ("@passages","@priorities","@terrain_tags"):
            need(projected_row.attrs[table]==actual_pal[slot].attrs[table],f"{name}: {table} changed")
        original_events=world.attrs["@events"]
        need(type(original_events) is dict,"existing events are not defined")
        # Confirm the exact full non-event, non-slot geometry against an actual
        # historical integrated resource, not inert names or a mock world.
        copy=deepcopy(world)
        copy.attrs["@events"]={}
        copy.attrs["@tileset_id"]=reference.attrs["@tileset_id"]
        need(serialize(copy)==official_ib02,f"{name}: cells or non-event geometry differ from IB02")
        actual_row=palette(actual_pal,slot)
        attrs=actual_row.attrs
        assets=[("Tilesets",attrs["@tileset_name"]),*(("Autotiles",n) for n in attrs["@autotile_names"])]
        for kind,graphic in assets:
            if graphic:
                art=f"Graphics/{kind}/{graphic.decode('ascii')}.png"
                digest=ib["staged_sha256"][art]
                need(current_hashes[art]==digest and hash_(integrated[art])==digest,
                     f"{name}: installed palette/auto PNG drift")
        if mid in CONTROL:
            continue
        template=exact(candidate[name],candidate_hashes[name],f"detached candidate {name}")
        same_except(loads(source[name]),template,"@events",f"{name}: detached overlay from wrong terrain")
        out[name]=graft_events(name,prior,world,template)
    need(out.keys()=={rel(i) for i in IDS},"output restricted to exact allowed maps")
    return out


def reproduction(stage, artifact_dir, terrain, auth):
    ib=json.loads((artifact_dir/"blue-mapid-ib02.json").read_bytes())
    fingerprint=auth["geometry_fingerprints"]
    src={p:(stage/p).read_bytes() for p in fingerprint}
    verified=verify_projection(src,fingerprint,ib)
    from sinnoh_physical_prologue_combined import build
    reproduced,overlays,_=build(stage,artifact_dir,terrain,auth)
    certified=json.loads((artifact_dir/"sinnoh-physical-combined-only.json").read_bytes())
    need(json.loads(json.dumps(reproduced))==certified,"candidate combined overlay changed")
    event_count=0
    for mid in IDS:
        world,_,__,prior=verified[mid]
        template=exact(overlays[rel(mid)],certified["overlay_hashes"][str(mid)],rel(mid))
        grafted=loads(graft_events(rel(mid),prior,world,template))
        need(grafted.attrs["@tileset_id"]==world.attrs["@tileset_id"],"graft changed integrated palette slot")
        event_count+=len(grafted.attrs["@events"])
    need(event_count==16,"graft lost physical prologue events")
    summary={"marker":MARKER,"source":"exact official SR04 bytes","historical_IB02_map_sha_identical":True,
             "projected_map_count":len(verified),"grafted_events_on_reproduced_IB02_map_bytes":event_count,
             "runtime_ctrl_tables_read_in_this_job":False,
             "installed_bundle_created":False,"checked":{
                mid:{"standalone_slot":loads(src[rel(mid)]).attrs["@tileset_id"],
                     "integrated_slot":world.attrs["@tileset_id"],"integrated_sha256":hash_(raw)}
                for mid,(world,row,info,raw) in verified.items()}}
    with (artifact_dir.parent/"sinnoh-integrated-palette-projection.json").open("x",encoding="utf8") as f:
        json.dump(summary,f,indent=2,sort_keys=True);f.write("\n")
    print(MARKER,"maps=7 hashes_exact=7 grafted_events=16 restored_map_bytes=6 installed_tables_read=0 installed=0")
    for mid,row in sorted(summary["checked"].items()):
        print(mid,row["standalone_slot"],"->",row["integrated_slot"])


if __name__=="__main__":
    run(Path(sys.argv[1]),expected_ref=HEAD,after_audit=reproduction)
