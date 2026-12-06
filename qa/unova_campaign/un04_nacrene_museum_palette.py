"""Identify candidate Kanto museum palettes in the fixed FRLG map metadata."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

from source_inventory import loads, require
from un03_kanto_palette_inventory import PREFIX, TILESET_TABLE_SHA, main as validate_archive
from un04_nacrene_castelia_preflight import prove as reserved_routes

MUSEUM=re.compile(r"\bmuseum\b",re.I)
PEWTER=re.compile(r"\bpewter\b",re.I)

def inspect(archive):
    refs=reserved_routes()["reserved_read_only"]
    require([refs[k] for k in ("nacrene","museum","gym2")]==[4035,4037,4036],"museum references changed")
    validate_archive(archive)

    def member(path,limit):
        raw=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+path],stderr=subprocess.PIPE,timeout=30)
        require(0<len(raw)<=limit,"missing or oversized source "+path)
        return raw
    def as_text(value):
        return value.decode("utf-8") if isinstance(value,bytes) else value

    info=loads(member("Data/MapInfos.rxdata",500000))
    tables=member("Data/Tilesets.rxdata",150000)
    require(sha256(tables).hexdigest()==TILESET_TABLE_SHA,"wrong Kanto tile tables")
    tables=loads(tables)
    def labels(mid):
        seen=set()
        ancestry=[]
        while mid in info and mid not in seen and mid>0:
            seen.add(mid)
            row=info[mid]
            ancestry.append(as_text(row.attrs["@name"]))
            mid=row.attrs.get("@parent_id",0)
        return ancestry

    candidates={}
    for mid,row in sorted(info.items()):
        if not row:
            continue
        label=as_text(row.attrs["@name"])
        ancestry=labels(mid)
        if not isinstance(label,str) or not any(MUSEUM.search(x) for x in ancestry):
            continue
        world=loads(member(f"Data/Map{mid:03d}.rxdata",800000))
        require(world.name=="RPG::Map","wrong source map record")
        slot=world.attrs["@tileset_id"]
        require(type(slot) is int and 0<slot<len(tables),"invalid museum candidate slot")
        ts=tables[slot]
        name=as_text(ts.attrs["@tileset_name"])
        require(isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9_ -]{1,60}",name),"unexpected art name")
        if str(slot) not in candidates:
            image=member("Graphics/Tilesets/"+name+".png",4_000_000)
            require(image[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR","expected PNG")
            w,h=struct.unpack_from(">II",image,16)
            require(w==256 and h%32==0,"museum sheet not an eight-column Kanto palette")
            candidates[str(slot)]={"filename":name+".png","sha256":sha256(image).hexdigest(),
                "size":[w,h],"autotiles":sum(bool(n) for n in ts.attrs["@autotile_names"]),"source_maps":[]}
        candidates[str(slot)]["source_maps"].append({"label":label,"donor_id_only":mid,"ancestors":ancestry[1:],
                                                   "pewter_link_in_index":any(PEWTER.search(x) for x in ancestry)})
    require(candidates,"no museum map names match the pinned archive")
    return {"palettes":candidates,"source":"Essentials FRLG 21.1/1.1","credit":"Pokémon Essentials development team",
            "museum_reference":4037,"gym_reference":4036,"references_active":False,"donor_maps_imported":0,"graphics_uploaded":0,
            "native_tested":False,"campaign_access_opened":False,"new_map_ids":0,"published":False}


if __name__=="__main__":
    print("UNOVA_UN04_NACRENE_MUSEUM_KANTO_PALETTE_SOURCE_ONLY",
          json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
