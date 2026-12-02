"""HR01: audit Hoenn scope and four pinned source maps without running or installing them."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

from compose_audit import sha, summarize
from projection import Projection, Source, parse_map_file
from registry import BLOCKS, RegistryError, audit_transition, parse, transition
from verify_fixture import loads, require, text

QA = Path(__file__).resolve().parent
ROOT = QA.parents[1]
REV = "c59233bdbaac4fbfeca6aa01c7f05be628da2a92"
TREE = "c3876ecea7545eb3a91b9c8748d7e2b13f07805d"
PREFIX = ("https://raw.githubusercontent.com/SocomSeal/The-PMon-World-Project/" +
          REV + "/" + quote("The Pokémon World Project - Hoenn") + "/")
MAPS = [[7,"hoenn:littleroot",2000],[101,"hoenn:route_101",2001],[144,"hoenn:route_124_surface",2002],[257,"hoenn:route_124_bottom",2003]]
MARKER = "MAPID_HOENN_HR01_FOUR_AUTHOR_MAPS_AND_SCOPE_OK"
HEADER = re.compile(rb"(?m)^\[(\d+)\][ \t]*(?:#[^\r\n]*)?\r?$")
DIVE = re.compile(rb"(?mi)^[ \t]*DiveMap[ \t]*=[ \t]*(\d+)[ \t]*(?:#[^\r\n]*)?\r?$")


def read_entries():
    path=ROOT/"data/regions/hoenn-install-tree.json"
    data=json.loads(path.read_text(encoding="utf-8"))
    require(data["revision"]==REV and data["sha"]==TREE and data["truncated"] is False and
            data["scope"]=="verified_shared_install_assets","pinned install-tree contract changed")
    entries={r["path"]:r for r in data["tree"]}
    require(len(entries)==len(data["tree"])==305 and
            len({p.casefold() for p in entries})==len(entries),"install scope collision or drift")
    ids={parse_map_file(p.rsplit("/",1)[-1]) for p in entries if re.fullmatch(r"Data/Map[0-9]+\.rxdata",p)}
    require(len(ids)==205,"allowlisted map subset changed")
    return entries, ids


def fetch(path, entries):
    require(re.fullmatch(r"(?:Data/(?:Map[0-9]+|MapInfos)\.rxdata|PBS/map_metadata\.txt)",path),
            "outside inert read scope")
    record=entries[path]
    n=record["size"]
    require(record["type"]=="blob" and type(n) is int and 0<n<4_000_000,"bad source blob")
    with urlopen(Request(PREFIX+quote(path,safe="/"),headers={"User-Agent":"Blue-MapID-Lab"}),timeout=40) as req:
        raw=req.read(n+1)
    framed=b"blob "+str(n).encode("ascii")+b"\0"+raw
    require(len(raw)==n and hashlib.sha1(framed).hexdigest()==record["sha"],"pinned author bytes differ for "+path)
    return raw


def main(output):
    require(not output.exists(),"refuse to overwrite inventory")
    entries, allowlisted=read_entries()
    catalog=json.loads((ROOT/"data/regions/hoenn-source.json").read_text(encoding="utf-8"))
    source=catalog["source"]["upstream_audit"]
    raw_index=fetch("Data/MapInfos.rxdata",entries)
    index=loads(raw_index)
    require(len(index)==source["source_map_count"]==373 and sha(raw_index)==source["source_mapinfos_sha256"] and
            source["upstream_revision"]==REV and allowlisted<=set(index),"upstream catalog mismatch")
    base=parse((QA/"extended_registry.json").read_bytes())
    candidate=deepcopy(base)
    require(BLOCKS["hoenn"]==(2000,2999) and
            all(n<2000 for n in [r["id"] for r in base["maps"].values() if r["owner"]=="johto"]),
            "unexpected Johto/Hoenn block layout")
    aliases, rows = [],[]
    for src,key,dst in MAPS:
        rel=f"Data/Map{src:03d}.rxdata"
        details=summarize(fetch(rel,entries))
        name=text(index[src].attrs["@name"])
        require(bool(name.strip()),"missing source map name")
        if src in (7,101):
            require(name=={7:"Littleroot Town",101:"Route 101"}[src],"wrong pilot source")
        rec=base["maps"][key]
        require(rec["state"]=="reserved" and rec["id"]==dst,"changed reservation")
        transition(candidate,key,"occupied","hr01:verified_blob:"+entries[rel]["sha"])
        aliases.append((Source("original_hoenn",REV,src),key))
        rows.append(dict(source_id=src,candidate_id=dst,key=key,name=name,blob=entries[rel]["sha"],**details))
    require(len({r["id"] for r in base["maps"].values() if r["owner"]=="hoenn"})==4,"untracked Hoenn ID")
    metadata=fetch("PBS/map_metadata.txt",entries)
    pieces=HEADER.split(metadata)
    keys=[int(x) for x in pieces[1::2]]
    require(len(keys)==len(set(keys)),"duplicate source metadata section")
    by_key=dict(zip(keys,pieces[2::2],strict=True))
    require(DIVE.findall(by_key[144])==[b"257"] and 257 in by_key and
            next(r["tileset"] for r in rows if r["source_id"]==257)==50,"wrong author Dive pairing")
    model=Projection(candidate,aliases)
    dive=model.reference({"profile":"original_hoenn","revision":REV,"role":"map-metadata","value":257})
    require(dive==2003,"wrong new DiveMap value")
    for numeric in (818,910,2003):
        try:
            model.id_for(Source("original_hoenn",REV,numeric),"map-metadata")
        except RegistryError:
            continue
        raise ValueError("legacy or new number silently accepted as old source key")
    audit_transition(base,candidate)
    note={"marker":MARKER,"revision":REV,"upstream_index":373,"install_tree_allowlisted_maps":205,
          "upstream_files_audited":4,"legacy_install_count_claimed":None,"legacy_aliases":[],
          "author_dive":{"from_source":144,"to_source":257,"from_id":2002,"to_id":2003},
          "maps":rows,"game_executed":False}
    with output.open("x",encoding="utf-8") as f:
        json.dump(note,f,indent=2,ensure_ascii=False,sort_keys=True)
        f.write("\n")
    print(MARKER)
    print(json.dumps({k:v for k,v in note.items() if k!="maps"}))


if __name__=="__main__":
    main(Path(sys.argv[1]))
