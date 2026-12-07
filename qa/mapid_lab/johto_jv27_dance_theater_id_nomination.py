"""Collision check for a nomination only; never import or call reserve()."""
from copy import deepcopy
from hashlib import sha1
import json
from pathlib import Path
import re
import sys
import unittest

from registry import BLOCKS, KEY, parse, validate

Q=Path(__file__).resolve().parent
N=1075
K="johto:blue:ecruteak_dance_theater"
CITY="johto:author:map_084"
ELM="johto:elm_laboratory"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def read(path,pin):
    raw=path.read_bytes()
    need(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==pin,"exact provenance drift: "+path.name)
    return raw


def collision(doc,main,pending,cat):
    taken=validate(main)
    proposal=validate(pending)
    a,b=BLOCKS["johto"]
    allowed=doc["map_proposal"]
    need((a,b)==(1000,1999) and K.startswith("johto:") and KEY.fullmatch(K) and
         (allowed["owner"],allowed["key"],type(allowed["proposed_slot_post_elm_claim"]),
          allowed["proposed_slot_post_elm_claim"])==("johto",K,int,N) and N not in (1006,1074),
         "nomination must stay in its owner block and distinct from Ecruteak and Elm")
    taken_cat={r["id"]:r["key"] for r in cat["maps"]}
    need(len(taken_cat)==len(cat["maps"]) and taken_cat.get(1006)==CITY and
         taken.get(1006)==CITY==proposal.get(1006) and
         main["maps"][CITY]["state"]==pending["maps"][CITY]["state"]=="reserved",
         "Ecruteak city owner must not change")
    need(N not in set(taken)|set(proposal)|set(taken_cat) and
         str(N) not in main["quarantine"] and str(N) not in pending["quarantine"] and
         K not in set(main["maps"])|set(pending["maps"])|set(taken_cat.values()) and
         not any("dance_theater" in k or "dance theatre" in k for k in taken_cat.values()),
         "slot or proposed identity collides, is quarantined or already reserved")
    need(ELM not in main["maps"] and pending["maps"].get(ELM)==
         {"owner":"johto","id":1074,"state":"reserved","evidence":"elm:windows-47652496151",
          "history":[["reserved","elm:windows-47652496151"]]} and
         {k:v for k,v in pending["maps"].items() if k!=ELM}==main["maps"] and
         main["quarantine"]==pending["quarantine"],
         "the only reviewed unmerged change must preserve all owners and hold 1074 for Elm")
    excluded=set(taken)|set(proposal)|set(taken_cat)|{int(n) for n in main["quarantine"]}
    observed_next=next(n for n in range(a,b+1) if n not in excluded)
    main_next=next(n for n in range(a,b+1) if n not in taken and str(n) not in main["quarantine"])
    need((main_next,observed_next)==(1074,N) and sum(a<=n<=1073 for n in taken)==74,
         "allocator could consume Elm's unmerged claim or current coverage drifted")
    return observed_next


def inspect(doc,main,pending,cat):
    need((doc["schema"],doc["scope"],doc["status"])==
         ("blue-johto-dance-theater-nomination-v1","detached_johto_qa_only",
          "draft_not_reserved_missing_destination_index") and
         all(doc[k] is None for k in ("destination_profile","map_id")) and all(doc[k] is False for k in
         ("destination_index_verified","reservation_authorized","opening_authorized")),
         "no target authority; do not reserve, bind or open")
    need(doc["authority"]=={"main_commit":"11f8c81700e617dc778f5730cd1f686ac5196dfb","main_registry_blob":"0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11","main_central_policy_blob":"ac11c27c9d3a78809742d1df4b1ae3a47022bafa","lab_catalog_blob":"0190aff1fc0857c4eb5213c0441fedac1a172e16","elm_open_pr":500,"elm_head":"d5cb634677db1fe102b3b1020b3fe348e646b76f","elm_pending_registry_blob":"93f2cf0a423b2e22575d0f39006651b174f7d167","other_relevant_open_pr_heads":{"37":"617b480621b33ae89c9a9ffd5c7da2c0cd560609","448":"09509c5579b1e248d7783d05fac1d689205b7154","473":"0f9d9dbe697c1ad035971ab6866761e6c048d9b2"},"physical_elm_recipe":"4259be61ba7efaca4a01e0e9033450122eec4a25","elm_id_claim_must_be_resolved_first":True},"pinned policy/PR snapshot drift")
    need(doc["protected"]==[{"key":"johto:author:map_084","id":1006,"status":"reserved_city_reference_unchanged"},{"key":"johto:elm_laboratory","id":1074,"status":"active_recipe_claim_and_open_registry_pr_unchanged"}],"protected identity report changed")
    need(set(doc["required_before_reservation"])=={"named_target_profile_and_exact_recipe_revision","that_profiles_Data_MapInfos_rxdata_and_Map1006_Map1074_Map1075_file_inventory_and_digests","that_profiles_ownership_receipts_and_PBS_metadata_connections_and_script_transfer_references","latest_central_registry_quarantine_and_unmerged_PR_claims","preserve_Ecruteak_and_Elm"} and
         set(doc["required_before_opening"])=={"reviewed_Ecruteak_facade_and_return_arrival","approved_Theater_sprite_and_trainer_mount","disposable_native_door_actor_and_reward_acceptance"},
         "index or exact facade requirement cannot be removed")
    need(doc["map_proposal"]=={"key":"johto:blue:ecruteak_dance_theater","title":"Ecruteak Dance Theater","owner":"johto","proposed_slot_post_elm_claim":1075,"source_author_map_id":None,"original_hgss_map_symbol":"MAP_ECRUTEAK_DANCE_THEATER","source_geometry":"JV25_project_authored"},"not the prior author-built theater")
    # Reuse exact bytes of the two older receipts; no new geometry/battle
    # verification, export, registry edit, MapInfos load or guessed facade.
    need(doc["pinned_artifacts"]=={"geometry_blob":"b87bb51b59a16c9453261ad58aa551dc9cf1cb70","geometry_map_sha256":"49a2dee8d19757920bea053e04b552cbaef54f1108af59f34de229f5abd50e25","geometry_run":47838881590,"trainer_fragment_blob":"cc78c8ca36082eb9c3bbecd5dfc373a34f704a97","trainer_metadata_blob":"7df121e7612b0184f4d27868395abe2ef23f9237","trainer_run":47841785730},
         "exact prior artifact receipts changed")
    e=doc["pinned_artifacts"]
    geom=json.loads(read(Q/"johto_jv25_dance_theater_geometry.json",e["geometry_blob"]))
    trainer=json.loads(read(Q/"johto_jv26_dance_theater_trainer.json",e["trainer_metadata_blob"]))
    pbs=read(Q/"johto_jv26_dance_theater_trainer.pbs.txt",e["trainer_fragment_blob"]).decode()
    need(geom["mapid"] is None and geom["events"]==geom["actors"]==geom["transfers"]==[] and
         trainer["map_id"] is None and trainer["npc_binding"] is None and trainer["compiled_profile"] is False
         and trainer["proof"]["geometry_sha256"]==e["geometry_map_sha256"] and
         trainer["hgss"]["party"]==[["KOFFING",12]] and
         "[BLUE_JOHTO_DANCE_ROCKET,Rocket,0]" in pbs,"prior artifacts no longer inert or exact")
    pose=geom["stance"]
    entrance={"activation":False,"exterior_symbol":"JOHTO_ECRUTEAK_CITY","exterior_facade_coordinate":None,
              "exterior_return_coordinate":None,"interior_symbol":"JOHTO_ECRUTEAK_DANCE_THEATER",
              "inner_threshold_closed":pose["sealed_entry"],"dry_interior_approach_only":pose["return_approach"],
              "transfer_parameters":None}
    need(doc["entrance"]==entrance,"no verified exterior facade and no numeric transfer authority")
    a=trainer["planned_owner"]
    stage={"mode":"geometry_marks_and_existing_asset_references_only","bindings":[],
           "rocket_stage_space":pose["rocket_space"],"miki_stage_space":pose["miki_space"],
           "gentleman_audience_space":pose["gentleman_space"],
           "potential_postwin_descents":[pose["left_descent"],pose["right_descent"]],
           "trainer_lookup":[a["type"],a["slug"],a["version"]],"trainer_compiled":False}
    need(doc["actor_stage"]==stage and len(trainer["existing_art"])==4,
         "positions are only stances; no actor or trainer binding")
    return {"marker":"JOHTO_JV27_THEATER_NOMINATION_NOT_RESERVED","proposed_slot_after_pending_elm_claim":collision(doc,main,pending,cat),
            "city_preserved":1006,"elm_pending_protected":1074,"protected_main_terrain_ids":74,
            "verified_index_from_installed_target":False,"outdoor_facade_verified":False,"art_paths_only":4,
            "symbolic_entrance_pairs":1,"new_mapid_allocations":0,"active_transfers":0,"mounted_actors":0,
            "writes_to_registry_or_game":0}


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=Path(sys.argv[-1])
        cls.doc=json.loads((Q/"johto_jv27_dance_theater_id_nomination.json").read_text())
        cls.main=parse(read(Q/"extended_registry.json","0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"))
        cls.pending=parse(read(base/"elm_pending.json","93f2cf0a423b2e22575d0f39006651b174f7d167"))
        cls.cat=json.loads(read(Q/"johto_lab_candidate.json","0190aff1fc0857c4eb5213c0441fedac1a172e16"))
        require=read(base/"central_main.md","ac11c27c9d3a78809742d1df4b1ae3a47022bafa")
        need(b"Data/MapInfos.rxdata" in require,"central source requires destination index")
        core=read(base/"physical_package.py","d77561e252a09012139bc78fb408aee9f5258f41").decode()
        need(re.search(r'"JOHTO": \(frozenset\(\{1002, 1074\}\), 1002\)',core) is not None,
             "physical recipe no longer corroborates Elm claim")

    def test_props_only(self):
        a=deepcopy(self.main)
        b=deepcopy(self.pending)
        self.assertEqual(inspect(self.doc,a,b,self.cat)["proposed_slot_after_pending_elm_claim"],1075)
        self.assertEqual((a,b),(self.main,self.pending))

    def test_cannot_reuse_city_or_elm_or_bypass_the_pending_pr(self):
        for n in (1006,1074):
            p={**self.doc["map_proposal"],"proposed_slot_post_elm_claim":n}
            with self.assertRaisesRegex(ValueError,"owner block"):
                collision({**self.doc,"map_proposal":p},self.main,self.pending,self.cat)
        with self.assertRaisesRegex(ValueError,"hold 1074"):
            collision(self.doc,self.main,self.main,self.cat)

    def test_pending_collision_quarantine_or_catalog_overlap_refuses(self):
        p=deepcopy(self.pending)
        p["maps"]["johto:conflict_probe"]={"owner":"johto","id":N,"state":"reserved","evidence":"jv27:collision",
                                                   "history":[["reserved","jv27:collision"]]}
        with self.assertRaisesRegex(ValueError,"collides"):
            collision(self.doc,self.main,p,self.cat)
        p=deepcopy(self.main)
        p["quarantine"][str(N)]="jv27:quarantine"
        with self.assertRaisesRegex(ValueError,"collides"):
            collision(self.doc,p,self.pending,self.cat)
        c=deepcopy(self.cat)
        c["maps"].append({"key":"johto:other_test_claim","id":N})
        with self.assertRaisesRegex(ValueError,"collides"):
            collision(self.doc,self.main,self.pending,c)

    def test_missing_authority_cannot_be_overridden(self):
        for key,value in (("reservation_authorized",True),("destination_index_verified",True),("opening_authorized",True)):
            with self.assertRaisesRegex(ValueError,"no target authority"):
                inspect({**self.doc,key:value},self.main,self.pending,self.cat)
        d=deepcopy(self.doc)
        d["entrance"]["exterior_facade_coordinate"]=[1,1]
        with self.assertRaisesRegex(ValueError,"no verified exterior facade"):
            inspect(d,self.main,self.pending,self.cat)
        d=deepcopy(self.doc)
        d["actor_stage"]["bindings"]=[1]
        with self.assertRaisesRegex(ValueError,"no actor"):
            inspect(d,self.main,self.pending,self.cat)


if __name__=="__main__":
    Cases.setUpClass()
    print(json.dumps(inspect(Cases.doc,Cases.main,Cases.pending,Cases.cat),sort_keys=True),flush=True)
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
    raise SystemExit(not r.wasSuccessful())
