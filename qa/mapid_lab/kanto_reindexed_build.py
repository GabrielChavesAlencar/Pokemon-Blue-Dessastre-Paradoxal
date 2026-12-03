"""Re-run the same Kanto builders with Lab IDs in disposable GitHub Windows only.

No production defaults or existing game/save are modified. It is a structural
build of the 178-map sanitized K05 baseline, not the full K06 game or a release.
"""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from kanto_remap_audit import ROOT, need
from kanto_overlay_projection import inspect_commands
from server.ruby_marshal import loads

MARKER="MAPID_KANTO_KR04A_REINDEXED_178_BUILDER_INTEGRITY_OK"

def pinned_allocate(mapping, wanted, occupied, existing=None, *, destination=None):
    keys=set(wanted)
    need(bool(keys) and keys<=mapping.keys() and not existing,
         "Reindex só aceita lote limpo com identidades revisadas")
    chosen={sid:mapping[sid] for sid in sorted(keys)}
    need(len(set(chosen.values()))==len(chosen) and not (set(chosen.values())&set(occupied)),
         "Colisão com índice existente; não aplicar remapeamento")
    return chosen

def run(base,source,out,receipt):
    work=(ROOT/".blue-work").resolve()
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF") in ("refs/heads/feature/mapid-blocos-regionais", "refs/heads/feature/mapid-windows-integrado"),"dedicated Windows MapID Lab only")
    need(base.resolve()==(ROOT/"game").resolve() and source.resolve().is_relative_to(work) and
         out.resolve()==work/"kanto-mapid-reindexed-178" and not os.path.lexists(out) and
         receipt.resolve().parent==Path(os.environ["RUNNER_TEMP"]).resolve() and not receipt.exists(),
         "escopo de build descartável inválido")
    return stage_verified(base,source,out,receipt)


def stage_verified(base,source,out,receipt):
    src_info=(base/"Data/MapInfos.rxdata").read_bytes()
    base_infos=loads(src_info)
    need(len(base_infos)==207 and max(base_infos)==275,"Decades base divergiu")
    c=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf8"))
    rows={d["source_id"]:dict(d,stable_key=k) for k,d in c["maps"].items()}
    mapping={sid:r["candidate_id"] for sid,r in rows.items()}
    need(len(mapping)==178 and len(set(mapping.values()))==178 and not (base_infos.keys()&set(mapping.values())),
         "tabela primária inválida")
    want={int(x) for x in json.loads((ROOT/"data/regions/kanto-source.json").read_text(encoding="utf8"))["maps"]}
    need(want==mapping.keys(),"catálogo sancionado do construtor mudou")
    sys.path.insert(0,str(ROOT/"scripts/regions"))
    import audit, build_k05_city, build_k05_product, k04_promotion, k05_promotion, pilot, verify_pilot
    k04={int(s):n for s,n in k04_promotion.published_destinations().items()}
    old_k05=dict(build_k05_product.SLOTS)
    need(k04==dict(zip([86,87,88,90,91],range(604,609),strict=True)) and
         old_k05==dict(zip([*range(93,99),*range(100,107)],range(609,622),strict=True)),
         "contratos anteriores K04/K05 inesperados")
    # Redirect only the allocator and the matching slot guards in this process.
    # All original geometry, roster, command/door, script and asset assertions
    # still run inside the same builders. No guessed search/replace of numbers.
    override=lambda wanted,occupied,existing=None,**kw:pinned_allocate(mapping,wanted,occupied,existing,**kw)
    new_k05={sid:mapping[sid] for sid in old_k05}
    with ExitStack() as only_here:
        only_here.enter_context(patch.object(audit,"allocate_kanto_ids",override))
        only_here.enter_context(patch.object(k04_promotion,"published_destinations",
                      lambda:{str(sid):mapping[sid] for sid in k04}))
        only_here.enter_context(patch.object(build_k05_product,"SLOTS",new_k05))
        only_here.enter_context(patch.object(k05_promotion,"SLOTS",new_k05))
        only_here.enter_context(patch.object(build_k05_city,"CITY_SLOTS",
                      {sid:mapping[sid] for sid in build_k05_city.CITY_SLOTS}))
        pilot.build(source,base,out)
        verification=verify_pilot.inspect(out)
    need(build_k05_product.SLOTS==old_k05 and (base/"Data/MapInfos.rxdata").read_bytes()==src_info,
         "mapeamento legado não foi preservado")
    info=loads((out/"Data/MapInfos.rxdata").read_bytes())
    actual={int(sid):n for sid,n in json.loads((out/"Kanto pilot.json").read_text(encoding="utf8"))["maps"].items()}
    need(actual==mapping and set(info)==set(base_infos)|set(mapping.values()) and
         all(info[k]==v for k,v in base_infos.items()),"índice produzido ou base alterada")
    actual_bytes={}
    direct=0
    for sid,new_id in sorted(mapping.items()):
        path=out/"Data"/f"Map{new_id:03d}.rxdata"
        need(not path.is_symlink() and path.is_file(),"mapa remapeado ausente")
        raw=path.read_bytes();m=loads(raw)
        donor=loads((source/"Data"/f"Map{sid:03d}.rxdata").read_bytes())
        need(all(m.attrs[k]==donor.attrs[k] for k in ("@width","@height")),
             "dimensão do mapa remapeado mudou")
        transfers,pending,_=inspect_commands(sid,m,{d:d for d in mapping.values()},set(base_infos))
        need(not pending,"mapa remapeado ainda tem porta direta sem dono")
        direct+=len(transfers)
        actual_bytes[str(new_id)]=hashlib.sha256(raw).hexdigest()
    need(direct>=424,"portas do construtor remapeado desapareceram")
    result={"marker":MARKER,"installed_in_sandbox":178,"preview_only":sum(r["preview_only"] for r in c["maps"].values()),
            "direct_transfers":direct,"stock_preserved":len(base_infos),"verification_result_keys":sorted(verification),
            "map_sha256":actual_bytes,"not_tested":["native boot","extended K06 Celadon","arbitrary scripts/saves","release"]}
    with receipt.open("x",encoding="utf8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2,sort_keys=True);f.write("\n")
    print(f"178 rebuilt sanitized maps; {direct} direct transfers; 207 original Decades index entries preserved")
    print(MARKER)

if __name__=="__main__":
    if len(sys.argv)!=5:
        raise SystemExit("expected base, source, isolated output, receipt")
    run(*(Path(v) for v in sys.argv[1:]))
