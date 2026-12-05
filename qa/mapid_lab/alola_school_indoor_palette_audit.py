"""Audit original FRLG indoor options, without authoring a school or copying geometry."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from alola_iki_stage import HERE,need,read
from registry import parse,validate
from server.ruby_marshal import loads,text

ROLE=re.compile(r"indoor|interior|inside|school|museum|lab|cent(?:er|re)|office|hall|gate|station",re.I)
TEACHING=re.compile(r"school|museum|labo|class|office|hall",re.I)
def asset_name(name):
    # Only sheet names become paths; map and palette titles are JSON labels.
    need(type(name) is str and 0<len(name)<=100 and name==Path(name).name and
         name not in (".","..") and "\\" not in name and ":" not in name and name.isprintable(),
         "unsupported authenticated sheet filename")
    return name


def tag(raw,tile):
    need(tile>=384 and (20+2*(tile+1))<=len(raw),"unexpected Table bounds")
    return struct.unpack_from("<H",raw,20+2*tile)[0]


def pieces(root):
    reg=parse((HERE/"extended_registry.json").read_bytes())
    own=validate(reg)
    layout=json.loads((HERE/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    need(own[6030]=="alola:usum:trainers_school" and layout["reference_id"]==6030 and
         layout["enabled_events"]==0 and layout["ports"]["south"]["enabled"] is False and
         layout["ports"]["school_door"]=={"key":"internal:pending_trainers_school","enabled":False},
         "existing school gates changed")
    infos=loads(read(root,"Data/MapInfos.rxdata"))
    slots=loads(read(root,"Data/Tilesets.rxdata"))
    named={}
    for slot,entry in enumerate(slots):
        if slot<1 or entry is None:
            continue
        obj=entry.attrs
        title,art=(text(obj[k]) for k in ("@name","@tileset_name"))
        if ROLE.search(title) or ROLE.search(art):
            named[slot]=(obj,title,asset_name(art))
    need(bool(named),"no named indoor candidate in authenticated Kanto")
    usage=defaultdict(Counter)
    exact_title=defaultdict(Counter)
    counts=Counter()
    for i,info in sorted((i,info) for i,info in infos.items() if type(i) is int and i>0):
        obj=loads(read(root,f"Data/Map{i:03}.rxdata")).attrs
        slot=obj["@tileset_id"]
        if slot not in named:
            continue
        info_name=text(info.attrs["@name"])
        if TEACHING.search(info_name):
            # Original names identify candidate roles only, never assert a tile's artwork.
            exact_title[slot][info_name] += 1
        counts[slot]+=1
        flags,priority,terrain=(named[slot][0][x].data for x in ("@passages","@priorities","@terrain_tags"))
        data=obj["@data"].data
        kind,w,h,z,n=struct.unpack_from("<5I",data)
        need(kind==3 and (w,h)==(obj["@width"],obj["@height"]) and z==3 and n==w*h*z and len(data)==20+2*n,
             "unrecognized original map layers")
        flat=struct.unpack_from(f"<{n}H",data,20)
        plane=w*h
        common=Counter(v for q,v in enumerate(flat[:plane]) if v>=384 and
                       not (flat[plane+q] or flat[2*plane+q]))
        usage[slot].update({v:k for v,k in common.items()
                            if tag(flags,v)==tag(priority,v)==tag(terrain,v)==0})
    result=[]
    for slot,(obj,title,art) in named.items():
        if not counts[slot]:
            continue
        primary=read(root,"Graphics/Tilesets/"+art+".png")
        result.append({"slot":slot,"title":title,"tilesheet":art,"sheet_sha256":sha256(primary).hexdigest(),
                       "tile_count_file_width":struct.unpack_from(">I",primary,16)[0]//32,
                       "examples_by_map_title":exact_title[slot],
                       "original_maps_using_sheet":counts[slot],
                       "neutral_bare_floor_candidates":usage[slot].most_common(10)})
    need(bool(result),"all named candidates lack actual original Kanto map use")
    return {"outside_school_retained":True,"school_reference_id":6030,"runtime_change":False,
            "vestibule_authored":False,"requested_new_id":False,"visual_roles_approved":False,
            "indoor_sheets":result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path,required=True)
    root=p.parse_args().frlg.resolve(strict=True)
    print("MAPID_ALOLA_AL01AB_KANTO_INTERIOR_NUMERIC_AUDIT_OK",
          json.dumps(pieces(root),sort_keys=True,ensure_ascii=False))


if __name__=="__main__":
    main()
