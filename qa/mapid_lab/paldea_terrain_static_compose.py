"""Check the three authored Paldea maps together in memory; no transfer or installation."""
import argparse
import hashlib
import json
from pathlib import Path

import paldea_cabo_poco as cabo
import paldea_inlet_grotto as gruta
import paldea_poco_path as poco

MARKER = "MAPID_PALDEA_STATIC_THREE_AUTHORED_MAPS_EXACT_KANTO_OK"
IDS = {8000, 8028, 8029}
INDEX = "Data/MapInfos.rxdata"
ARCHIVE = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
LAYOUTS=(
    (8000,"paldea_cabo_poco_layout.json",cabo.stage_payload),
    (8028,"paldea_poco_path_layout.json",poco.prepare),
    (8029,"paldea_inlet_grotto_layout.json",gruta.prepare),
)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def verify(read_file,mode,layouts,registry,candidate):
    original=read_file(INDEX)
    old=cabo.loads(original)
    cabo.need(isinstance(old,dict) and not (IDS & old.keys()),"input index already contains a Paldea pilot")
    initial_palette=digest(read_file("Data/Tilesets.rxdata"))
    current={INDEX:original}
    proofs={}
    for ident,name,prepare in LAYOUTS:
        # MapInfos reads below see the in-memory overlay. Everything else is
        # read-only from the exact Kanto palette anchor or the same overlay.
        lookup=lambda rel: current[rel] if rel in current else read_file(rel)
        files,proof=prepare(lookup,mode,layouts[name],registry,candidate)
        wanted=f"Data/Map{ident:03d}.rxdata"
        cabo.need(set(files)=={INDEX,wanted} and wanted not in current,"unexpected detached outputs")
        current.update(files)
        obj=cabo.loads(current[wanted])
        cabo.need(obj.attrs["@events"]=={} and obj.attrs["@encounter_list"]==[]
                  and obj.attrs["@tileset_id"]==proof["palette_id"],"unexpected map side effects")
        cabo.need(proof["map_sha256"]==digest(current[wanted]),"inconsistent map fingerprint")
        proofs[ident]=proof
    final=cabo.loads(current[INDEX])
    cabo.need(set(final)==set(old)|IDS and all(final[k]==v for k,v in old.items()),
              "combined candidate rewrote another region index")
    cabo.need(read_file(INDEX)==original and digest(read_file("Data/Tilesets.rxdata"))==initial_palette,
              "read-only Kanto source mutated")
    cabo.need(len({v["palette_id"] for v in proofs.values()})==1 and
              len({v["palette_graphic"] for v in proofs.values()})==1,"Paldea palettes diverged")
    return {
        "marker":MARKER,"palette":next(iter(proofs.values()))["palette_graphic"],
        "palette_sha256":initial_palette,"base_index_entries":len(old),"preserved_entries":len(old),
        "detached_candidate_entries":len(final),"index_sha256":digest(current[INDEX]),
        "touches_disk":False,"activates_transfers":False,"native_gameplay_tested":False,"maps":proofs,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root",type=Path,required=True)
    p.add_argument("--mode",choices=("source","installed"),required=True)
    a=p.parse_args()
    root=a.kanto_root.resolve(strict=True)
    for i in IDS:
        path=root/f"Data/Map{i:03d}.rxdata"
        cabo.need(not path.exists() and not path.is_symlink(),"physical pilot slot is occupied")
    result=verify(lambda rel:cabo.read(root,rel),a.mode,
        {path:cabo.json_read(cabo.HERE/path) for _,path,_ in LAYOUTS},
        cabo.json_read(cabo.HERE/"extended_registry.json"),
        cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
