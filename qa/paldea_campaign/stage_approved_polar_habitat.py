"""Materialize verified Polar Mountain snowfield encounters without editing geography."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_blueberry import SITES
from mount_approved_cabo_poco_path import ROOT, loads, pack, serialize, table
from mount_approved_gym_towns import crop, reviewed
from paldea_open_world_encounters import assemble_map
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child, require
from stage_approved_savanna_habitat import decode, EDITIONS, DAYPARTS
from stage_approved_canyon_habitat import digest, PIN_NATIVE_COASTAL, PIN_TILES, PIN_SAVANNA_BAKED

MID=8085
MAP="Data/Map8085.rxdata"
TILES="Data/Tilesets.rxdata"
ART="Graphics/Tilesets/PaldeaApprovedGeometry8085.png"
PLAN="Data/blue-paldea-habitat/Polar8085.json"
RUNTIME="Data/blue-paldea-habitat/Runtime.rb"
PROOF="blueberry-polar-habitat-source.json"
PIN_ART="4cadc9e3ab50ec2eccc27db8fa2e4a1f20ab8134baa29535ca111e7631553da4"
PIN_CANYON_BAKED="08b14d6842bdee6c19eb000391430a916ac318517c838cedb2bfc1bba41bfbff"
PIN_LACEY_RECEIPT="4255f2b50ec63be15e3344eeb919c6a46340845c7fb3fcec35fdebe67ae6abea"
ACTIVE={(x,y) for y in range(50,53) for x in range(39,42)}
ANCHORS={(38,49),(43,53)}
REFERENCES=(
    "https://bulbapedia.bulbagarden.net/wiki/Polar_Biome#Mountain",
    "https://archives.bulbagarden.net/wiki/File:Unova_Polar_Biome_Map_Mountain.png",
    "https://pokeidb.com/location/polar-biome",
    "https://nintendowire.com/guides/pokemon-scarlet-and-violet/where-to-find-all-of-the-regional-form-pokemon-in-the-indigo-disk/",
)
EXCLUSIVE={"scarlet":"VULPIX_1","violet":"SANDSHREW_1"}
SHARED=((7,"PORYGON"),(25,"SNUBBULL"),(6,"GRANBULL"),(3,"SMEARGLE"),(4,"BELDUM"),(1,"METANG"),
        (30,"SNOVER"),(12,"ABOMASNOW"),(30,"MINCCINO"),(3,"CINCCINO"),(25,"DEERLING_3"),
        (9,"SAWSBUCK_3"),(30,"CUBCHOO"),(12,"BEARTIC"))
def tables(ed):
    return [(weight,mon,62,71) for weight,mon in ((50,EXCLUSIVE[ed]),*SHARED)]

def stage(base,archive,contract,savanna,canyon,out):
    roots=[p.resolve(strict=True) for p in (base,archive,contract,savanna,canyon)]
    base,archive,contract,savanna,canyon=roots
    require(not out.exists() and not any(out.resolve().is_relative_to(p) for p in roots),
            "Isolated Polar QA output required")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([key for key,v in owners.items() if v["id"]==MID]==["paldea:sv:polar_biome"],
            "Unverified Polar MapID owner")
    spec,=(row for row in SITES if row[0]==MID)
    step,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],spec[3])
    index_pic=step.convert("RGB")
    preimage=child(base,MAP).read_bytes()
    image=child(base,ART).read_bytes()
    native_tiles=child(base,TILES).read_bytes()
    require(meta["sha256"]==PIN_ART and digest(native_tiles)==PIN_TILES and
            digest(child(base,"Data/Map8083.rxdata").read_bytes())==PIN_NATIVE_COASTAL and
            digest(child(base,"blueberry-physical-lacey-duel-source.json").read_bytes())==PIN_LACEY_RECEIPT,
            "Protected native preimage/signed art changed")
    raw,(w,h),cells=read_cells(preimage)
    slot=raw.attrs["@tileset_id"]
    floor=reviewed(index_pic,spec[4])
    dark={(i%w,i//w) for i,value in enumerate(cells[:w*h]) if value==385}
    require((w,h)==(63,63) and len(floor)==25 and floor==dark and len(ACTIVE)==9 and
            ACTIVE<=floor and ANCHORS<=floor-ACTIVE and not raw.attrs["@events"] and not any(cells[w*h:]) and
            preimage==pack({"width":w,"height":h},slot,[cells[:w*h],[0]*(w*h),[0]*(w*h)]),
            "Mounted snowfield/elevation or its source floor changed")
    require(all(all(r-g==-23 and g-b==-9 for r,g,b in samples(index_pic,p)) for p in ACTIVE),
            "Snowfield mask includes a painted ice edge, ledge, road or other terrain")
    protected=floor-ACTIVE
    require(len(protected)==16 and all(min(abs(x-i)+abs(y-j) for i,j in ANCHORS)>=2 for x,y in ACTIVE),
            "Snowfield encounters extend to a travel anchor")

    common=loads(native_tiles)
    edit=deepcopy(common)
    s_keys=("@passages","@priorities","@terrain_tags")
    tag=241
    row=edit[slot]
    require(row.attrs["@id"]==slot and row.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8085" and
            all(not t or tag not in decode(t.attrs["@terrain_tags"]) for t in common),
            "Polar geometry record or shared habitat terrain tag changed")
    p,q,t=(decode(row.attrs[k]) for k in s_keys)
    require(len(p)==len(q)==len(t)==386,"Unexpected Polar native tile palette")
    for attr,vals in zip(s_keys,(p+[0],q+[0],t+[tag])):
        row.attrs[attr]=table(vals)
    mask=["".join("W" if (x,y) in ACTIVE else "." for x in range(w)) for y in range(h)]
    built,seen=assemble_map(preimage,map_id=MID,expected_sha256=digest(preimage),mask=mask,reserved=protected,
        dry_floor=385,wilderness=386,passages=p+[0],priorities=q+[0],terrain_tags=t+[tag],
        land_tag=tag,tileset_png=image)
    new,(rw,rh),after=read_cells(built)
    require((rw,rh)==(w,h) and set(seen)==ACTIVE and
            {i for i,(a,b) in enumerate(zip(cells,after)) if a!=b}=={y*w+x for x,y in ACTIVE} and
            all(new.attrs[k]==v for k,v in raw.attrs.items() if k!="@data"),
            "Polar overlay changed protected floor or events")
    require(len(edit)==len(common) and [i for i,(a,b) in enumerate(zip(edit,common)) if a!=b]==[slot],
            "Polar changed the shared Tilesets array or its other regions")
    t_bytes=serialize(edit)
    require(loads(t_bytes)==edit,"Polar edited palette did not round-trip")

    # Prove all three exact patches compose on the same base without enabling travel or overriding Lacey.
    compose=deepcopy(common)
    positions={}
    plan_rows=[]
    for mid,pack_root,body_pin,name in ((8082,savanna,PIN_SAVANNA_BAKED,"Savanna8082"),
                                       (8084,canyon,PIN_CANYON_BAKED,"Canyon8084")):
        src=child(pack_root,f"Data/Map{mid}.rxdata").read_bytes()
        require(digest(src)==body_pin,"Prior biomes changed before compose smoke proof")
        prior_table=loads(child(pack_root,TILES).read_bytes())
        prior_map,_,_=read_cells(src)
        owner=prior_map.attrs["@tileset_id"]
        require(owner!=slot and owner not in positions.values() and len(prior_table)==len(common) and
                [i for i,(a,b) in enumerate(zip(prior_table,common)) if a!=b]==[owner] and
                decode(prior_table[owner].attrs["@terrain_tags"])[386]==tag,
                "Sibling habitat is not an isolated shared-raised tile edit")
        doc=json.loads(child(pack_root,f"Data/blue-paldea-habitat/{name}.json").read_bytes())
        require(doc["format"]==1 and len(doc["maps"])==1 and doc["maps"][0]["map_id"]==mid and
                doc["maps"][0]["map_sha256"]==body_pin,"Unexpected sibling runtime plan")
        plan_rows+=doc["maps"]
        compose[owner]=prior_table[owner]
        positions[mid]=owner
    compose[slot]=row
    require(loads(serialize(compose))==compose and
            [i for i,(a,b) in enumerate(zip(compose,common)) if a!=b]==sorted([slot,*positions.values()]),
            "Three-biome composition altered another tileset slot")
    local={"map_id":MID,"shape":[w,h],"map_sha256":digest(built),"reserved":sorted(protected),
           "habitats":[{"method":"land","step_chance":17,"cells":seen,
                        "pools":{ed:{pd:tables(ed) for pd in DAYPARTS} for ed in EDITIONS}}]}
    runtime=child(contract,"paldea_habitat_runtime.rb").read_bytes()
    artefacts={MAP:built,TILES:t_bytes,
               PLAN:(json.dumps({"format":1,"maps":[local]},indent=2)+"\n").encode(),
               RUNTIME:runtime,"preimage/Data/Map8085.rxdata":preimage,
               "preimage/Graphics/Tilesets/PaldeaApprovedGeometry8085.png":image}
    contract={"status":"qa_delta_only","map_id":MID,"signed_art_sha256":PIN_ART,"shared_terrain":tag,
              "tile":386,"slot":slot,"unchanged_tileset_record_count":len(common),"signed_floor":len(floor),
              "active_snowfield":len(seen),"protected":sorted(protected),"selected":sorted(ACTIVE),
              "source":REFERENCES,"evidence":"southern mountain ordinary dry snowfield, not cave/water/ice/Polar Plaza",
              "edition_exclusives":EXCLUSIVE,"species_per_edition":len(SHARED)+1,"all_biome_spawns":False,
              "compose_smoke":{"slots":positions,"maps":[d["map_id"] for d in plan_rows]+[MID],
                               "coastal_lacey_unchanged_and_sealed":True},
              "preimage":{MAP:digest(preimage),TILES:PIN_TILES,ART:digest(image)},
              "ice":False,"caves":False,"stairs":False,"trials":False,"canyon_transition":False,
              "boot":False,"gameplay":False,"files":{p:digest(b) for p,b in artefacts.items()}}
    artefacts[PROOF]=(json.dumps(contract,indent=2)+"\n").encode()
    for name,content in artefacts.items():
        path=out/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(content)

    # Validate the three real plans together against the real map bytes in a separate fixture root.
    joint=out.parent/(out.name+"-compose-check")
    require(not joint.exists(),"Fresh compose fixture root required")
    (joint/"Data/blue-paldea-habitat").mkdir(parents=True)
    (joint/"Data/blue-paldea-habitat/Terarium3.json").write_text(json.dumps({"format":1,"maps":plan_rows+[local]}))
    (joint/RUNTIME).write_bytes(runtime)
    (joint/MAP).write_bytes(built)
    (joint/TILES).write_bytes(serialize(compose))
    for mid,p in ((8082,savanna),(8084,canyon)):
        name=f"Data/Map{mid}.rxdata"
        (joint/name).write_bytes(child(p,name).read_bytes())
    print("PALDEA_BB_POLAR_SNOWFIELD_ENCOUNTERS_STATIC_OK",MID,len(floor),len(seen),len(protected),
          len(SHARED)+1,"scarlet_vulpix_violet_sandshrew","all_three_slots_safe_no_new_travel")

if __name__=="__main__":
    c=argparse.ArgumentParser(description=__doc__)
    for p in ("base","archive","contract","savanna","canyon","out"): c.add_argument("--"+p,type=Path,required=True)
    a=c.parse_args()
    stage(a.base,a.archive,a.contract,a.savanna,a.canyon,a.out)
