"""Inventory real FRLG maps and project Kanto's IDs without writing game data."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads, text
from registry import KEY, parse as parse_registry

ARCHIVE_SHA = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
STOCK_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER = "MAPID_KANTO_KR01_REAL_SOURCE_PROJECTION_OK"
# Keep the interim legacy neighbors unavailable: Sinnoh 452–595, Johto
# 600–699, Hoenn 700–999. No authority over installed Kanto/Unova overlays.
CANDIDATES = tuple(range(276, 452)) + tuple(range(596, 600))
MAPFILE = re.compile(r"Map(\d{3})\.rxdata\Z", re.ASCII)
HDR = re.compile(r"\[(\d+)(?:[,_](\d+))?\]\Z", re.ASCII)
SIDES = {"North": "South", "South": "North", "West": "East", "East": "West"}

def need(value, why):
    if not value:
        raise ValueError(why)

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def stock_ids(base):
    stock = base["donor"]
    ids = [r["id"] for r in stock["maps"]]
    need(base["marker"] == "MAPID_W00_BASELINE_OK" and stock["commit"] == STOCK_REV
         and stock["count"] == len(ids) == len(set(ids)) == 207
         and max(ids) == stock["highest_id"] == 275 and all(type(i) is int and i > 0 for i in ids),
         "Base Decades fixada inválida ou censo incompleto")
    return set(ids)

def identity(catalogue, occupied, registry):
    rows = catalogue["maps"]
    need(catalogue["region"] == "KANTO" and catalogue["sha256"] == ARCHIVE_SHA and len(rows) == 178,
         "Contrato fixado de Kanto mudou; reauditar antes de alocar")
    need(all(str(int(i)) == i and 0 < int(i) < 1000 and isinstance(k, str) for i,k in rows.items()),
         "IDs/nomes autorais inválidos")
    keys = {int(i): "kanto:frlg:" + k.lower() for i,k in rows.items()}
    need(len(set(keys.values())) == len(keys) and all(KEY.fullmatch(k) for k in keys.values()),
         "Chaves de Kanto ambíguas")
    prior = registry["maps"]
    unavailable = occupied | set(map(int, registry["quarantine"]))
    if prior:
        need(set(prior) <= set(keys.values()), "Registro mudou; não deslocar atribuições existentes")
        need(all(row["id"] in CANDIDATES and row["id"] not in unavailable
                 and row["state"] == "reserved" for row in prior.values()), "Reserva de Kanto em conflito")
    assigned = {i:prior[key]["id"] for i,key in keys.items() if key in prior}
    free = [i for i in CANDIDATES if i not in unavailable and i not in assigned.values()]
    missing = sorted(set(keys)-assigned.keys())
    need(len(free) >= len(missing), "Não há espaço sem invadir faixas legadas")
    assigned.update(zip(missing,free[:len(missing)],strict=True))
    return keys, assigned

def pbs_sections(path):
    for num, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.split("#",1)[0].strip()
        if line:
            yield num, line

def analyze(source, catalogue, occupied, registry):
    keys, assigned = identity(catalogue, occupied, registry)
    preview = catalogue["preview_only"]
    need(isinstance(preview, list) and len(preview) == len(set(preview)) and set(preview) <= keys.keys(),
         "Escopo de prévia inválido")
    paths = {}
    for path in (source/"Data").iterdir():
        match = MAPFILE.fullmatch(path.name)
        if match:
            need(path.is_file() and not path.is_symlink(), "Entrada de mapa não é um arquivo comum")
            paths[int(match[1])] = path
    infos = loads((source/"Data/MapInfos.rxdata").read_bytes())
    need(set(keys) <= (set(paths) & set(infos)), "Mapa declarado sem arquivo ou sem índice")
    maps = {}
    refs, review = [], []
    def ref(role, where, source_id, values=None):
        need(type(source_id) is int and (source_id > 0 or role == "parent"), "Referência de mapa inválida")
        row = {"role":role,"where":where,"source_id":source_id,
               "target_id":0 if source_id == 0 else assigned.get(source_id)}
        if values is not None:
            row["values"] = values
        refs.append(row)
    for sid in sorted(keys):
        raw = paths[sid].read_bytes()
        m = loads(raw)
        need(m.name == "RPG::Map" and infos[sid].name == "RPG::MapInfo", "Tipo autoral inesperado")
        a = m.attrs
        parent = infos[sid].attrs["@parent_id"]
        maps[sid] = {"source_id":sid,"map_id":assigned[sid],"stable_key":keys[sid],
                     "name":text(infos[sid].attrs["@name"]),"width":a["@width"],"height":a["@height"],
                     "preview_only":sid in preview,"sha256":hashlib.sha256(raw).hexdigest()}
        ref("parent",str(sid),parent)
        for eid, event in sorted(a["@events"].items()):
            for pno, page in enumerate(event.attrs["@pages"],1):
                for cno, command in enumerate(page.attrs["@list"],1):
                    code = command.attrs["@code"]
                    values = command.attrs["@parameters"]
                    loc = f"{sid}:{eid}:{pno}:{cno}"
                    if code == 201 and values and values[0] == 0:
                        need(len(values) == 6 and all(type(n) is int for n in values), f"Comando 201 malformado {loc}")
                        ref("transfer",loc,values[1],values[2:])
                    elif code in (111,117,201,209,355,509,655):
                        review.append({"where":loc,"command":code})
    for num,row in pbs_sections(source/"PBS/map_connections.txt"):
        a, sa, xa, b, sb, xb = map(str.strip,row.split(","))
        a,b = int(a),int(b)
        if a in assigned or b in assigned:
            need(SIDES.get(sa) == sb, f"Conexão PBS inválida {num}")
            ref("connection_start",f"map_connections:{num}",a,[sa,int(xa)])
            ref("connection_end",f"map_connections:{num}",b,[sb,int(xb)])
    for name in ("map_metadata","encounters"):
        sid = None
        for num,row in pbs_sections(source/f"PBS/{name}.txt"):
            if row.startswith("["):
                m = HDR.fullmatch(row)
                need(m is not None, f"Cabeçalho PBS desconhecido {name}:{num}")
                sid = int(m[1])
                if sid in assigned:
                    ref(name,f"{name}:{num}",sid,[m[2]])
            elif name == "map_metadata" and sid in assigned and "=" in row:
                k, v = map(str.strip,row.split("=",1))
                if k in ("HealingSpot","DiveMap","DiveMapID"):
                    numbers = [int(n.strip()) for n in v.split(",")]
                    ref(k,f"{name}:{num}",numbers[0],numbers[1:])
    # Audit original parent relations and authored direct coordinates. Never
    # infer external targets, copy source script text or execute author code.
    for row in refs:
        if row["role"] == "transfer" and row["source_id"] in maps:
            target = maps[row["source_id"]]
            x,y = row["values"][:2]
            if not (0 <= x < target["width"] and 0 <= y < target["height"]):
                review.append({"where":row["where"],"command":201,"reason":"destination_outside_map"})
    pending = [r for r in refs if r["target_id"] is None]
    return {"marker":MARKER,"state":"real-source-plan-only","kanto_source_digest":ARCHIVE_SHA,
            "base_revision":STOCK_REV,"candidate_slots_left":len(set(CANDIDATES)-occupied-set(assigned.values())-set(map(int,registry["quarantine"]))),
            "maps":list(maps.values()),"typed_reference_counts":dict(sorted(Counter(r["role"] for r in refs).items())),
            "references":refs,"external_or_unresolved_references":pending,"event_commands_review":review,
            "not_verified":["compiled Kanto overlay rekey","dynamic/runtime/external refs","saves","Windows native","Android","release"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","archive","baseline","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    need(digest(a.archive)==ARCHIVE_SHA,"SHA-256 da fonte FRLG diverge")
    catalogue=json.loads((ROOT/"data/regions/kanto-source.json").read_text(encoding="utf-8"))
    registry=parse_registry((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())
    report=analyze(a.source,catalogue,stock_ids(json.loads(a.baseline.read_text(encoding="utf-8"))),registry)
    locked=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf-8"))
    candidate={"schema":"blue-mapid-kanto-candidate-v1","status":"proposed-not-mounted",
               "archive_sha256":report["kanto_source_digest"],"decades_commit":report["base_revision"],
               "maps":{r["stable_key"]:{"source_id":r["source_id"],"candidate_id":r["map_id"],
                                       "preview_only":r["preview_only"]} for r in report["maps"]}}
    need({k:v for k,v in locked.items() if k!="supplements"}==candidate,"Projeção não coincide com a tabela candidata revisada")
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2,sort_keys=True)
        f.write("\n")
    print(f"{len(report['maps'])} maps, {sum(m['preview_only'] for m in report['maps'])} preview-only; "
          f"{len(report['references'])} typed refs; {len(report['external_or_unresolved_references'])} unresolved; "
          f"{len(report['event_commands_review'])} original event commands to review")
    print(MARKER)
if __name__ == "__main__":
    main()
