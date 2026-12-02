"""Rekey all source geometry in a fresh test tree; do not write a playable overlay."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from kanto_remap_audit import ARCHIVE_SHA, MARKER as AUDIT_MARKER, ROOT, STOCK_REV, digest, need
from server.ruby_marshal import loads
sys.path.insert(0,str(ROOT/"scripts/regions"))
from stage import serialize

MARKER="MAPID_KANTO_KR02A_ALL_178_GEOMETRY_AND_INDEX_OK"

def new_map(map_data):
    need(map_data.name=="RPG::Map","Mapa de geometria inválido")
    safe=deepcopy(map_data)
    attrs=safe.attrs
    attrs["@events"]={}
    attrs["@encounter_list"]=[]
    for tag in ("bgm","bgs"):
        attrs["@autoplay_"+tag]=False
        attrs["@"+tag].attrs["@name"]=b""
    return safe

def verify_index(projected, mapping):
    need(set(projected)==set(mapping.values()) and len(mapping)==len(set(mapping.values())),
         "IDs e índice da projeção divergem")
    for dst,item in projected.items():
        seen={dst}
        parent=item.attrs["@parent_id"]
        while parent:
            need(parent in projected and parent not in seen, "Pai órfão ou ciclo no índice projetado")
            seen.add(parent)
            parent=projected[parent].attrs["@parent_id"]

def run(source, archive, audit_path, output, receipt):
    need(digest(archive)==ARCHIVE_SHA,"Arquivo FRLG mudou")
    need(not output.exists() and not os.path.lexists(output) and output.parent.is_dir() and
         not output.parent.is_symlink() and not output.resolve().is_relative_to(source.resolve()) and
         not os.path.lexists(receipt),"Projeção precisa de diretório descartável novo")
    audit=json.loads(audit_path.read_text(encoding="utf-8"))
    locked=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf-8"))
    need(audit["marker"]==AUDIT_MARKER and audit["kanto_source_digest"]==ARCHIVE_SHA
         and audit["base_revision"]==STOCK_REV and len(audit["maps"])==178,"Auditoria da fonte obrigatória")
    rows={r["source_id"]:r for r in audit["maps"]}
    need(len(rows)==178 and {r["stable_key"]:{"source_id":r["source_id"],"candidate_id":r["map_id"],
         "preview_only":r["preview_only"]} for r in rows.values()}==locked["maps"],
         "Auditoria e tabela candidata divergem")
    mapping={sid:r["map_id"] for sid,r in rows.items()}
    source_index=loads((source/"Data/MapInfos.rxdata").read_bytes())
    index={}; reset=[]; results={}
    with TemporaryDirectory(prefix="blue-kanto-kr02a-",dir=output.parent) as temporary:
        staged=Path(temporary)/"geometry"
        staged.mkdir()
        for order,(sid,row) in enumerate(sorted(rows.items()),1):
            src=source/"Data"/f"Map{sid:03d}.rxdata"
            need(src.is_file() and not src.is_symlink(),"Mapa da fonte ausente")
            raw=src.read_bytes()
            need(hashlib.sha256(raw).hexdigest()==row["sha256"],f"Mapa fonte alterado: {sid}")
            original=loads(raw)
            candidate=new_map(original)
            filename=f"Map{mapping[sid]:03d}.rxdata"
            rebuilt=serialize(candidate)
            verified=loads(rebuilt)
            need(verified.attrs["@data"]==original.attrs["@data"] and
                 verified.attrs["@tileset_id"]==original.attrs["@tileset_id"] and
                 not verified.attrs["@events"] and not verified.attrs["@encounter_list"],
                 f"Terreno ou dados sanitizados divergentes: {sid}")
            (staged/filename).write_bytes(rebuilt)
            meta=deepcopy(source_index[sid])
            need(meta.name=="RPG::MapInfo","Tipo MapInfo inesperado")
            old_parent=meta.attrs["@parent_id"]
            if old_parent and old_parent not in mapping:
                reset.append({"source_id":sid,"original_parent":old_parent,"candidate_parent":0,
                              "reason":"unmounted source heading; geometry index only"})
            meta.attrs.update({"@order":order,"@parent_id":mapping.get(old_parent,0)})
            index[mapping[sid]]=meta
            results[row["stable_key"]]={"source_id":sid,"file":filename,
                "geometry_sha256":hashlib.sha256(rebuilt).hexdigest(),"author_events_excluded":len(original.attrs["@events"])}
        verify_index(index,mapping)
        idx=serialize(index)
        (staged/"MapInfos.rxdata").write_bytes(idx)
        need(len(list(staged.iterdir()))==179 and not os.path.lexists(output),"Colisão no estágio descartável")
        report={"marker":MARKER,"maps":results,"mapinfos_sha256":hashlib.sha256(idx).hexdigest(),
                "parent_rooted_for_geometry_only":reset,"stock_files_touched":0,
                "not_verified":["tileset composition","events","PBS","runtime","save migration","release"]}
        with receipt.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,sort_keys=True)
            f.write("\n")
        staged.rename(output)
    print(f"{len(index)} geometries rekeyed; {len(reset)} external index headings suppressed; no events or PBS mounted")
    print(MARKER)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","archive","audit","output","receipt"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    run(a.source,a.archive,a.audit,a.output,a.receipt)
