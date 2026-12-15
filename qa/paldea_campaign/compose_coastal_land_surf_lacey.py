"""Rebase the signed Coastal prairie onto the signed Lacey and Surf map, QA only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from build_johto_events import EVENT_CLASSES
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import RubyData, loads, serialize, table
from stage_approved_coastal_habitats import unpack_table

FILES = {
    "land": (16903552615,"bf1528cbff1d875bae426dafc45c84acf08a94c85eeb8690a2ae968461a91b83"),
    "surf": (16919428462,"2988dc25454ad1ddf1f537dd1c53a9956f1b80380ca1be54d7f8a145d2ecab07"),
    "duel": (16920032970,"78ef27b8826511ec95ffe6fa0b0a010b5ee3260e78f5391e5c6f0405e5c6331e"),
}
MAP="Data/Map8083.rxdata"
TILES="Data/Tilesets.rxdata"
PLAN="Data/blue-paldea-habitat/Coastal8083.json"
DUEL="d03fcc847ede53388d3c53e792d7874b948157daecff047857a2c1544d6f5e15"
SURF_TILES="c6322fa6df6a821f0c4d2204fabf0f88c8838b8a248f783503f952aae7652ab9"
RESERVED={(21,39),(10,16),(21,38),(10,15),(14,16),(14,17),(14,18),(14,19),
          (14,20),(14,21),(11,23),(11,20),(12,20)}
F=("@passages","@priorities","@terrain_tags")


def demand(value, message):
    if not value:
        raise ValueError(message)


def secure_zip(folder, role):
    id_, digest = FILES[role]
    p = folder / f"{id_}.zip"
    demand(sha256(p.read_bytes()).hexdigest()==digest, "Archive changed: "+role)
    return ZipFile(p)


def named(z, path):
    rows=[item for item in z.infolist() if not item.is_dir() and
          (item.filename==path or item.filename.endswith("/"+path))]
    demand(len(rows)==1, "Expected exactly one "+path)
    return z.read(rows[0])


def stage(folder, out):
    demand(not out.exists() and not out.resolve().is_relative_to(folder.resolve()),
           "QA outputs must be fresh and separate")
    with secure_zip(folder,"land") as z:
        old_map=named(z,MAP)
        old_tiles=loads(named(z,TILES))
        plan=json.loads(named(z,PLAN))
    with secure_zip(folder,"surf") as z:
        palette=named(z,TILES)
    with secure_zip(folder,"duel") as z:
        latest=named(z,MAP)
    demand(sha256(latest).hexdigest()==DUEL and sha256(palette).hexdigest()==SURF_TILES,
           "Signed current owners changed")
    demand(plan["format"]==1 and len(plan["maps"])==1,"Old encounter plan scope changed")
    data=plan["maps"][0]
    map_id=data["map_id"]
    demand(map_id==8083 and data["map_sha256"]==sha256(old_map).hexdigest(),"Older signed habitat does not match")
    m,(w,h),cells=read_cells(latest)
    old,(ow,oh),old_cells=read_cells(old_map)
    demand((w,h)==(ow,oh) and data["shape"]==[w,h],"Native dimensions changed")
    tiles=loads(palette)
    slot=m.attrs["@tileset_id"]
    earlier=old_tiles[old.attrs["@tileset_id"]]
    active=tiles[slot]
    demand(active.attrs["@id"]==slot and earlier.attrs["@tileset_name"]==active.attrs["@tileset_name"]==
           b"PaldeaApprovedGeometry8083","Local palette ownership mismatch")
    orig=[unpack_table(active.attrs[key]) for key in F]
    prev=[unpack_table(earlier.attrs[key]) for key in F]
    demand(all(len(r)==388 for r in orig) and all(len(r)==387 for r in prev) and
           orig[0][:386]==prev[0][:386] and orig[1][:386]==prev[1][:386] and orig[2][:386]==prev[2][:386] and
           tuple(r[387] for r in orig)==(15,0,7) and tuple(r[386] for r in orig)==(15,0,0),
           "Retained Surf water or reserved dry metadata differ")
    demand(tuple(r[386] for r in prev)==(0,0,241),"Old habitat exact terrain tag differs")
    water={i for i in range(w*h) if cells[i]==387}
    demand(len(water)==339,"Surf cell count changed")
    events={(v.attrs["@x"],v.attrs["@y"]) for v in m.attrs["@events"].values()}
    safe={tuple(p) for p in data["reserved"]}|RESERVED|events
    safe|={(x+dx,y+dy) for x,y in events for dx,dy in [(0,1),(0,-1),(1,0),(-1,0)]
           if 0<=x+dx<w and 0<=y+dy<h}
    dry=set()
    for area in data["habitats"]:
        demand(area["method"]=="land","Old habitat mistakenly included Surf")
        before=[tuple(p) for p in area["cells"]]
        demand(all(old_cells[y*w+x]==386 for x,y in before),"Old cell wasn't in authored original subset")
        selected=[(x,y) for x,y in before if (x,y) not in safe]
        demand(bool(selected) and all(cells[y*w+x]==385 for x,y in selected),
               "Signed dry habitat conflicts with Surf or a changed floor")
        area["cells"]=selected
        dry.update(selected)
    demand(len(dry)>=15,"Combined safe scope unexpectedly shrank")
    ids={y*w+x for x,y in dry}
    demand(not ids&water,"Water conflict")
    values=list(cells)
    for i in ids:
        values[i]=386
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(values))+
                             struct.pack(f"<{len(values)}H",*values))
    for key,arr,p0 in zip(F,orig,prev):
        arr[386]=p0[386]
        active.attrs[key]=table(arr)
    after=serialize(m,EVENT_CLASSES)
    merged=serialize(tiles)
    check,_,new_cells=read_cells(after)
    original,_,_=read_cells(latest)
    demand(check==m and check.attrs["@events"]==original.attrs["@events"] and
           {i for i,v in enumerate(cells) if v!=new_cells[i]}==ids and
           all(new_cells[i]==387 for i in water),"Merge changed event or unrelated cell")
    reloaded=loads(merged)
    before=loads(palette)
    demand(reloaded==tiles and len(reloaded)==len(before) and
           all(a==b for i,(a,b) in enumerate(zip(reloaded,before)) if i!=slot),
           "A foreign native record changed")
    data["map_sha256"]=sha256(after).hexdigest()
    data["reserved"]=sorted(safe)
    out.mkdir(parents=True)
    (out/"qa_Map8083.rxdata").write_bytes(after)
    (out/"qa_Tilesets_preview.rxdata").write_bytes(merged)
    (out/"Coastal8083.json").write_text(json.dumps(plan,indent=2)+"\n")
    result={"qa_only":True,"native":False,"launcher":False,"mapid":map_id,"safe_dry":len(dry),
            "water_retained":len(water),"events_preserved":len(events),"tileset_owned_slot":slot,
            "map_preimage_sha256":DUEL,"tiles_preimage_sha256":SURF_TILES,
            "map_sha256":sha256(after).hexdigest(),"preview_tiles_sha256":sha256(merged).hexdigest()}
    (out/"proof.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PALDEA_COASTAL_LAND_SURF_LACEY_STATIC_OK",result)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    stage(a.inputs,a.out)
