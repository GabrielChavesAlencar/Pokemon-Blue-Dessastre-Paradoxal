"""Pure-delta inverse test, never opens an installed game or a saved game."""
from hashlib import sha256
from pathlib import Path
import json,os,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa/mapid_lab"))
from galar_g08_windows_candidate_gate import AUTHOR_PHASES,digest,make_plan
from galar_g08_windows_scratch_stage import stage
from galar_g08_windows_rollback_rehearsal import rehearse,REPORT,PROOF,sha_file

def h(b):return sha256(b).hexdigest()
with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as name:
    work=Path(name).resolve()
    base=work/"base"; (base/"Data").mkdir(parents=True)
    cache=work/"cache"; cache.mkdir()
    old_galar="Data/Map7013.rxdata";new_galar="Data/Map7014.rxdata";other="Data/Map347.rxdata"
    catalog="Data/MapInfos.rxdata"
    old={old_galar:b"existing Galar role",other:b"immutable Kanto route",catalog:b"existing shared catalog"}
    for k,v in old.items():(base/k).write_bytes(v)
    # Sentinel is deliberately never opened by either implementation.
    (base/"Game.rxdata").write_bytes(b"fixture-only sentinel outside allowed map paths")
    replacement=b"new verified Galar role"
    shared=b"typed merge preserving the older indexed rows"
    (cache/h(replacement)).write_bytes(replacement);(cache/h(shared)).write_bytes(shared)
    cache_info={h(x):{"verified":True,"sha256":h(x),"bytes":len(x)} for x in (replacement,shared)}
    req={old_galar:{"phase":"G03","kind":"galar_map","sha256":h(replacement),"bytes":len(replacement)},
         new_galar:{"phase":"G03","kind":"galar_map","sha256":h(replacement),"bytes":len(replacement)},
         catalog:{"phase":"G01B","kind":"catalog_merge","sha256":h(shared),"bytes":len(shared)}}
    plan=make_plan(base={"platform":"MapID-Windows","revision":"d"*40,"sha256":"a"*64,"files":{k:h(v) for k,v in old.items()}},
       requested=req,programmed={p:{"head":"b"*40,"source_sha256":"c"*64,"scope":"galar-windows"} for p in AUTHOR_PHASES},
       previous_owned={old_galar:h(old[old_galar])},authenticate_previous=lambda *_:True,
       map_registry={7013:{"owner":"galar","state":"active"},7014:{"owner":"galar","state":"reserved"}},
       catalog_assertion={catalog:{"base":h(old[catalog]),"merged":h(shared),"protected_before":"f"*64,
                                 "protected_after":"f"*64,"only_galar_rows_added":True}},cache=cache_info)
    staging=work/"prepared"
    stage(plan=plan,base_root=base,cache_root=cache,output=staging)
    expected={other:h(old[other])}
    output=work/"inverse-proof"
    result=rehearse(plan=plan,base_root=base,staged_root=staging,protected=expected,output=output)
    assert set(f.name for f in output.iterdir())=={REPORT} and json.loads((output/REPORT).read_bytes())==result
    assert result["applied_in_shadow"]==3 and result["restored_preimages"]==2 and result["removed_new"]==1 and result["protected_maps"]==1
    assert result["rollback_sha256"]==digest({old_galar:h(old[old_galar]),catalog:h(old[catalog])})
    assert result["forward_sha256"]==digest({old_galar:h(replacement),new_galar:h(replacement),catalog:h(shared)})
    assert result["protected_sha256"]==digest(expected) and result["staged_input_receipt_sha256"]==sha_file(staging/PROOF)
    assert all(result[k] is False for k in ("native","installer","installed","published","user_saves_touched"))
    assert all((base/k).read_bytes()==v for k,v in old.items()) and not (base/new_galar).exists()
    assert not (staging/"candidate/Game.rxdata").exists() and not (output/"Game.rxdata").exists()
    def reject(expected,**diff):
        out=work/"not-published"
        args=dict(plan=plan,base_root=base,staged_root=staging,protected={other:h(old[other])},output=out)
        try:rehearse(**{**args,**diff})
        except ValueError as e:assert expected in str(e),(expected,str(e))
        else:raise AssertionError("accepted "+expected)
        assert not out.exists()
    reject("overlap",output=staging/"inside")
    reject("never a save",protected={"Game.rxdata":"f"*64})
    reject("approved base",protected={other:"e"*64})
    extra=staging/"candidate/Data/extra"
    extra.write_bytes(b"out-of-receipt file")
    reject("unexpected stage")
    extra.unlink()
    rp=staging/"rollback"/catalog
    rp.write_bytes(b"wrong preimage")
    reject("rollback payload")
    rp.write_bytes(old[catalog])
    cp=staging/"candidate"/old_galar
    cp.write_bytes(b"wrong candidate")
    reject("what was approved")
    cp.write_bytes(replacement)
    manifest=staging/PROOF
    origin=manifest.read_bytes()
    row=json.loads(origin); row["files"]=999
    manifest.write_text(json.dumps(row))
    reject("verified detached stage")
    manifest.write_bytes(origin)
    assert all((base/k).read_bytes()==v for k,v in old.items())
if len(sys.argv)==2:
    destination=Path(sys.argv[1])
    assert destination.parent.resolve()==Path(os.environ["RUNNER_TEMP"]).resolve() and not destination.exists() and not destination.is_symlink()
    destination.write_text(json.dumps(result,sort_keys=True)+"\n",encoding="utf-8")
print("MAPID_GALAR_G08_ROLLBACK_REHEARSAL_SOURCE_OK changed=3 restored=2 removed_new=1 protected_unchanged=1 native=false installer=false")
