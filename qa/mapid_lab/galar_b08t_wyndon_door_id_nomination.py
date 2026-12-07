"""Non-allocating first-open-slot preflight for the public Wyndon door.

The two observed gaps are *nominations* from a pinned ledger, not ownership
or evidence that a Windows/Android/user profile lacks these IDs. No game root,
MapInfos, allocation function, numeric transfer parameters or save is used.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

import galar_b08s_wyndon_public_foyer_door as door
from galar_postwick_pilot import check
from registry import BLOCKS, KEY, parse, validate

HERE=Path(__file__).resolve().parent
DOC=HERE/"galar_b08t_wyndon_door_id_nomination.json"
LEDGER="0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"
CATALOG="a6c3296fcc600c159f27a3f0a4a2b481180a763c"
CENTRAL="ac11c27c9d3a78809742d1df4b1ae3a47022bafa"
K=("galar:swsh:wyndon_stadium_forecourt","galar:swsh:wyndon_stadium_public_foyer")
REFS=(("galar:swsh:wyndon",7010),("galar:swsh:wyndon_stadium",7036))
SLOTS=(7098,7099)
EXPECT={
  "choose_exact_integration_profile_and_revision",
  "check_that_profiles_MapInfos_files_PBS_transfers_and_ownership_receipts",
  "refresh_central_registry_and_concurrent_PR_claims",
}
NEVER={"east_residential_shard","pokemon_center","reception_counter_service","interior_registration",
       "semifinals_or_finals","locker","pitch","hop","windows","android"}


def pinned(path,expected):
    raw=path.read_bytes()
    check(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==expected,"pinned ledger, catalog or central register drift")
    return raw


def preflight(doc,reg,cat):
    check(set(doc)=={"schema","scope","state","allocation_allowed","enabled","destination_profile","snapshots",
                    "named_area_references","candidates","public_door","mandatory_separate_before_reservation",
                    "mandatory_separate_before_activation","always_excluded"} and
          (doc["schema"],doc["scope"],doc["state"])==("blue-galar-wyndon-door-id-nomination-v1",
          "detached_symbolic_qa_only","proposed_unreserved") and doc["allocation_allowed"] is False and
          doc["enabled"] is False and doc["destination_profile"] is None,
          "no named or live profile is authorized; this manifest cannot allocate")
    check(set(doc["mandatory_separate_before_reservation"])==EXPECT and
          set(doc["mandatory_separate_before_activation"])=={"central_ownership_review",
            "native_reciprocal_traversal_and_safe_resume"} and set(doc["always_excluded"])==NEVER,
          "ownership, MapInfos, and excluded interiors must stay blocked")
    taken=validate(reg)
    # The project allocator's ordered candidates, but without using its
    # reserve/edit APIs; retired records also count as occupied here.
    a,b=BLOCKS["galar"]
    blocked=set(taken)|{int(k) for k in reg["quarantine"]}
    cat_keys={r["key"] for r in cat["maps"]}
    cat_ids={r["id"] for r in cat["maps"]}
    check(len(cat_keys)==len(cat_ids)==len(cat["maps"]),"catalog collision")
    check(doc["named_area_references"]==[
          {"key":k,"id":i,"catalog_state":"reference_only"} for k,i in REFS] and all(
          taken.get(i)==k and reg["maps"][k]["state"]=="reserved" and
          [v["state"] for v in cat["maps"] if v["id"]==i and v["key"]==k]==["reference_only"] for k,i in REFS),
          "protected named-area records are not physical shards")
    check((a,b)==(7000,7999) and all(KEY.fullmatch(k) and k not in cat_keys and k not in reg["maps"] for k in K)
          and not (set(SLOTS)&(blocked|cat_ids)),"candidate collision, quarantine or premature allocation")
    first_two=tuple(n for n in range(a,b+1) if n not in blocked|cat_ids)[:2]
    check(first_two==SLOTS,"first open slots differ from the reviewed ledger snapshot")
    check(len(doc["candidates"])==2 and len(doc["public_door"])==2,"two candidates and two directions required")
    for i,candidate in enumerate(doc["candidates"]):
        check(set(candidate)=={"key","spare_slot_at_pinned_snapshot","state","named_area_reference","size","palette_role",
                              "sealed_source_sha256","donor_original_map_id"} and
              (candidate["key"],candidate["spare_slot_at_pinned_snapshot"],candidate["state"],candidate["named_area_reference"],
               tuple(candidate["size"]),candidate["palette_role"],candidate["donor_original_map_id"])==
              (K[i],SLOTS[i],"proposed_unreserved",7036,door.MAPS[i],("Kanto Outside","Kanto Interior")[i],None) and
              type(candidate["spare_slot_at_pinned_snapshot"]) is int,"wrong candidate key, provenance or proposed slot")
        transfer=doc["public_door"][i]
        check(transfer=={"from":K[i],"touch":list(door.ENDOORS[i]),"to":K[1-i],"arrival":list(door.LAND[1-i]),
              "arrival_facing":door.FACING[1-i],"mode":"symbolic_player_touch"},
              "only symbolic public transfer, never a named ID or automatic intake")
    return first_two


def certify(doc,reg,cat):
    before=json.dumps(reg,sort_keys=True)
    slots=preflight(doc,reg,cat)
    actual=door.proof()
    check(actual["sealed_geometry_sha256"]==tuple(r["sealed_source_sha256"] for r in doc["candidates"]) and
          actual["actual_ids"] is None and actual["synthetic_events_roundtripped"]==2 and
          actual["reciprocal_and_no_landing_retrigger"] and actual["active_transfers"]==0,
          "source geometry or synthetic departure/return proof differs")
    check(before==json.dumps(reg,sort_keys=True),"preflight must not write registry state")
    check(doc["snapshots"]=={"main": "11f8c81700e617dc778f5730cd1f686ac5196dfb","central_doc_blob": "ac11c27c9d3a78809742d1df4b1ae3a47022bafa","extended_registry_blob": "0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11","galar_catalog_blob": "a6c3296fcc600c159f27a3f0a4a2b481180a763c","relevant_open_prs": {"473": "0f9d9dbe697c1ad035971ab6866761e6c048d9b2","498": "bc89f1e859d751380f5067187e7917de33d26aaf","499": "64a704eb0d38c9b36701508f7921c5c77eb18fc4","500": "d5cb634677db1fe102b3b1020b3fe348e646b76f"},"door_proof_head": "c9a71533500127026a9a03f75550447a8c4ad7e5","door_proof_run": 47832400174} and
          len({i for i in validate(reg) if 7000<=i<=7097})==98,
          "central snapshot evidence differs")
    return {"marker":"MAPID_GALAR_B08T_SYMBOLIC_NOMINATIONS_ONLY","nominated_unreserved":list(slots),
            "protected_named_area_references":[7010,7036],"reviewed_prior_galar_records":98,
            "exact_sealed_source_maps":2,"symbolic_door_directions":2,"destination_MapInfos_reviewed":False,
            "live_ownership_authorized":False,"registry_changed":False,"files_written":0,
            "map_ids_allocated":0,"active_transfers":0,"gameplay":False}


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads(DOC.read_bytes())
        cls.reg=parse(pinned(HERE/"extended_registry.json",LEDGER))
        cls.cat=json.loads(pinned(HERE/"galar_lab_candidate.json",CATALOG))
        pinned(HERE.parents[1]/"docs/MAPIDS_REGISTRO_CENTRAL.md",CENTRAL)

    def test_exact_proposal(self):
        self.assertEqual(certify(self.doc,self.reg,self.cat)["nominated_unreserved"],[7098,7099])

    def test_contested_quarantined_reserved_and_retired_slots_are_refused(self):
        for n in SLOTS:
            d=deepcopy(self.reg)
            d["quarantine"][str(n)]="audit:b08t_claim"
            with self.assertRaisesRegex(ValueError,"candidate collision"):
                preflight(self.doc,d,self.cat)
            for st in ("reserved","retired"):
                d=deepcopy(self.reg)
                row={"owner":"galar","id":n,"state":st,"evidence":"audit:b08t_claim",
                     "history":[["reserved","audit:b08t_claim"]]}
                if st=="retired":
                    row["history"].append(["retired","audit:b08t_claim"])
                d["maps"]["galar:swsh:contested"]=row
                with self.assertRaisesRegex(ValueError,"candidate collision"):
                    preflight(self.doc,d,self.cat)

    def test_no_authority_and_wrong_keys_or_transfers_fail_closed(self):
        for k,v in (("enabled",True),("allocation_allowed",True),("destination_profile","production")):
            with self.assertRaisesRegex(ValueError,"cannot allocate"):
                preflight({**self.doc,k:v},self.reg,self.cat)
        d=deepcopy(self.doc)
        d["public_door"][0]["to"]=7036
        with self.assertRaisesRegex(ValueError,"only symbolic"):
            preflight(d,self.reg,self.cat)
        d=deepcopy(self.doc)
        d["candidates"][0]["spare_slot_at_pinned_snapshot"]=7099
        with self.assertRaisesRegex(ValueError,"wrong candidate"):
            preflight(d,self.reg,self.cat)

    def test_catalog_conflict_or_ground_hash_drift_refused(self):
        cat=deepcopy(self.cat)
        cat["maps"].append({"key":"galar:swsh:contested","id":7099,"state":"reference_only"})
        with self.assertRaisesRegex(ValueError,"candidate collision"):
            preflight(self.doc,self.reg,cat)
        d=deepcopy(self.doc)
        d["candidates"][1]["sealed_source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"geometry"):
            certify(d,self.reg,self.cat)


if __name__=="__main__":
    Contract.setUpClass()
    print(json.dumps(certify(Contract.doc,Contract.reg,Contract.cat),sort_keys=True),flush=True)
    unittest.main(verbosity=2)
