"""Compose habitat map changes on one verified common MapID base.

Do not copy a foreign Tilesets or MapInfos snapshot over the current game.
The recipe must specify exact local preimages and the signed source/edited lane
files. This produces a new sparse QA candidate, never edits its input root.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import argparse

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import loads, serialize
from build_johto_events import EVENT_CLASSES
from stage_approved_coastal_habitats import unpack_table
from stage_approved_opening_art import child, require

MAP_INFOS="Data/MapInfos.rxdata"
TILES="Data/Tilesets.rxdata"

def read(base, name, pin):
    value=child(base,name).read_bytes()
    require(sha256(value).hexdigest()==pin,"Native input hash changed: "+name)
    return value

def non_slot(m):
    return {k:v for k,v in m.attrs.items() if k!="@tileset_id"}

def non_table(t):
    return {k:v for k,v in t.attrs.items() if k not in
            ("@id","@passages","@priorities","@terrain_tags")}

def preserve_records(old,new,ids):
    require(len(old)==len(new) and all(a==b for i,(a,b) in enumerate(zip(old,new)) if i not in ids),
            "A non-owned tileset changed")

def compose(base,inputs,recipe,out):
    base,inputs=(p.resolve(strict=True) for p in (base,inputs))
    require(not out.exists() and not out.resolve().is_relative_to(base) and
            not out.resolve().is_relative_to(inputs),"Expected fresh QA output")
    plan=json.loads(recipe.read_text(encoding="utf8"))
    require(plan["qa_only"] and plan["items"],"Expect reviewed isolated compose recipe")
    indexed=loads(read(base,MAP_INFOS,plan["base_index_sha256"]))
    old_tiles=loads(read(base,TILES,plan["base_tiles_sha256"]))
    current=deepcopy(old_tiles)
    wtag=plan["terrain_tag"]
    require(type(wtag) is int and 1<=wtag<=255 and
            all(not s or wtag not in unpack_table(s.attrs["@terrain_tags"]) for s in current),
            "Terrain tag collides with an existing map")
    ids=set()
    slots=set()
    outputs={}
    configs=[]
    selected={}
    for row in plan["items"]:
        mid=row["map_id"]
        require(type(mid) is int and 8000<=mid<=8999 and mid not in ids and mid in indexed,
                "Missing or duplicate Paldea MapID")
        ids.add(mid)
        map_path=f"Data/Map{mid}.rxdata"
        actual=read(base,map_path,row["base_map_sha256"])
        source=read(inputs,row["original_map_file"],row["original_map_sha256"])
        authored=read(inputs,row["edited_map_file"],row["edited_map_sha256"])
        m,ds,base_cells=read_cells(actual)
        owner,ds2,orig_cells=read_cells(source)
        q,ds3,chosen_cells=read_cells(authored)
        require(ds==ds2==ds3 and base_cells==orig_cells and non_slot(m)==non_slot(owner),
                "The current map is not the exact rebased original")
        slot=m.attrs["@tileset_id"]
        lane_slot=q.attrs["@tileset_id"]
        require(type(slot) is int and slot not in slots and owner.attrs["@tileset_id"]==lane_slot,
                "Unexpected native slots")
        slots.add(slot)
        old=read(inputs,row["original_tiles_file"],row["original_tiles_sha256"])
        new=read(inputs,row["edited_tiles_file"],row["edited_tiles_sha256"])
        old_lane=loads(old)
        new_lane=loads(new)
        preserve_records(old_lane,new_lane,[lane_slot,*row.get("other_verified_slots_in_lane",[])])
        seed,edited=old_lane[lane_slot],new_lane[lane_slot]
        owned=current[slot]
        name=f"PaldeaApprovedGeometry{mid}".encode()
        require(owned.attrs["@tileset_name"]==seed.attrs["@tileset_name"]==edited.attrs["@tileset_name"]==name and
                non_table(owned)==non_table(seed)==non_table(edited),"Unknown native habitat tileset owner")
        for key in ("@passages","@priorities","@terrain_tags"):
            before=unpack_table(seed.attrs[key])
            after=unpack_table(edited.attrs[key])
            actual_before=unpack_table(owned.attrs[key])
            require(before==actual_before and after==before+[wtag if key=="@terrain_tags" else 0] and
                    len(before)==386,"Unauthorized base tileset metadata changes")
        graphic="Graphics/Tilesets/"+name.decode()+".png"
        read(base,graphic,row["art_png_sha256"])
        a={k:v for k,v in m.attrs.items() if k not in ("@tileset_id","@data")}
        b={k:v for k,v in q.attrs.items() if k not in ("@tileset_id","@data")}
        require(a==b,"Lane tried altering story events or map metadata")
        p=read(inputs,row["habitat_plan_file"],row["habitat_plan_sha256"])
        plan_doc=json.loads(p)
        match,=[entry for entry in plan_doc["maps"] if entry["map_id"]==mid]
        require(plan_doc["format"]==1 and match["map_sha256"]==row["edited_map_sha256"] and
                tuple(match["shape"])==ds,"Region habitat plan has the wrong native signature")
        expect={tuple(pos) for item in match["habitats"] for pos in item["cells"]}
        w,h=ds
        changes=[i for i,(left,right) in enumerate(zip(chosen_cells,base_cells)) if left!=right]
        require(all(i<w*h and chosen_cells[i]==386 and base_cells[i] in (384,385) for i in changes) and
                {(i%w,i//w) for i in changes}==expect and not (set(map(tuple,match["reserved"]))&expect),
                "Habitat overlay altered non-owned floor cells")
        q.attrs["@tileset_id"]=slot
        patched=serialize(q,EVENT_CLASSES)
        require(read_cells(patched)[0]==q,"Map with new local palette did not round-trip")
        match["map_sha256"]=sha256(patched).hexdigest()
        configs.append(match)
        edited.attrs["@id"]=slot
        current[slot]=edited
        selected[mid]=slot
        outputs[map_path]=patched
    # Compare actual owner refs from all indexed native maps before changing
    # a slot. Do not assume a picture name alone makes a slot private.
    for mid in indexed:
        original=child(base,f"Data/Map{mid}.rxdata").read_bytes()
        owner=loads(original).attrs["@tileset_id"]
        require(owner not in slots or selected.get(mid)==owner,
                f"Another native map uses a selected Paldea tileset: {mid}")
    preserve_records(old_tiles,current,slots)
    outputs[TILES]=serialize(current)
    require(loads(outputs[TILES])==current,"Merged tileset table did not round-trip")
    runtime=Path(__file__).with_name("paldea_habitat_runtime.rb").read_bytes()
    outputs["Data/blue-paldea-habitat/Runtime.rb"]=runtime
    outputs["Data/blue-paldea-habitat/Plan.json"]=(json.dumps({"format":1,"maps":configs},indent=2)+"\n").encode()
    for rel,bin_data in outputs.items():
        path=out/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(bin_data)
    receipt={"qa_only":True,"installed":False,"native_test_started":False,"terrain_tag":wtag,
             "maps":sorted(ids),"base_map_infos_sha256":plan["base_index_sha256"],
             "files":{rel:sha256(bin_data).hexdigest() for rel,bin_data in outputs.items()}}
    (out/"paldea-habitats-compose-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    print("PALDEA_HABITATS_COMMON_BASE_STATIC_OK",len(ids),len(slots))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","inputs","recipe","out"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    compose(a.base,a.inputs,a.recipe,a.out)
