"""Owner-dependent Kanto ID migration proof for anonymous synthetic slots only."""
import hashlib
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase, main

from kanto_remap_audit import ROOT
from migration import VERSION, digest, install, migrate_model, rollback
from projection import Projection, Source
from registry import RegistryError, SCHEMA

PINS={
  "scripts/regions/audit_k06_celadon_services.py":"41a115b0645a0dec9375ed73997358eba5a3077f",
  "scripts/regions/build_k06_celadon_services.py":"69ecf408661c0b7f7e0a5e4dd833d48a4103331e",
  "scripts/regions/k04_corridor.py":"70feae25f263e6ab6a9f8958fbe8ade136d12340",
}
OLD_REV="1fc0449bfab86b855fddb0f15042e683b64bcacb"
PROFILE_K06="kanto_k06_fixture"
PROFILE_K04="kanto_k04_fixture"
MARKER="MAPID_KANTO_KR03A_OWNER_SCOPED_SYNTHETIC_SAVE_OK"

def need(arg,msg):
    if not arg:
        raise RegistryError(msg)

def wire(obj):
    return (json.dumps(obj,sort_keys=True,ensure_ascii=False)+"\n").encode("utf-8")

def pins():
    for path,sha in PINS.items():
        raw=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
        ident=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        need(ident==sha,f"contrato de autoria mudou: {path}")

def fixture_data():
    pins()
    k=lambda slug:f"kanto:frlg:{slug}"
    data=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf-8"))
    rooms=data["supplements"]["k06_celadon_services"]["maps"]
    need(rooms[k("celadon_diner")]=={"source_id":125,"legacy_k06_only_id":276,"candidate_id":598} and
         data["maps"][k("route_9")]["candidate_id"]==347 and
         data["maps"][k("pallet_town")]["candidate_id"]==276,"controle de colisão mudou")
    keys={k("celadon_diner"):598,k("route_9"):347,k("rock_tunnel_center"):349,k("pallet_town"):276}
    need(keys[k("rock_tunnel_center")]==data["maps"][k("rock_tunnel_center")]["candidate_id"],
         "controle de respawn mudou")
    fixture={"schema":SCHEMA,"maps":{key:{"owner":"kanto","id":id_,"state":"occupied",
               "evidence":"kr03a:synthetic-only","history":[["reserved","kr03a:proposal"],["occupied","kr03a:synthetic-only"]]}
               for key,id_ in keys.items()},"quarantine":{}}
    aliases=[(Source(PROFILE_K06,OLD_REV,276),k("celadon_diner"))]
    for profile in (PROFILE_K06,PROFILE_K04):
        aliases.extend([(Source(profile,OLD_REV,604),k("route_9")),
                        (Source(profile,OLD_REV,606),k("rock_tunnel_center"))])
    return Projection(fixture,aliases)

def legacy(profile):
    return {"schema":VERSION,"profile":profile,"revision":OLD_REV,
       "positions":{"current":[276,6,9] if profile==PROFILE_K06 else [604,12,20],"healing":[606,7,8]},
       "self_switches":[[276,1,"A",True] if profile==PROFILE_K06 else [604,2,"A",True]],
       "state":{"trainer":"anonymous","play_seconds":47,"bag":{"POTION":2}}}

def receipt_for(raw, profile):
    # These receipts describe fake inputs only. No live profile has authority here.
    return {"format":"kr03a-synthetic-receipt","profile":profile,"revision":OLD_REV,"slot_sha256":digest(raw)}

def model(raw, receipt, projection):
    data=json.loads(raw)
    need(isinstance(receipt,dict) and set(receipt)=={"format","profile","revision","slot_sha256"} and
         receipt["format"]=="kr03a-synthetic-receipt" and receipt["slot_sha256"]==digest(raw),"missing or mismatched fixture receipt")
    profile=receipt["profile"]
    need(profile in (PROFILE_K06,PROFILE_K04) and receipt["revision"]==OLD_REV,"fixture owner/revision not approved")
    if data.get("profile")=="extended_lab":
        need(data.get("source")==[profile,OLD_REV] and data.get("schema")==VERSION,"mismatched candidate provenance")
        expected=migrate_model(legacy(profile),projection,profile,OLD_REV,
            {(276,6,9),(604,12,20),(606,7,8)})
        need(data==expected,"candidate contents do not match the synthetic witness")
        return raw
    # Synthetic position 604 uses a fixture coordinate; no native passability claim.
    migrated=migrate_model(data,projection,profile,OLD_REV,
        {(276,6,9),(604,12,20),(606,7,8)})
    return wire(migrated)

class OwnerScopedSave(TestCase):
    def setUp(self):
        self.prj=fixture_data()
    def result(self,profile):
        raw=wire(legacy(profile))
        return raw,model(raw,receipt_for(raw,profile),self.prj)
    def test_276_diner_never_becomes_candidate_pallet(self):
        raw,dst=self.result(PROFILE_K06)
        converted=json.loads(dst)
        self.assertEqual(converted["positions"]["current"],[598,6,9])
        self.assertEqual(converted["positions"]["healing"],[349,7,8])
        self.assertEqual(converted["self_switches"],[[598,1,"A",True]])
        self.assertEqual(converted["state"],json.loads(raw)["state"])
        self.assertEqual(model(dst,receipt_for(dst,PROFILE_K06),self.prj),dst)
    def test_604_kanto_only_and_missing_or_wrong_receipt_do_not_touch_slot(self):
        raw,dst=self.result(PROFILE_K04)
        self.assertEqual(json.loads(dst)["positions"]["current"],[347,12,20])
        for receipt in (None, receipt_for(raw,"johto_preview"),receipt_for(raw,PROFILE_K06),
                        dict(receipt_for(raw,PROFILE_K04),slot_sha256="0"*64)):
            with TemporaryDirectory(prefix="mapid-w06-model-") as path:
                folder=Path(path);slot=folder/"synthetic.save";slot.write_bytes(raw)
                with self.assertRaises(RegistryError):
                    model(slot.read_bytes(),receipt,self.prj)
                self.assertEqual(slot.read_bytes(),raw)
                self.assertEqual(sorted(f.name for f in folder.iterdir()),["synthetic.save"])
    def test_transaction_interruption_and_exact_rollback(self):
        raw,dst=self.result(PROFILE_K06)
        for phase,candidate in (("before_publish",raw),("after_publish",dst)):
            with TemporaryDirectory(prefix="mapid-w06-model-") as path:
                folder=Path(path);slot=folder/"synthetic.save";slot.write_bytes(raw)
                (folder/".mapid-lab-synthetic").write_text(VERSION)
                def interrupt(step):
                    if step==phase:
                        raise InterruptedError(step)
                with self.assertRaises(InterruptedError):
                    install(folder,digest(raw),dst,interrupt)
                self.assertEqual(slot.read_bytes(),candidate)
                self.assertEqual((folder/"synthetic.backup").read_bytes(),raw)
                rollback(folder)
                self.assertEqual(slot.read_bytes(),raw)
    def test_already_migrated_receipt_cannot_bless_changed_candidate(self):
        _,dst=self.result(PROFILE_K06)
        invalid=json.loads(dst);invalid["positions"]["current"][0]=276
        wrong=wire(invalid)
        with self.assertRaises(RegistryError):
            model(wrong,receipt_for(wrong,PROFILE_K06),self.prj)

if __name__=="__main__":
    if not main(exit=False,verbosity=2).result.wasSuccessful():
        raise SystemExit(1)
    print(MARKER)
