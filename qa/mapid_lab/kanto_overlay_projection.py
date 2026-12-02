"""Audit and project typed references from the sanitized Kanto pilot (not donor scripts)."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

from kanto_remap_audit import ROOT, need
from server.ruby_marshal import loads

MARKER = "MAPID_KANTO_KR02B_SANITIZED_OVERLAY_TYPED_REFERENCE_AUDIT_OK"

def typed(value, owned, stock):
    need(type(value) is int and value > 0, "ID legado inválido")
    if value in owned:
        return owned[value]
    if value in stock:
        return value
    raise ValueError(f"alvo legado sem dono comprovado: {value}")

def inspect_commands(source_id, map_obj, owned, stock):
    transfers, unresolved, scripted = [], [], []
    for eid,event in sorted(map_obj.attrs["@events"].items()):
        for page_no,page in enumerate(event.attrs["@pages"],1):
            for command_no, node in enumerate(page.attrs["@list"],1):
                a=node.attrs
                code=a["@code"]
                p=a["@parameters"]
                at=[source_id,eid,page_no,command_no]
                if code==201:
                    if (len(p)!=6 or any(type(x) is not int for x in p) or p[0]!=0):
                        unresolved.append({"at":at,"kind":"variable-or-untyped-transfer"})
                        continue
                    try:
                        target=typed(p[1],owned,stock)
                    except ValueError:
                        unresolved.append({"at":at,"kind":"target-without-owner","old":p[1]})
                        continue
                    transfers.append({"at":at,"old":p[1],"new":target,"params":p[2:]})
                elif code in (111,209,355,509,655):
                    # Record location regardless of spelling. Never guess from integers
                    # in Ruby, treat an arbitrary command as a MapID, or execute it.
                    scripted.append({"at":at,"command":code})
    return transfers,unresolved,scripted

def run(base, pilot, output):
    need(base.resolve()!=pilot.resolve() and not pilot.is_symlink() and not output.resolve().is_relative_to(pilot.resolve())
         and not output.resolve().is_relative_to(base.resolve()) and not output.exists(),"Use apenas o piloto isolado")
    data=pilot/"Data"
    source_index=(base/"Data/MapInfos.rxdata").read_bytes()
    stock=set(loads(source_index))
    stock_files={int(p.stem[3:]) for p in (base/"Data").glob("Map[0-9]*.rxdata") if p.stem[3:].isdigit()}
    need(stock==stock_files,"Índice e arquivos Decades não conferem")
    need(len(stock)==207 and max(stock)==275,"Base Decades inesperada")
    meta=json.loads((pilot/"Kanto pilot.json").read_text(encoding="utf-8-sig"))
    plan=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf-8"))
    need(meta["base_data_sha256"]["MapInfos.rxdata"]==hashlib.sha256(source_index).hexdigest(),
         "Piloto não pertence à base de entrada")
    specs={r["source_id"]:dict(r,stable_key=k) for k,r in plan["maps"].items()}
    old={int(sid):value for sid,value in meta["maps"].items()}
    need(set(old)==set(specs) and len(old)==len(set(old.values()))==178 and all(type(x) is int for x in old.values()),
         "Mapa de legado incompleto ou ambíguo")
    assign={sid:r["candidate_id"] for sid,r in specs.items()}
    need(len(set(assign.values()))==178 and not (stock & set(assign.values())) and not (stock & set(old.values())),
         "Destinos colidem com mapas da base")
    aliases={old[sid]:assign[sid] for sid in old}
    legacy=loads((data/"MapInfos.rxdata").read_bytes())
    need(set(legacy)==stock|set(old.values()), "Mapas legados adicionais ou ausentes no piloto")
    base_index=loads(source_index)
    need(all(legacy[i]==base_index[i] for i in stock),"O piloto mudou o índice stock")
    all_transfers=[]; pending=[]; dynamic=[]; rows=[]
    for sid in sorted(old):
        prior,candidate=old[sid],assign[sid]
        p=data/f"Map{prior:03d}.rxdata"
        need(p.is_file() and not p.is_symlink(),"Arquivo esperado do piloto ausente")
        content=p.read_bytes(); m=loads(content)
        need(m.name=="RPG::Map", "Mapa esperado do piloto inválido")
        ts, ps, ds=inspect_commands(sid,m,aliases,stock)
        all_transfers.extend(ts);pending.extend(ps);dynamic.extend(ds)
        parent=legacy[prior].attrs["@parent_id"]
        rows.append({"key":specs[sid]["stable_key"],"author_id":sid,
             "legacy_pilot_id":prior,"candidate_id":candidate,
             "candidate_parent":typed(parent,aliases,stock) if parent else 0,
             "legacy_pilot_sha256":hashlib.sha256(content).hexdigest()})
    # The same integer may mean different things in the two profiles. Report
    # that fact instead of copying partial consumer edits into a playable game.
    candidate_owners={v:k for k,v in assign.items()}
    overlapped=[x for x in old if old[x] in candidate_owners and candidate_owners[old[x]]!=x]
    report={"marker":MARKER,"status":"audit-not-mountable","source_pilot":"exact-clean-178-map-kanto-builder",
            "maps":rows,"numeric_alias_conflicts":len(overlapped),"transfers":all_transfers,
            "pending_active_transfers":pending,"commands_requiring_typed_review":dynamic,
            "script_command_counts":dict(Counter(str(r["command"]) for r in dynamic)),
            "not_verified":["active scripts","PBS/runtime/start/respawn references","native Windows continuation","saves","Android"]}
    with output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2,sort_keys=True);f.write("\n")
    print(f"178 sanitized overlay maps; {len(all_transfers)} typed event transfers; "
          f"{len(pending)} unresolved transfer commands; {len(dynamic)} script/branch commands; {len(overlapped)} profile-dependent numbers")
    print(MARKER)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","pilot","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    run(a.base,a.pilot,a.output)
