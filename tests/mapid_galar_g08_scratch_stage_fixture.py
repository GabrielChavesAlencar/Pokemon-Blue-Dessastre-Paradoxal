from hashlib import sha256
from pathlib import Path
import json,os,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa/mapid_lab"))
from galar_g08_windows_candidate_gate import AUTHOR_PHASES,digest,make_plan
from galar_g08_windows_scratch_stage import stage

def sha(data):return sha256(data).hexdigest()
base_data=b"fixed existing candidate data"
new_data=b"new galar candidate data"
fixture_save=b"unrelated sample, must not be copied or changed"
with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as work:
    root=Path(work).resolve()
    base,cache=root/"base",root/"objects"
    (base/"Data").mkdir(parents=True)
    cache.mkdir()
    (base/"Data/Map7013.rxdata").write_bytes(base_data)
    (base/"Game.rxdata").write_bytes(fixture_save)
    payload=cache/sha(new_data)
    payload.write_bytes(new_data)
    authored={p:{"head":"a"*40,"source_sha256":"b"*64,"scope":"galar-windows"} for p in AUTHOR_PHASES}
    plan=make_plan(base={"platform":"MapID-Windows","revision":"d"*40,"sha256":"a"*64,
                "files":{"Data/Map7013.rxdata":sha(base_data)}},
         requested={"Data/Map7013.rxdata":{"phase":"G03","sha256":sha(new_data),"bytes":len(new_data),"kind":"galar_map"}},
         programmed=authored,previous_owned={"Data/Map7013.rxdata":sha(base_data)},
         authenticate_previous=lambda *_:True,map_registry={7013:{"owner":"galar","state":"candidate"}},
         catalog_assertion={},cache={sha(new_data):{"sha256":sha(new_data),"bytes":len(new_data),"verified":True}})
    out=root/"staged"
    result=stage(plan=plan,base_root=base,cache_root=cache,output=out)
    assert not result["base_changed"] and not result["installed"] and not result["published"] and not result["user_saves_touched"]
    assert (out/"candidate/Data/Map7013.rxdata").read_bytes()==new_data
    assert (out/"rollback/Data/Map7013.rxdata").read_bytes()==base_data
    assert not (out/"candidate/Game.rxdata").exists() and not (out/"rollback/Game.rxdata").exists()
    assert (base/"Data/Map7013.rxdata").read_bytes()==base_data and (base/"Game.rxdata").read_bytes()==fixture_save
    def reject(expected,**diff):
        opts=dict(plan=plan,base_root=base,cache_root=cache,output=root/"negative")
        try:stage(**{**opts,**diff})
        except ValueError as e:assert expected in str(e)
        else:raise AssertionError("accepted "+expected)
    reject("overwrite",output=out)
    spoof={**plan,"changed":{"Game.rxdata":plan["changed"]["Data/Map7013.rxdata"]},
           "rollback":{"Game.rxdata":plan["rollback"]["Data/Map7013.rxdata"]}}
    spoof["plan_sha256"]=digest({k:v for k,v in spoof.items() if k!="plan_sha256"})
    reject("forbidden",plan=spoof)
    payload.write_bytes(b"wrong")
    reject("cached payload")
    assert not (root/"negative").exists()
print("MAPID_GALAR_G08_SCRATCH_DELTA_ROLLBACK_FIXTURE_OK native=false installer=false")
