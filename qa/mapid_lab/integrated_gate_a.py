"""MapID Windows integration Gate A: compose exact lab stages before opening the engine."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from geometry_compose import serialize
from kanto_remap_audit import ROOT, need
from kanto_reindexed_k06 import MARKER as KANTO
from johto_lab_compose import MARKER as JOHTO
from johto_lab_connections import MARKER as GRAPH
from johto_lab_package import ASSET
from projection import map_file, parse_map_file
from verify_fixture import loads

MARKER = "MAPID_INTEGRATED_IA01_463_MAPS_ONE_INDEX_ONE_PALETTE_OK"
CONTROL = {"Data/MapInfos.rxdata", "Data/Tilesets.rxdata"}

def sha(raw):
    return sha256(raw).hexdigest()

def read_map_data(root, name):
    path = root / name
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),
         "unexpected or absent source path: "+name)
    return path.read_bytes()

def load_doc(path):
    return json.loads(path.read_text(encoding="utf8"))

def palette_id(palettes, number):
    need(type(number) is int and 0 < number < len(palettes) and palettes[number] is not None,
         "invalid map palette ID: "+repr(number))
    return number

def graph_rows(lines, maps):
    result = []
    for line in lines:
        a,d,x,b,e,y = line.split(",")
        direction = {"North":"N","South":"S","East":"E","West":"W","N":"N","S":"S","E":"E","W":"W"}
        d,e = direction.get(d),direction.get(e)
        row = (int(a),d,int(x),int(b),e,int(y))
        need(row[0] in maps and row[3] in maps,"connection destination is not mounted")
        need(row[0]!=row[3] and (d,e) in (("N","S"),("S","N"),("E","W"),("W","E")),
             "invalid connection direction")
        result.append(row)
    need(len(result)==len(set(result))==42 and (1001,"N",0,1000,"S",0) in result,
         "Johto audited source graph drifted")
    return result

def rejection(call, expected):
    try:
        call()
    except ValueError as e:
        need(expected in str(e),"wrong rejection reason")
        return True
    raise ValueError("failed to reject "+expected)

def run(tmp):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
         tmp.resolve()==Path(os.environ["RUNNER_TEMP"]).resolve(),"not the isolated integration job")
    return stage_verified(tmp)


def stage_verified(tmp):
    stock=ROOT/"game"
    kanto=ROOT/".blue-work/kanto-mapid-reindexed-182"
    johto=tmp/"blue-mapid-jr05-stage"
    kdoc=load_doc(tmp/"blue-mapid-kr04c-kanto.json")
    jdoc=load_doc(tmp/"blue-mapid-jr05.json")
    edges=load_doc(tmp/"blue-mapid-jr06a.json")
    need(kdoc["marker"]==KANTO and kdoc["total_candidate_maps"]==182 and kdoc["base_maps_preserved"]==207 and
         jdoc["marker"]==JOHTO and jdoc["reindexed"]==74 and edges["marker"]==GRAPH,
         "missing exact regional receipts")
    expected=load_doc(ROOT/"qa/mapid_lab/kanto_remap_candidate.json")
    k_ids={r["candidate_id"] for group in (expected["maps"],expected["supplements"]["k06_celadon_services"]["maps"]) for r in group.values()}
    j_ids=set(range(1000,1074))
    indexes=[loads(read_map_data(root,"Data/MapInfos.rxdata")) for root in (stock,kanto,johto)]
    base, ki, ji=indexes
    need(len(base)==207 and len(k_ids)==182 and not (set(base)&k_ids or set(base)&j_ids or k_ids&j_ids)
         and set(ki)==set(base)|k_ids and set(ji)==set(base)|j_ids,"wrong or colliding ID inventory")
    need(all(base[n]==ki[n]==ji[n] for n in base),"base index entry changed")
    base_t,k_t,j_t=[loads(read_map_data(root,"Data/Tilesets.rxdata")) for root in (stock,kanto,johto)]
    need(j_t[:len(base_t)]==base_t,"Johto stage rewrote original palette entries")
    need(k_t[:len(base_t)]==base_t,"Kanto stage rewrote original palette entries")
    infos=deepcopy(ki)
    palettes=deepcopy(k_t)
    sources={}
    hashes=jdoc["sha256_files"]
    physical={p.relative_to(johto).as_posix() for p in johto.rglob("*") if p.is_file() or p.is_symlink()}
    need(physical==set(hashes) and CONTROL|{"Data/"+map_file(n) for n in j_ids}<=physical,"Johto package inventory drift")
    for rel, digest in hashes.items():
        raw=read_map_data(johto,rel)
        need(sha(raw)==digest,"Johto package digest mismatch: "+rel)
        if rel not in CONTROL and not rel.startswith("Data/"):
            need(ASSET.fullmatch(rel) and not (kanto/rel).exists(),"asset collision: "+rel)
            sources[rel]=raw
    order=max(row.attrs["@order"] for row in infos.values())
    remap={}
    for n in sorted(j_ids):
        rel="Data/"+map_file(n)
        m=loads(read_map_data(johto,rel))
        old=palette_id(j_t,m.attrs["@tileset_id"])
        need(old>=len(base_t) and not m.attrs["@events"],"unexpected inherited Johto stage data")
        if old not in remap:
            remap[old]=len(palettes)
            palette=deepcopy(j_t[old])
            palette.attrs["@id"]=remap[old]
            palettes.append(palette)
        m.attrs["@tileset_id"]=remap[old]
        sources[rel]=serialize(m)
        new=deepcopy(ji[n])
        order+=1
        new.attrs["@order"]=order
        need(new.attrs["@parent_id"] in j_ids|{0},"unmounted parent ID")
        infos[n]=new
    need(len(remap)==3 and len(infos)==463 and palettes[:len(k_t)]==k_t,"combined tables do not preserve first stage")
    for n in set(base)|k_ids:
        rel="Data/"+map_file(n)
        raw=read_map_data(kanto,rel)
        palette_id(palettes,loads(raw).attrs["@tileset_id"])
        if n in base:
            need(raw==read_map_data(stock,rel),"stock terrain bytes changed: "+rel)
    seen={parse_map_file(p.name) for p in (kanto/"Data").glob("Map*.rxdata") if p.name!="MapInfos.rxdata"}
    need(seen==set(ki),"Kanto physical file/index mismatch")
    edge_raw=(tmp/"blue-mapid-jr06a-connections.txt").read_bytes()
    need(sha(edge_raw)==edges["extended_pbs_sha256"],"Johto connection hash mismatch")
    rows=edge_raw.decode("ascii").splitlines()
    graph_rows(rows,j_ids)
    rejection(lambda:palette_id(palettes,len(palettes)),"invalid map palette")
    rejection(lambda:graph_rows(["1001,N,0,9999,S,0",*rows[1:]],j_ids),"connection destination")
    sources["Data/MapInfos.rxdata"]=serialize(infos)
    sources["Data/Tilesets.rxdata"]=serialize(palettes)
    need(loads(sources["Data/MapInfos.rxdata"])==infos and loads(sources["Data/Tilesets.rxdata"])==palettes,
         "combined index/palettes failed round trip")
    stage=tmp/"blue-mapid-ia01-stage"
    stage.mkdir()
    for rel,data in sources.items():
        path=stage/rel
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open("xb") as f:
            f.write(data)
    report={"marker":MARKER,"maps":463,"stock":207,"kanto":182,"johto":74,
            "new_johto_palettes":remap,"johto_audited_connections":42,
            "rejected_invalid_palette":True,"rejected_dangling_connection":True,
            "native_traversals":0,"staged_sha256":{p:sha(b) for p,b in sources.items()}}
    with (tmp/"blue-mapid-ia01.json").open("x",encoding="utf8") as f:
        json.dump(report,f,indent=2)
    print(MARKER,"maps=463 stock=207 kanto=182 johto=74 native=0")

if __name__=="__main__":
    run(Path(sys.argv[1]))
