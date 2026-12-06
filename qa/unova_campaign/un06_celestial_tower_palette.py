"""Find the pinned Kanto Pokémon Tower palette as a candidate for Celestial Tower."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

from source_inventory import ROOT,loads,require
from un03_kanto_palette_inventory import PREFIX,TILESET_TABLE_SHA,main as validate_archive

TOWER=re.compile(r"\bpok[eé]mon\s+tower\b",re.I)
def inspect(archive):
    m=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]["unova:bw:celestial_tower"]
    require((m["id"],m["owner"],m["state"])==(4012,"unova","reserved"),"Celestial Tower reservation changed")
    validate_archive(archive)
    def get(name,limit):
        data=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+name],stderr=subprocess.PIPE,timeout=30)
        require(0<len(data)<=limit,"source member size changed: "+name)
        return data
    def label(v):
        return v.decode("utf-8","replace") if isinstance(v,bytes) else str(v)
    infos=loads(get("Data/MapInfos.rxdata",500_000))
    tbl=get("Data/Tilesets.rxdata",150_000)
    require(sha256(tbl).hexdigest()==TILESET_TABLE_SHA,"bad Kanto tile table")
    table=loads(tbl)
    def ancestors(mid):
        chain=[]
        seen=set()
        while mid in infos and mid not in seen and mid>0:
            seen.add(mid)
            entry=infos[mid]
            chain.append(label(entry.attrs["@name"]))
            mid=entry.attrs.get("@parent_id",0)
        return chain
    options={}
    for mid in sorted(infos):
        chain=ancestors(mid)
        if not any(TOWER.search(n) for n in chain):
            continue
        world=loads(get(f"Data/Map{mid:03d}.rxdata",800_000))
        slot=world.attrs["@tileset_id"]
        require(type(slot) is int and 0<slot<len(table),"unexpected tileset slot")
        name=label(table[slot].attrs["@tileset_name"])
        require(0<len(name)<=80 and name==Path(name).name and not any(c in name for c in ("\\","\r","\n",":")),
                "invalid pinned tileset name")
        if slot not in options:
            art=get("Graphics/Tilesets/"+name+".png",4_000_000)
            require(art[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR","invalid pinned PNG")
            w,h=struct.unpack_from(">II",art,16)
            require(w==256 and h%32==0,"unexpected Kanto sheet size")
            options[slot]={"asset_name":name+".png","dimensions":[w,h],"sha256":sha256(art).hexdigest(),"source_labels":[]}
        options[slot]["source_labels"].append(chain[0])
    require(options,"pinned Kanto source had no Pokémon Tower palette")
    return {"celestial_tower_reference":4012,"kanto_palette_candidates":options,"credit":"Pokémon Essentials development team",
        "borrowed_maps":0,"graphics_uploaded":0,"floor_or_bell_installed":False,"engine_tested":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN06_CELESTIAL_TOWER_KANTO_PALETTE_SOURCE_ONLY",
        json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,ensure_ascii=False))
