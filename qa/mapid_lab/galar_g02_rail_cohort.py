"""Build the railway cohort under runner scratch, never an installer tree."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_signed_rail_city as city
import galar_g02_rail_native_pack as rail
import galar_g02_sonia_native_pages as pages
import galar_g02_wedgehurst_lab_stage as lab
from galar_g02_first_rail_public_pair import bound_role
from galar_g02_six_map_bundle import check_cell

PEERS=("wedgehurst_hall","wild_hall","meetup")

def hexsum(raw):return sha256(raw).hexdigest()
def raw(p):
    lab.need(p.is_file() and not p.is_symlink(),"missing railway cohort file "+str(p.name))
    return p.read_bytes()

def stage(opening,baseline,rooms,meadow,rail_scratch,out):
    runner=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and
      out.parent.resolve()==runner and not out.resolve().is_relative_to(lab.gon.ROOT),
      "new hosted scratch only")
    root=opening/"windows-layout"
    source_meta_bytes=raw(opening/"opening_manifest_candidate.json")
    source_meta=json.loads(source_meta_bytes)
    prior=json.loads(raw(opening/"receipt.json"))
    proof=json.loads(raw(rail_scratch/"receipt.json"))
    leon=json.loads(raw(rail_scratch/"station-leon-late-page-receipt.json"))
    bound_json=raw(rail_scratch/"rebased-wedgehurst-with-leon-page.json")
    bound=json.loads(bound_json)
    town=raw(rail_scratch/"city-with-leon-page.candidate.rxdata")
    lab.need(hexsum(source_meta_bytes)==prior["manifest_candidate_sha256"]==proof["opening_manifest_sha256"] and
      not (prior["native"] or prior["installer"] or proof["active_load"] or leon["mounted"]) and
      not proof["world_indices_changed"] and proof["wild_hall_production_id"] is None and
      proof["map_sha256"]["city"]==leon["source_map_sha256"] and
      hexsum(town)==leon["candidate_map_sha256"]==bound["maps"]["town"]["sha256"] and
      city.rebind_wedge_pin(bound)==leon["readiness_digest"]==bound["chapter_readiness_digest"],
      "opening, railway and late page not on the same signed revision")
    old_catalog={}
    for key in ("Tilesets.rxdata","MapInfos.rxdata","map_connections.dat"):
        rel="Data/"+key
        body=raw(root/rel)
        lab.need(hexsum(body)==source_meta["files"][rel],"stale opening world data "+rel)
        old_catalog[key]=lab.gon.loads(body)
    names=deepcopy(old_catalog["MapInfos.rxdata"])
    tiles=deepcopy(old_catalog["Tilesets.rxdata"])
    city.structural_id_guard(root,baseline,names)
    role_seed={
      "wedgehurst_hall":(rooms,"wedgehurst-role.rxdata","wedgehurst-atlas.png"),
      "wild_hall":(rooms,"wild_area-role.rxdata","wild_area-atlas.png"),
      "meetup":(meadow,"meetup-role.rxdata","meetup-atlas.png")}
    role_records={}
    cohort={"Data/Map7001.rxdata":town}
    maps={"city":{"id":7001,"size":list(city.SIZE["city"]),"sha256":hexsum(town)}}
    for role in PEERS:
        folder,role_name,png=role_seed[role]
        mid=rail.RAIL_IDS[role]
        frame=raw(rail_scratch/(role+".candidate.rxdata"))
        source=bound_role(folder,role_name)
        body=lab.gon.loads(frame)
        lab.need(hexsum(frame)==proof["map_sha256"][role] and body.name=="RPG::Map" and
          [body.attrs["@width"],body.attrs["@height"]]==list(city.SIZE[role]) and
          not body.attrs["@encounter_list"],"rail peer map not signed: "+role)
        for src,_,_,cap,stand,facing,_ in rail.RAIL_CONTACTS.values():
            if src==role:check_cell(frame,source,cap,stand,facing)
        slot=len(tiles)
        tileset=deepcopy(source)
        tileset.attrs["@id"]=slot
        body.attrs["@tileset_id"]=slot
        key="Graphics/Tilesets/"+tileset.attrs["@tileset_name"].decode("ascii")+".png"
        lab.need(key not in source_meta["files"] and key not in cohort and all(
          not v or v.attrs["@tileset_name"]!=tileset.attrs["@tileset_name"] for v in tiles),
          "rail atlas overlaps installed role")
        payload=lab.gon.serialize(body,extra_classes=pages.RULES)
        test=lab.gon.loads(payload)
        check_old=deepcopy(test)
        check_old.attrs["@tileset_id"]=lab.gon.loads(frame).attrs["@tileset_id"]
        lab.need(check_old==lab.gon.loads(frame) and test.attrs["@tileset_id"]==slot,
          "assigning the slot changed a map's structure or event")
        tiles.append(tileset)
        names[mid]=lab.gon.obj("RPG::MapInfo",name=("Galar QA "+role).encode(),parent_id=7001,
          order=max(obj.attrs["@order"] for obj in names.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        cohort["Data/Map%d.rxdata"%mid]=payload
        cohort[key]=raw(folder/png)
        role_records[role]={"id":mid,"tileset":slot,"atlas":key,"atlas_sha256":hexsum(cohort[key])}
        maps[role]={"id":mid,"size":list(city.SIZE[role]),"sha256":hexsum(payload)}
    cohort["Data/MapInfos.rxdata"]=lab.gon.serialize(names)
    cohort["Data/Tilesets.rxdata"]=lab.gon.serialize(tiles)
    before_names=old_catalog["MapInfos.rxdata"]
    before_tiles=old_catalog["Tilesets.rxdata"]
    lab.need(set(names)-set(before_names)=={rail.RAIL_IDS[r] for r in PEERS} and
      all(names[k]==v for k,v in before_names.items()) and tiles[:len(before_tiles)]==before_tiles and
      lab.gon.loads(cohort["Data/MapInfos.rxdata"])==names and lab.gon.loads(cohort["Data/Tilesets.rxdata"])==tiles,
      "rail append changed an existing catalog entry")
    lines=[[key,row["id"],*row["size"],row["sha256"]] for key,row in sorted(maps.items())]
    edges=[[key,event,src,dst,*xy,*stand,facing,reverse] for key,(src,dst,event,xy,stand,facing,reverse)
           in sorted(rail.RAIL_CONTACTS.items())]
    digest=hexsum(("galar:first-rail:v1\n"+"\n".join(",".join(map(str,e)) for e in lines+edges)).encode())
    manifest=deepcopy(source_meta)
    manifest["schema"]="blue-galar-opening-rail-scratch-v1"
    manifest["files"].update({k:hexsum(v) for k,v in cohort.items()})
    manifest["maps"]["7001"]=sorted(lab.gon.loads(town).attrs["@events"])
    for role in PEERS:
        mid=rail.RAIL_IDS[role]
        manifest["maps"][str(mid)]=sorted(lab.gon.loads(cohort["Data/Map%d.rxdata"%mid]).attrs["@events"])
    cohort["Runtime/opening-rail-manifest.candidate.json"]=city.packed(manifest)+b"\n"
    cohort["Runtime/wedgehurst-rail-manifest.candidate.json"]=bound_json
    cohort["Runtime/station-leon-late-page-receipt.json"]=raw(rail_scratch/"station-leon-late-page-receipt.json")
    receipt={"schema":"mapid-galar-g02-rail-combined-scratch-v1","maps":maps,"roles":role_records,
      "files":{k:hexsum(v) for k,v in sorted(cohort.items())},"journey_digest":digest,
      "existing_catalog_entries_unchanged":True,"source_map_connections_unchanged":True,
      "cold_start_native":False,"complete_original_transfer_audit":False,"mounted":False,"installer":False,
      "wild_hall_qa_only":7099,"wild_hall_production_id":None,"activation_permitted":False}
    out.mkdir()
    for name,payload in cohort.items():
        target=out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(payload)
    (out/"receipt.json").write_bytes(city.packed(receipt)+b"\n")
    print("MAPID_GALAR_G02_RAIL_COHORT_SCRATCH_OK catalog_append=3 guarded_actions=6 mounted=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
