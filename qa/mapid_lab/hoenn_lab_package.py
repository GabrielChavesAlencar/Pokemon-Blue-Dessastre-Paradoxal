"""HR02b: a sealed four-terrain Hoenn package, not the production loader."""
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

from compose_audit import sha
from geometry_compose import ASSET_NAME, compose
from hoenn_lab_inventory import DIVE, HEADER, MAPS, PREFIX, REV, TREE, QA, fetch, read_entries
from projection import map_file
from registry import parse
from verify_fixture import loads, require, text

VERSION="blue-mapid-hr02b-windows-terrain-v1"
IDS=set(range(2000,2004))
CONTROL={"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}
ART=re.compile(r"Graphics/(?:Autotiles|Tilesets)/BlueLab_hoenn_[A-Za-z0-9 .()_-]+\.png\Z")
SEAM="2000,North,0,2001,South,0\n"
DIVE_ORIGINAL_TERRAIN="50aea39a607a6e43f2a1efaa970f4317452e8b1f2e9b93c09552e0891983e496"


def supplementary(rel, entries):
    require(rel in ("Data/Tilesets.rxdata","PBS/map_connections.txt") or
            re.fullmatch(r"Graphics/(?:Tilesets|Autotiles)/[A-Za-z0-9 .()_-]+\.png",rel),
            "unexpected supplemental request")
    meta=entries[rel]
    size=meta["size"]
    require(meta["type"]=="blob" and type(size) is int and 0<size<4_000_000,"bad source asset record")
    with urlopen(Request(PREFIX+quote(rel,safe="/"),headers={"User-Agent":"Blue-MapID-Lab"}),timeout=40) as f:
        data=f.read(size+1)
    require(len(data)==size and hashlib.sha1(b"blob "+str(size).encode()+b"\0"+data).hexdigest()==meta["sha"],
            "unexpected supplemental digest: "+rel)
    return data


def verify(stage, proof):
    require((proof["marker"],proof["revision"],proof["tree"],proof["seam"],proof["dive_model"])==
            (VERSION,REV,TREE,SEAM,[2002,2003]),"wrong terrain profile receipt")
    hashes=proof["sha256"]
    files={p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file() or p.is_symlink()}
    needed=CONTROL|{f"Data/{map_file(i)}" for i in IDS}
    require(files==set(hashes) and needed<=files and all(ART.fullmatch(x) for x in files-needed)
            and len(set(x.casefold() for x in files))==len(files),"bad Hoenn package filenames")
    for rel,digest in hashes.items():
        p=stage/rel
        require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(stage.resolve()) and
                sha(p.read_bytes())==digest,"bad file or hash in Hoenn package")
    return hashes


def main(stock,source,stage,report):
    require(not source.exists() and not stage.exists() and not report.exists(),"outputs must be empty")
    base=parse((QA/"extended_registry.json").read_bytes())
    entries,_=read_entries()
    paths={}
    for rel in ("Data/MapInfos.rxdata",*(f"Data/{map_file(row[0])}" for row in MAPS),"PBS/map_metadata.txt"):
        paths[rel]=fetch(rel,entries)
    for rel in ("Data/Tilesets.rxdata","PBS/map_connections.txt"):
        paths[rel]=supplementary(rel,entries)
    proof_rows=[row.split("#",1)[0].strip() for row in paths["PBS/map_connections.txt"].decode("utf-8-sig").splitlines()]
    require(proof_rows.count("7,North,0,101,South,0")==1,"author edge is missing or duplicated")
    raw=HEADER.split(paths["PBS/map_metadata.txt"])
    metadata=dict(zip((int(x) for x in raw[1::2]),raw[2::2],strict=True))
    require(DIVE.findall(metadata[144])==[b"257"] and 257 in metadata,"incorrect source DiveMap")
    cfg=loads(paths["Data/Tilesets.rxdata"])
    samples=[]
    for src,key,dst in MAPS:
        require(base["maps"][key]["id"]==dst and base["maps"][key]["state"]=="reserved","Hoenn candidate reservation changed")
        source_map=loads(paths[f"Data/{map_file(src)}"])
        tid=source_map.attrs["@tileset_id"]
        palette=cfg[tid].attrs
        if src==257:
            require(tid==50 and sha(source_map.attrs["@data"].data)==DIVE_ORIGINAL_TERRAIN,"unexpected submerged geometry")
        refs=[("Tilesets",text(palette["@tileset_name"]))]
        refs += [("Autotiles",text(n)) for n in palette["@autotile_names"] if n]
        for kind,name in refs:
            require(ASSET_NAME.fullmatch(name) and name not in (".","..") and not name.endswith((".", " ")),
                    "unreviewed Hoenn art filename")
            rel=f"Graphics/{kind}/{name}.png"
            if rel not in paths:
                paths[rel]=supplementary(rel,entries)
        samples.append({"region":"hoenn","source_id":src,"lab_id":dst})
    for rel,data in paths.items():
        if rel.startswith(("Data/","Graphics/")):
            target=source/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:
                f.write(data)
    original=(stock/"Data/MapInfos.rxdata").read_bytes()
    require(len(loads(original))==207 and set(loads(original)).isdisjoint(IDS),"unexpected base copy")
    result=compose({"hoenn":source},{"samples":samples},original,(stock/"Data/Tilesets.rxdata").read_bytes(),stage)
    hashes={p:sha(value) for p,value in result.pop("contents").items()}
    proof={"marker":VERSION,"revision":REV,"tree":TREE,"seam":SEAM,"dive_model":[2002,2003],
           "dive_compiled":False,"sha256":hashes}
    verify(stage,proof)
    # Reuse the production geometry predicate only; keep legacy runtime untouched.
    sys.path.insert(0,str(QA.parents[1]))
    from hoenn_h14_dive import dive_cells
    worlds=[loads((stage/f"Data/{map_file(n)}").read_bytes()) for n in (2002,2003)]
    palettes=loads((stage/"Data/Tilesets.rxdata").read_bytes())
    valid=dive_cells(*worlds,palettes,144)
    point=min(valid,key=lambda xy:(xy[1],xy[0]))
    proof["dive_cells"]=len(valid)
    proof["dive_point"]=list(point)
    print("HR03 source-authentic Dive cells:",len(valid),"selected:",point)
    with report.open("x",encoding="utf-8") as f:
        json.dump(proof,f,indent=2,sort_keys=True)
        f.write("\n")
    print("MAPID_HOENN_HR02B_FOUR_TERRAINS_STAGED_OK")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
