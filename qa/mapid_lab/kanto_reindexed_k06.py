"""Stage the already implemented K06 approach and Celadon services at Lab IDs."""
import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch
from kanto_remap_audit import ROOT, need
from kanto_overlay_projection import inspect_commands
from kanto_reindexed_build import MARKER as BUILDER
from server.ruby_marshal import loads

MARKER="MAPID_KANTO_KR04C_REINDEXED_CELADON_182_STRUCTURAL_OK"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_approach(game,mapping,api,compiled=False):
    """Same gate, events, and seam proof as the original, with Lab canonical IDs."""
    need(len(mapping)==178 and mapping[93]==352 and len(set(mapping.values()))==178,
         "unexpected Lab K06 predecessor mapping")
    controlled={mapping[i] for i in api.APPROACH}
    expected=[(mapping[a],d,n,mapping[b],e,z) for a,d,n,b,e,z in api.EXACT_SEAMS]
    p=game/"PBS/map_connections_kanto.txt"
    _,rows=api.planned_connections(p.read_text(encoding="utf-8-sig"),mapping)
    need(rows==[",".join(map(str,row)) for row in expected],"K06 required seams differ")
    for sid in api.APPROACH:
        m=loads((game/"Data"/f"Map{mapping[sid]:03d}.rxdata").read_bytes())
        ev=m.attrs["@events"]
        owned={e:x for (s,e),x in api.TRANSFERS.items() if s==sid}
        need(ev.keys()==owned.keys(),"K06 unexpected approach events")
        for eid,(at,dst,xy,face) in owned.items():
            e=ev[eid].attrs
            pages=e["@pages"]
            need((e["@x"],e["@y"])==at and len(pages)==1 and pages[0].attrs["@trigger"]==1,
                 "K06 move or trigger changed")
            ops=[x.attrs for x in pages[0].attrs["@list"]]
            warps=[x["@parameters"][:5] for x in ops if x["@code"]==201]
            if (sid,eid) in api.TEMP_GATES:
                need(not warps and any(x["@code"]==355 and b"Saffron" in x["@parameters"][0] for x in ops),
                     "Saffron route incorrectly unlocked")
            else:
                need(warps==[[0,mapping[dst],*xy,face]],"K06 exact door changed")
    if compiled:
        con=loads((game/"Data/map_connections.dat").read_bytes())
        got=[frozenset((r[0],r[3])) for r in con if {r[0],r[3]}&controlled]
        wanted=[frozenset((r[0],r[3])) for r in expected]
        need(len(got)==len(wanted) and set(got)==set(wanted),"compiled K06 edges differ")
    return {"count":len(mapping),"seams":len(expected),"compiled":compiled}

def run(source,game,target,prior,receipt):
    work=(ROOT/".blue-work").resolve()
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF") in ("refs/heads/feature/mapid-blocos-regionais", "refs/heads/feature/mapid-windows-integrado"),"disposable hosted Windows only")
    game=game.resolve(strict=True)
    target=target.resolve()
    need(game==work/"kanto-mapid-reindexed-178" and target==work/"kanto-mapid-reindexed-182" and not target.exists()
         and source.resolve().is_relative_to(work) and not receipt.exists(),"K06 build root mismatch")
    return stage_verified(source,game,target,prior,receipt)


def stage_verified(source,game,target,prior,receipt):
    proof=json.loads(prior.read_text(encoding="utf8"))
    need(proof["marker"]==BUILDER and proof["installed_in_sandbox"]==178,"missing prior Lab build")
    c=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf8"))
    kdoc=json.loads((ROOT/"data/regions/kanto-source.json").read_text(encoding="utf8"))
    mapping={r["source_id"]:r["candidate_id"] for r in c["maps"].values()}
    new={r["source_id"]:r["candidate_id"] for r in c["supplements"]["k06_celadon_services"]["maps"].values()}
    actual={int(sid):n for sid,n in json.loads((game/"Kanto pilot.json").read_text(encoding="utf8"))["maps"].items()}
    need(mapping==actual and new=={125:598,126:599,127:74,128:75},"unexpected exact candidate slots")
    sys.path.insert(0,str(ROOT/"scripts/regions"))
    import audit_k06_rocket, audit_k06_celadon_services, build_k06_approach as approach
    import build_k06_celadon_services as services, k06_approach_migration as migration
    from qa_k04_migration import ISOLATED_ORG,isolated_config,jsonc,save_namespace_valid
    from pilot import EVENT_CLASSES,write_map
    from audit import inventory,load
    oldinfos,files=inventory(game)
    need(not (set(new.values()) & (files.keys() | oldinfos.keys())),"Celadon overlaps previous maps")
    need(files.keys()==oldinfos.keys(),"índice e arquivos do piloto divergem")
    snapshot={n:sha(p) for n,p in files.items()}
    need(all(snapshot[int(n)]==d for n,d in proof["map_sha256"].items()),"staged K05 bytes drifted")
    oldsource=audit_k06_rocket.summarize(source,kdoc)
    approach.verify_source(oldsource)
    src_files=inventory(source)[1]
    exact_hashes={r["source"]:r["sha256"] for r in oldsource["maps"]}
    for sid in approach.APPROACH:
        dest=files[mapping[sid]]
        need(sha(src_files[sid])==exact_hashes[sid],"source of K06 approach drifted")
        donor,native=load(src_files[sid]),load(dest)
        approach.apply_events(donor,native,sid,mapping)
        write_map(dest,native,EVENT_CLASSES)
        need(load(dest)==native,"approach Marshal verification failed")
    changed={mapping[sid] for sid in approach.APPROACH}
    need(all(sha(p)==snapshot[mid] for mid,p in files.items() if mid not in changed),"unrelated K05 map changed")
    con=game/"PBS/map_connections_kanto.txt"
    result,removed=approach.planned_connections(con.read_text(encoding="utf-8-sig"),mapping)
    con.write_text(result,encoding="utf8")
    verify_approach(game,mapping,approach)
    # The builder consumes an exact schema marker in its working copy only.
    # This is not a release receipt; no external installer can see the fixture.
    marker=game/migration.INSTALL
    need(not marker.exists(),"unexpected existing install")
    marker.write_text(json.dumps({"maps":mapping,"content_stage":"K06_APPROACH","lab_only":True}),encoding="utf8")
    sentinel=game/services.SAVE
    sentinel.parent.mkdir(parents=True,exist_ok=True)
    with sentinel.open("xb") as s:
        s.write(b"test save marker; not actual game data")
    cfg=game/"mkxp.json"
    config=jsonc(cfg.read_text(encoding="utf-8-sig"))
    pilot_doc=json.loads((game/"Kanto pilot.json").read_text(encoding="utf8"))
    need(pilot_doc["save_app"]==config.get("dataPathApp")=="Kanto Piloto" and
         pilot_doc["save_org"]==config.get("dataPathOrg")==ISOLATED_ORG,
         "unexpected source profile; cannot assign a new QA save namespace")
    config.pop("dataPathApp")
    config.pop("dataPathOrg")
    cfg.write_text(isolated_config(json.dumps(config),migration.CI_PROFILE),encoding="utf8")
    need(save_namespace_valid(game,migration.CI_PROFILE),"isolated profile refused")
    service_report=audit_k06_celadon_services.summarize(source,kdoc)
    legacy_slots=services.CANDIDATES
    def lab_verify(path):
        return verify_approach(path,mapping,approach)
    with patch.object(services,"CANDIDATES",new),patch.object(services,"verify_native_graph",lab_verify):
        report=services.stage_services(source,game,target,service_report)
    need(services.CANDIDATES==legacy_slots,"legacy allocator escaped isolated operation")
    infos,all_maps=inventory(target)
    expected={**mapping,**new}
    after={int(k):v for k,v in json.loads((target/migration.INSTALL).read_text(encoding="utf8"))["maps"].items()}
    need(expected==after and set(infos)==set(all_maps)==set(oldinfos)|set(new.values()),"K06 expected inventory differs")
    need(all(infos[mid]==row for mid,row in oldinfos.items()),"existing index entry changed")
    owned=set(mapping.values())|set(new.values())
    for sid,mid in expected.items():
        _,pending,_=inspect_commands(sid,load(all_maps[mid]),{i:i for i in owned},set(infos)-owned)
        need(not pending,"an active transfer lacks a verified destination")
    result_doc={"marker":MARKER,"total_candidate_maps":182,"base_maps_preserved":207,
        "new_services_maps":new,"approach_source_maps":list(approach.APPROACH),
        "services":report,"scope":"structural isolated only; not compiled or release"}
    receipt.write_text(json.dumps(result_doc,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print(f"182 remapped; K06 approach {len(approach.APPROACH)} maps and original Celadon services 4 new maps")
    print(MARKER)

if __name__=="__main__":
    run(*(Path(x) for x in sys.argv[1:]))
