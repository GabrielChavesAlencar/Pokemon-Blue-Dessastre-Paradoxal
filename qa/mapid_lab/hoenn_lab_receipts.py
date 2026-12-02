"""HR02a: test two anonymous Hoenn legacy allocations; never read real saves."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from hoenn_lab_inventory import QA, ROOT, REV, read_entries
from migration import VERSION, digest, install, migrate_model, rollback
from projection import Projection, Source
from registry import RegistryError, parse, transition

SCHEMA = "hoenn-hr02a-synthetic-v1"
ROUTE = {144:"hoenn:route_124_surface",257:"hoenn:route_124_bottom"}
ALLOCATIONS = {"hoenn_fixture_a":{144:818,257:910},
               "hoenn_fixture_b":{144:830,257:911}}
FOREIGN = {801:{"owner":"sinnoh","label":"readonly_fixture"},
           905:{"owner":"sinnoh","label":"readonly_fixture_b"}}
GENERATED = {140,142,164,196,256,264}


def expect(condition, cause):
    if not condition:
        raise RegistryError(cause)


def raw(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")


def projection(profile, allocation):
    model=deepcopy(parse((QA/"extended_registry.json").read_bytes()))
    for src,dst in ((144,2002),(257,2003)):
        key=ROUTE[src]
        expect(model["maps"][key]["id"]==dst and model["maps"][key]["state"]=="reserved","wrong fixture namespace")
        transition(model,key,"occupied","hr02a:synthetic-only")
    return Projection(model,[(Source(profile,REV,n),ROUTE[src]) for src,n in allocation.items()])


def fixture(profile):
    allocation = ALLOCATIONS[profile]
    index = {**FOREIGN,**{dest:{"owner":"hoenn","source":src} for src,dest in allocation.items()}}
    old = raw({"schema":VERSION,"profile":profile,"revision":REV,
               "positions":{"current":[allocation[257],11,13],"dive":[allocation[144],11,13]},
               "self_switches":[[allocation[144],1,"A",True]],
               "state":{"bag":{"POTION":2},"play_seconds":77}})
    layout=raw(index)
    proof={"schema":SCHEMA,"profile":profile,"source_revision":REV,"allocation":allocation,
           "index_sha256":digest(layout),"save_sha256":digest(old)}
    return old,layout,proof


def migrate(old,layout,proof):
    expect(isinstance(proof,dict) and set(proof)=={"schema","profile","source_revision","allocation",
           "index_sha256","save_sha256"},"missing scoped synthetic receipt")
    profile=proof["profile"]
    expect(proof["schema"]==SCHEMA and proof["source_revision"]==REV and profile in ALLOCATIONS and
           proof["save_sha256"]==digest(old) and proof["index_sha256"]==digest(layout),
           "unverified source/profile/slot")
    owned=ALLOCATIONS[profile]
    expect(proof["allocation"]==owned and len(set(owned.values()))==2 and
           all(700<=n<=999 and n not in FOREIGN for n in owned.values()),"foreign or noncanonical allocation")
    expect(layout==raw({**FOREIGN,**{dst:{"owner":"hoenn","source":src} for src,dst in owned.items()}}),
           "exact per-install index ownership did not verify")
    prj=projection(profile,owned)
    verified_positions={(n,11,13) for n in owned.values()}
    result=migrate_model(json.loads(old),prj,profile,REV,verified_positions)
    expect(result["positions"]=={"current":[2003,11,13],"dive":[2002,11,13]} and
           result["self_switches"]==[[2002,1,"A",True]],"wrong synthetic destination")
    new={**FOREIGN,2002:{"owner":"hoenn","source":144},2003:{"owner":"hoenn","source":257}}
    expect(all(new[i]==v for i,v in FOREIGN.items()),"foreign rows changed in new model")
    return raw(result),raw(new)


class ReceiptsQA(TestCase):
    def test_catalog_reconciles_every_generated_key(self):
        _,donor=read_entries()
        c=json.loads((ROOT/"data/regions/hoenn-map-catalog.json").read_text(encoding="utf8"))
        keys=c["revisions"][str(c["active_revision"])]
        self.assertEqual((c["source_commit"],c["active_revision"],len(keys),len(set(keys))),(REV,9,211,211))
        self.assertTrue(donor<=set(keys))
        self.assertEqual(set(keys)-donor,GENERATED)
        self.assertIn(257,donor)

    def test_different_legacy_allocations_same_extended_position(self):
        source_a,idx_a,pa=fixture("hoenn_fixture_a")
        source_b,idx_b,pb=fixture("hoenn_fixture_b")
        out_a,model_a=migrate(source_a,idx_a,pa)
        out_b,model_b=migrate(source_b,idx_b,pb)
        self.assertNotEqual(idx_a,idx_b)
        self.assertEqual(model_a,model_b)
        merged=json.loads(model_a)
        self.assertEqual({i:merged[str(i)] for i in FOREIGN},FOREIGN)
        x,y=json.loads(out_a),json.loads(out_b)
        self.assertNotEqual(x.pop("source"),y.pop("source"))
        self.assertEqual(x,y)

    def test_mixed_or_foreign_receipt_refused_without_write(self):
        old,idx,proof=fixture("hoenn_fixture_b")
        _,_,other=fixture("hoenn_fixture_a")
        altered=json.loads(idx)
        altered["830"]={"owner":"sinnoh","label":"foreign_overlapping"}
        changed=raw(altered)
        rebound=dict(proof,index_sha256=digest(changed))
        with TemporaryDirectory(prefix="mapid-w06-model-") as base:
            slot=Path(base)/"synthetic.save"
            slot.write_bytes(old)
            for index,p in [(idx,None),(idx,other),(idx,dict(proof,source_revision="0"*40)),(changed,rebound)]:
                with self.subTest(p=p):
                    with self.assertRaises(RegistryError):
                        migrate(slot.read_bytes(),index,p)
                    self.assertEqual(slot.read_bytes(),old)
                    self.assertEqual(list(Path(base).iterdir()),[slot])

    def test_interrupt_and_rollback_keep_index_and_original_save(self):
        old,idx,proof=fixture("hoenn_fixture_a")
        new,_=migrate(old,idx,proof)
        for phase,expected in (("before_publish",old),("after_publish",new)):
            with TemporaryDirectory(prefix="mapid-w06-model-") as p:
                folder=Path(p)
                slot=folder/"synthetic.save"
                stored_index=folder/"index.json"
                slot.write_bytes(old)
                stored_index.write_bytes(idx)
                (folder/".mapid-lab-synthetic").write_text(VERSION)
                def fail(spot):
                    if spot==phase:
                        raise InterruptedError(spot)
                with self.assertRaises(InterruptedError):
                    install(folder,digest(old),new,fail)
                self.assertEqual(slot.read_bytes(),expected)
                rollback(folder)
                self.assertEqual(slot.read_bytes(),old)
                self.assertEqual(stored_index.read_bytes(),idx)


if __name__=="__main__":
    if not main(exit=False,verbosity=2).result.wasSuccessful():
        raise SystemExit(1)
    print("MAPID_HOENN_HR02A_TWO_FIXTURE_RECEIPTS_CATALOG_OK")
