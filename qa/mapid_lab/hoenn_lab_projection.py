"""HR04: prove the scoped 211 MapKey routing table against its exact source identities."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

from hoenn_lab_inventory import QA, ROOT, MAPS, REV, TREE, fetch, read_entries
from projection import Projection, Source, export_map_index, map_file
from registry import RegistryError, audit_transition, parse, transition
from verify_fixture import loads, require

MARKER="MAPID_HOENN_HR04_211_MAPKEY_PROJECTION_OK"
GENERATED={140,142,164,196,256,264}
GEN_REV="a447b4bc4a8ac50d7886329ef2bc9dd63f1b3f27"


def gitblob(content):
    return hashlib.sha1(b"blob "+str(len(content)).encode("ascii")+b"\0"+content).hexdigest()


def run(out):
    require(not out.exists(),"receipt already exists")
    entries,donor=read_entries()
    c=json.loads((ROOT/"data/regions/hoenn-map-catalog.json").read_text(encoding="utf-8"))
    keys=c["revisions"]["9"]
    require(c["active_revision"]==9 and c["source_commit"]==REV and
            len(keys)==len(set(keys))==211 and set(keys)-donor==GENERATED and donor<=set(keys),
            "catalog identity changed")
    raw=fetch("Data/MapInfos.rxdata",entries)
    source_index=loads(raw)
    require(len(source_index)==373 and donor<=source_index.keys(),"unexpected author index")
    candidate=json.loads((QA/"hoenn_lab_candidate.json").read_text(encoding="utf-8"))
    rows=candidate["maps"]
    require(candidate["schema"]=="blue-mapid-hoenn-candidate-v1" and candidate["author_revision"]==REV and
            candidate["catalog_revision"]==9 and candidate["generated_project_revision"]==GEN_REV and
            candidate["legacy_aliases"]==[] and [r["source_id"] for r in rows]==sorted(keys) and
            {r["id"] for r in rows}==set(range(2000,2211)),"wrong candidate layout")
    base=parse((QA/"extended_registry.json").read_bytes())
    model=deepcopy(base)
    allowed={src:(key,id_) for src,key,id_ in MAPS}
    row_by_key={r["source_id"]:r for r in rows}
    aliases,records,generated = [],[],[]
    parsed={}
    for r in rows:
        src,dst,key=r["source_id"],r["id"],r["stable"]
        require((key,dst)==allowed.get(src,(f"hoenn:{r['origin']}:map_{src:03d}",dst)),"stable key reassigned")
        record=base["maps"][key]
        require(record["id"]==dst and record["state"]=="reserved" and record["owner"]=="hoenn","reservation mismatch")
        if src in donor:
            entry=entries[f"Data/{map_file(src)}"]
            require(r["origin"]=="author" and r["blob"]==entry["sha"] and r["size"]==entry["size"],
                    "author candidate drift")
            owner=Source("original_hoenn",REV,src)
            parent=source_index[src].attrs["@parent_id"]
            if parent not in donor:
                parent=0
        else:
            require(r["origin"]=="generated" and r["builder"] in
                    ("scripts/regions/hoenn_h11_routes.py","scripts/regions/hoenn_h12_pyre.py",
                     "scripts/regions/hoenn_h14_dive.py"),"unsupported generated key")
            path=ROOT/r["builder"]
            if path not in parsed:
                source=path.read_bytes()
                parsed[path]=(gitblob(source),(set(n.name for n in ast.parse(source).body if isinstance(n,ast.FunctionDef))))
            digest,functions=parsed[path]
            require(r["builder_blob"]==digest and r["function"] in functions,"pinned generator changed")
            generated.append({"source_id":src,"map_id":dst,"builder":r["builder"],"function":r["function"]})
            owner=Source("blue_hoenn_generated",GEN_REV,src)
            parent=0  # actual parent and events require mounted builder output later
        if src not in allowed:
            require(record["evidence"]=="hr04:"+r["origin"]+":"+r.get("blob",r.get("builder_blob","")),
                    "reserved MapKey proof does not bind source")
        transition(model,key,"occupied","hr04:projection-only")
        aliases.append((owner,key))
        records.append((owner,map_file(src),parent))
    audit_transition(base,model)
    require(sum(r["owner"]=="hoenn" for r in base["maps"].values())==211,"unaccounted MapKey")
    p=Projection(model,aliases)
    idx=export_map_index(p,records)
    require(len(idx)==211 and set(idx).isdisjoint({e["id"] for e in base["maps"].values() if e["owner"]!="hoenn"}),
            "cross-region allocation collision")
    for old,extended in ((818,2002),(910,2003)):
        # An unreviewed legacy copy cannot bind the same numeric value.
        try:
            p.id_for(Source("original_hoenn",REV,old),"map-metadata")
        except RegistryError:
            pass
        else:
            raise ValueError(f"guessed legacy alias {old} to {extended}")
    for n in GENERATED:
        try:
            p.id_for(Source("original_hoenn",REV,n),"event-transfer")
        except RegistryError:
            continue
        raise ValueError("generated project content accepted as original author bytes")
    links={name:[row_by_key[a]["id"],row_by_key[b]["id"]] for name,a,b in
           (("route124",144,257),("route105",107,256),("abandoned_ship",164,264))}
    require(links["route124"]==[2002,2003],"proven native Dive changed")
    result={"marker":MARKER,"author_revision":REV,"author_tree":TREE,"upstream_index":373,
            "projected":len(idx),"author_maps":len(donor),"generated_maps":generated,
            "native_tested_terrain_subset":4,"dive_key_examples":links,"index_model":idx,
            "generated_builders_executed":False,"legacy_aliases":[]}
    with out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"total=211 author=205 generated=6 native_previous=4")


if __name__=="__main__":
    run(Path(sys.argv[1]))
