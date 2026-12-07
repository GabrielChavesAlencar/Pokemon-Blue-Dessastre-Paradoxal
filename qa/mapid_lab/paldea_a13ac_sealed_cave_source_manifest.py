"""A13ac: fail-closed source and seam manifest, never an installer manifest."""
from copy import deepcopy
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import unittest

import paldea_a13ab_sealed_seam_preflight as seam

cabo=seam.cabo
REGISTRY=cabo.HERE/"extended_registry.json"
CATALOG=cabo.HERE/"paldea_lab_candidate.json"
BRANCH_PREIMAGE="8dbebcc411604071497c3a2c27a727c8d405974a"
MAIN_AUDITED="11f8c81700e617dc778f5730cd1f686ac5196dfb"
STATION="paldea:sv:research_station_4"
MANIFEST_SCHEMA="blue-paldea-inactive-qa-map-and-seam-review-v1"
OPTIONS=(
    ("A13y","paldea:sv:area_zero_main_cavern_entry",8088,"unreserved_proposal"),
    ("A13aa","paldea:sv:area_zero_main_cavern_descent",8089,"unreserved_proposal"),
    ("A13z",STATION,8055,"existing_reference_only"),
)
ANCHORS={8050:"zero_gate",8051:"area_zero_descent",8052:"research_station_1",8053:"research_station_2",
         8054:"research_station_3",8055:"research_station_4",8056:"zero_lab",8057:"area_zero_underdepths"}
BLOCKERS=["reservation_review_required_for_8088_8089","station_8055_is_reference_only",
          "native_transition_and_campaign_guards_unverified","qa_schema_does_not_allow_publication"]


def maps_on_disk(paths):
    matched=set()
    for path in paths:
        m=re.fullmatch(r"Map(\d+)[.]rxdata",PurePosixPath(path).name,re.I)
        if m:
            matched.add(int(m[1]))
    return matched


def reservation_audit(reg,catalog,tracked):
    used=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea" and catalog["slug"]=="sv","wrong region catalog")
    tracked_ids=maps_on_disk(tracked)
    rows=reg["maps"]
    catalog_rows=catalog["maps"]
    numbers=[r["id"] for r in catalog_rows]
    keys=[r["key"] for r in catalog_rows]
    cabo.need(len(set(numbers))==len(numbers) and len(set(keys))==len(keys),"duplicate region catalog identity")
    for mid,slug in ANCHORS.items():
        k="paldea:sv:"+slug
        matches=[r for r in catalog_rows if r["id"]==mid or r["key"]==k]
        row=rows.get(k,{})
        cabo.need(used.get(mid)==k and len(matches)==1 and matches[0]["id"]==mid
                  and matches[0]["key"]==k and matches[0]["state"]=="reference_only"
                  and (row.get("state"),row.get("owner"),row.get("evidence"))==("reserved","paldea",cabo.PLAN),
                  "existing Area Zero reservation changed: "+str(mid))
    quarantine=reg["quarantine"]

    def quarantined(mid):
        return mid in quarantine or str(mid) in quarantine or any(
            isinstance(value,dict) and value.get("id")==mid for value in quarantine.values())

    for _,key,mid,disposition in OPTIONS:
        cabo.need(8000<=mid<=8999 and mid not in tracked_ids and not quarantined(mid),
                  "candidate already tracked or quarantined: "+str(mid))
        if disposition=="unreserved_proposal":
            cabo.need(mid not in used and key not in rows and mid not in numbers and key not in keys,
                      "candidate already reserved or registered: "+str(mid))
    paldea={row["id"] for row in rows.values() if row["owner"]=="paldea"}
    cabo.need(paldea==set(range(8000,8088))==set(numbers),"Paldea inventory no longer matches the pinned audit")
    return {"qa_base_ref":BRANCH_PREIMAGE,"main_ref_read_audit":MAIN_AUDITED,
            "official_reservations":len(paldea),"official_span":[min(paldea),max(paldea)],
            "paldea_allowed_range":[8000,8999],"nearby_reserved_identities":{str(k):"paldea:sv:"+v for k,v in ANCHORS.items()},
            "absence_is_not_reservation":True,"recheck_current_registry_before_any_promotion":True}


def design(preflight,audit):
    cabo.need(preflight["exact_source_preimages"]==seam.SHA and preflight["live_connections"]==0
              and preflight["source_maps_written"]==0 and preflight["generated_joined_maps"]==0,
              "untrusted seam evidence")
    by_stage={stage:{"geometry_sha256":seam.SHA[stage],"identity":key,
                     "review_id":mid,"status":status,"active":False}
              for stage,key,mid,status in OPTIONS}
    connections=[]
    for row in preflight["joins"]:
        a,b=row["from"],row["to"]
        connections.append({
            "from_stage":a,"to_stage":b,"from_identity":by_stage[a]["identity"],"to_identity":by_stage[b]["identity"],
            "from_geometry_sha256":seam.SHA[a],"to_geometry_sha256":seam.SHA[b],
            "from_edge":"north","to_edge":"south","detached_offset":row["offset_of_second"],
            "sealed_tile_pairs":row["candidate_lanes"],"active":False,"mode":"authored_2d_review_only",
        })
    return {"schema":MANIFEST_SCHEMA,"purpose":"review_only","write_registry":False,"install":False,"publish":False,
            "live_connections":False,"native_tested":False,"registry_audit":audit,"sources":by_stage,
            "seam_candidates":connections,"activation_blockers":BLOCKERS[:],
            "serialized_runtime_connections":[],"source_maps_written":0}


def validate(document,reg,catalog,tracked,intent="review"):
    cabo.need(intent=="review","activation and publication are not implemented")
    cabo.need(document.get("schema")==MANIFEST_SCHEMA and document.get("purpose")=="review_only"
              and all(document.get(k) is False for k in ("write_registry","install","publish","live_connections","native_tested")),
              "active or ambiguous manifest refused")
    audit=reservation_audit(reg,catalog,tracked)
    expected=design(seam.proof(),audit)
    cabo.need(json.dumps(document,sort_keys=True)==json.dumps(expected,sort_keys=True),
              "manifest does not match exact frozen sources, identities and sealed translations")
    return expected


def inputs():
    return cabo.json_read(REGISTRY),cabo.json_read(CATALOG)


class SourceManifest(unittest.TestCase):
    def setUp(self):
        self.reg,self.catalog=inputs()
        self.document=design(seam.proof(),reservation_audit(self.reg,self.catalog,[]))

    def checked(self,doc=None,tracked=(),intent="review"):
        return validate(self.document if doc is None else doc,self.reg,self.catalog,tracked,intent)

    def test_only_one_existing_reference(self):
        q=self.checked()
        self.assertEqual([(v["review_id"],v["status"]) for v in q["sources"].values()],
                         [(8088,"unreserved_proposal"),(8089,"unreserved_proposal"),(8055,"existing_reference_only")])
        self.assertEqual([v["detached_offset"] for v in q["seam_candidates"]],[[22,-48],[42,-45]])

    def test_collision_with_new_catalog_reservation(self):
        self.catalog["maps"].append({"id":8088,"key":"paldea:sv:not_this_candidate","state":"reference_only"})
        with self.assertRaisesRegex(ValueError,"already reserved or registered"):
            self.checked()

    def test_collision_with_existing_file_or_quarantine(self):
        with self.assertRaisesRegex(ValueError,"already tracked or quarantined"):
            self.checked(tracked=["other/content/map08089.RXDATA"])
        self.reg["quarantine"]["8088"]={"id":8088}
        with self.assertRaises(ValueError):
            self.checked()

    def test_refuse_remapped_station_or_dlc(self):
        for ident,number in ((STATION,8057),("paldea:sv:area_zero_underdepths",8055)):
            doc=deepcopy(self.document)
            doc["sources"]["A13z"]["identity"]=ident
            doc["sources"]["A13z"]["review_id"]=number
            with self.assertRaisesRegex(ValueError,"exact frozen sources"):
                self.checked(doc)

    def test_reject_unproven_landing_shift_or_forged_hash(self):
        doc=deepcopy(self.document)
        doc["seam_candidates"][0]["sealed_tile_pairs"][0][1][0] += 1
        with self.assertRaisesRegex(ValueError,"exact frozen sources"):
            self.checked(doc)
        doc=deepcopy(self.document)
        doc["sources"]["A13aa"]["geometry_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"exact frozen sources"):
            self.checked(doc)

    def test_refuse_publication_install_and_mutated_connection(self):
        for mode in ("publish","install","activate","reserve"):
            with self.assertRaisesRegex(ValueError,"not implemented"):
                self.checked(intent=mode)
        for v in (True,0,None):
            with self.assertRaisesRegex(ValueError,"active or ambiguous"):
                self.checked(self.document|{"publish":v})
        doc=deepcopy(self.document)
        doc["seam_candidates"][0]["active"]=True
        with self.assertRaisesRegex(ValueError,"exact frozen sources"):
            self.checked(doc)

    def test_roundtrip_and_no_registry_writes(self):
        before=tuple(x.read_bytes() for x in (REGISTRY,CATALOG))
        checked=self.checked(json.loads(json.dumps(self.document)))
        self.assertFalse(checked["write_registry"])
        self.assertEqual((checked["source_maps_written"],checked["serialized_runtime_connections"]),(0,[]))
        self.assertEqual(tuple(x.read_bytes() for x in (REGISTRY,CATALOG)),before)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    cli.add_argument("--tracked-list",required=True,type=Path,help="NUL-separated git ls-files snapshot")
    opt=cli.parse_args()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SourceManifest))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    tracked=opt.tracked_list.read_bytes().decode("utf-8","surrogateescape").split("\0")
    reg,cat=inputs()
    doc=validate(design(seam.proof(),reservation_audit(reg,cat,tracked)),reg,cat,tracked)
    if opt.out:
        opt.out.mkdir(parents=True,exist_ok=False)
        (opt.out/"Paldea-A13ac-manifesto-qa-inativo.json").write_text(json.dumps(doc,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AC_INACTIVE_SOURCE_MANIFEST_OK "+json.dumps(doc,sort_keys=True))
