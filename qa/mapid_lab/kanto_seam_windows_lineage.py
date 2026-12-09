"""Read-only map provenance inside an authorized isolated Windows recipe."""
import json
import os
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

ID="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
WORKFLOW_REF=ID+"/.github/workflows/mapid-kanto-seam-lineage-windows.yml@refs/heads/qa/mapid-kanto-route-load-native"
MID=(348,352)
START={348:"6ee51c655958abe142d4076ac6f74c07511a8366b57adf064989fc6fd24e585d",
       352:"7fcd307ca022db6c352c44de811d44b481fe860ac015ace41ec90bfd7560eb32"}

def require(ok,error):
    if not ok:raise ValueError(error)

def sha(b):return sha256(b).hexdigest()

def capture(runtime):
    from scripts.mapid_windows import deployment as d
    from server.ruby_marshal import loads
    from scripts.regions.stage import serialize
    from scripts.regions.build_johto_events import EVENT_CLASSES
    runtime=d.all_parents(runtime).resolve(strict=True)
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(runtime.is_relative_to(root/"kqa"),"lineage input escaped owned runner workspace")
    data=d.all_parents(runtime/"Data")
    result={}
    for mid in MID:
        file=d.all_parents(data/f"Map{mid}.rxdata")
        require(file.is_file() and file.stat().st_size<8_000_000,"map missing or oversized")
        raw=file.read_bytes()
        obj=loads(raw)
        require(obj.name=="RPG::Map","unexpected world map")
        attrs=obj.attrs
        grid=attrs["@data"].data
        fields={}
        for key,val in attrs.items():
            try:
                fields[key]=sha(serialize(val,EVENT_CLASSES))
            except (ValueError,TypeError,AttributeError,UnicodeError,OverflowError):
                fields[key]=None  # unknown is not equality; keep it explicit
        bgm=attrs["@bgm"].attrs
        result[mid]={"raw":sha(raw),"grid":sha(grid),"fields":fields,"event_count":len(attrs["@events"]),
            "dimensions":[attrs["@width"],attrs["@height"]],"tileset":attrs["@tileset_id"],
            "plays_bgm":attrs["@autoplay_bgm"] is True,"has_bgm_name":bool(bgm["@name"])}
    return result

def main(project,tmp,git,mesa,revision):
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REPOSITORY")==ID and
            os.getenv("GITHUB_WORKFLOW_REF")==WORKFLOW_REF and
            os.getenv("BLUE_MAPID_KANTO_ROUTE_NATIVE_AUTHORIZED")=="0","owned diagnostic only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(project==Path.cwd().resolve() and project.is_relative_to(root/"kqa") and
            tmp==project.parent/"scratch" and not (tmp/"kanto-seam-lineage.json").exists(),
            "unexpected readback scope")
    sys.path[:0]=[str(project),str(project/"qa/mapid_lab"),str(project/"scripts/regions")]
    from scripts.mapid_windows import physical_prologue_release as m
    from scripts.mapid_windows import stage_checkout
    require(Path(m.__file__).resolve().is_relative_to(project) and
            Path(stage_checkout.__file__).resolve().is_relative_to(project),
            "candidate recipe escaped checked-out inputs")
    fixture=runpy.run_path(str(Path(__file__).with_name("kanto_playtest_windows_stage.py")))
    phases={}
    old_stage,old_compose,old_finish=stage_checkout.stage_recipe,m.compose_verified_baseline,m.finish_prepared

    def capture_stage(*a,**k):
        ret=old_stage(*a,**k)
        phases["kanto-182"]=capture(project/".blue-work/kanto-mapid-reindexed-182")
        return ret

    def capture_join(*a,**k):
        game,baseline=old_compose(*a,**k)
        phases["joined-990"]=capture(game)
        return game,baseline

    def capture_finish(game,*a,**k):
        phases["before-compiler-991"]=capture(game)
        completed=old_finish(game,*a,**k)
        phases["after-compiler-991"]=capture(completed)
        return completed

    with patch.object(stage_checkout,"stage_recipe",capture_stage), \
         patch.object(m,"compose_verified_baseline",capture_join), \
         patch.object(m,"finish_prepared",capture_finish):
        fixture["build"](project,tmp,git,mesa,revision)
    dep=fixture["canonical_deployment"](root)/"versions"/revision/"runtime"
    phases["sealed"]=capture(dep)
    require(list(phases)==["kanto-182","joined-990","before-compiler-991","after-compiler-991","sealed"],
            "missing compiler boundary")
    require(phases["after-compiler-991"]==phases["sealed"],"deployment changed compiler output")
    changed={}
    for prev,nxt in zip(phases,tuple(phases)[1:]):
        span={}
        for mid in MID:
            a,b=phases[prev][mid],phases[nxt][mid]
            span[mid]={"raw_changed":a["raw"]!=b["raw"],"grid_changed":a["grid"]!=b["grid"],
                       "changed_record_fields":sorted(k for k in set(a["fields"])|set(b["fields"])
                           if a["fields"].get(k)!=b["fields"].get(k)),
                       "unknown_record_fields":sorted(k for k in set(a["fields"])|set(b["fields"])
                           if a["fields"].get(k) is None or b["fields"].get(k) is None)}
        changed[prev+" -> "+nxt]=span
    doc={"revision":revision,"staged_matches_reference":{mid:phases["kanto-182"][mid]["raw"]==START[mid]
            for mid in MID},"lineage":phases,"changed":changed,"started_campaign":False,"published":False}
    with (tmp/"kanto-seam-lineage.json").open("x",encoding="utf-8") as f:
        f.write(json.dumps(doc,sort_keys=True)+"\n")
    print("MAPID_KANTO_WINDOWS_PHASE_READBACK_OK "+json.dumps(doc,sort_keys=True),flush=True)

if __name__=="__main__":
    require(len(sys.argv)==6,"unexpected diagnostic arguments")
    main(*(Path(v).resolve(strict=True) for v in sys.argv[1:5]),sys.argv[5])
