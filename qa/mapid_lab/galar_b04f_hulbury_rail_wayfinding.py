"""Hulbury train refusal and Outskirts wayfinding: pinned source + sealed local QA.

The Sword v1.3.0 source text explicitly refuses the train in this encounter
and directs players into the second mine. The exact train release condition,
live collision, transfer type and matching opposite landing tiles are
not evidenced. B04e serializes three disconnected maps in memory only.
"""
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
import unittest

import galar_b04d_outskirts_sealed as road
import galar_b04e_sealed_endpoints as b04e
from galar_postwick_pilot import check
from galar_route05 import read

BYTES = 986725
BLOB = "58dcef505402637ef721aa7ce12449786df9cded"
DIGEST = "1d146babc36198ea8c27059b11f5e21a9d32225cd55de8877ce0f8bf9544c322"
ORDER = ("hulbury", "galar_mine_no_2", "motostoke_outskirts", "motostoke")
SIGN = "kanban"
DELIM = "~" * 15


def row_from_bank(lines, name, heading, row):
    text = f"Text File : {name}"
    h, r = heading - 1, row - 1
    check(lines.count(text) == 1 and lines[h] == text and h > 0 and 1 < r-h <= 35
          and lines[h-1] == lines[h+1] == DELIM and DELIM not in lines[h+2:r+1],
          "unexpected text-bank envelope")
    return lines[r]


def source_evidence(lines):
    hop = row_from_bank(lines, "main_event_0700", 10121, 10123)
    train = row_from_bank(lines, "main_event_0701", 10127, 10131)
    kabu = row_from_bank(lines, "main_event_0730", 10168, 10193)
    sign_heading = row_from_bank(lines, SIGN, 340, 366)
    sign_detail = row_from_bank(lines, SIGN, 340, 367)
    check(all(w in hop for w in ("Grass Badge", "Water Badge", "Kabu")),
          "wrong stage of gym challenge")
    check("forget about" in train and "on the train" in train and "Galar Mine No. 2" in train,
          "the scene must deny rail travel and direct to the second mine")
    check("out of this mine" in kabu and "Motostoke" in kabu and "[VAR 0114(0010)]" in kabu,
          "Kabu's onwards reference differs")
    check(sign_heading == "Motostoke Outskirts", "wrong wayfinding sign")
    directions = re.fullmatch(r"(Galar Mine No\. 2) (→) (←) (Motostoke)", sign_detail)
    check(directions is not None, "the Outskirts arrows or names differ")
    result = {}
    for name, arrow in [(directions[1], directions[2]), (directions[4], directions[3])]:
        result[name] = {"→": "east", "←": "west"}[arrow]
    return result


def compare(raw, rows, outdoor, cave, *, proposed=ORDER, edition="sword", rail_released=None):
    check(type(raw) is bytes and len(raw) == BYTES and sha256(raw).hexdigest() == DIGEST and
          sha1(f"blob {len(raw)}".encode("ascii")+b"\x00"+raw).hexdigest() == BLOB,
          "unrecognized original Sword text")
    check(type(proposed) is tuple and proposed == ORDER and edition == "sword",
          "not the evidenced overland sequence and edition")
    check(rail_released is None, "train opening or persistence is not evidenced")
    source = source_evidence(raw.decode("utf-8-sig",errors="strict").splitlines())
    geometry = b04e.verify(rows,outdoor,cave)
    dry = { (x,y) for y,row in enumerate(rows[b04e.OUTSKIRTS]) for x,c in enumerate(row)
            if c in b04e.PASSABLE[b04e.OUTSKIRTS] }
    town_stand, town_cap = road.MARKS["motostoke"],road.CAPS["motostoke"]
    town = b04e.endpoint(b04e.OUTSKIRTS,town_stand,town_cap,dry)
    mine = geometry["closed_endpoints"]["outskirts_mine"]
    check((mine["facing_cap"],town["facing_cap"]) == (source["Galar Mine No. 2"],source["Motostoke"]),
          "authored Outskirts sides contradict the original sign")
    from_town = b04e.distances(town_stand,dry)
    from_mine = b04e.distances(mine["standing"],dry)
    steps = (from_mine[town_stand],from_town[mine["standing"]])
    check(steps == (70,70),"the exact dry return path changed")
    check(geometry["pairing_study_only"][1]["directional_result"] == "same_face_no_direct_seam" and
          all(not pair["enabled"] for pair in geometry["pairing_study_only"]),
          "the two eastern mouths cannot become a direct cross-map seam")
    return dict(marker="MAPID_GALAR_B04F_HULBURY_RAIL_WAYFINDING_SOURCE_ONLY",
                edition=edition,walk_order=proposed, source_sign=source,
                early_rail="dialogue_refusal", rail_release_condition=None,
                local_model_path_steps=steps, cross_map_endpoint_exact=False,
                east_east_seam="closed", runtime_train_gate=False,
                transfers=0, events=0, new_ids=0, native=False, installed=False)


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=b04e.model_inputs()
        cls.outdoor=read("galar_route05_source_roles.json")
        cls.cave=read("galar_mine01_source_roles.json")

    def test_original_direction_and_local_two_way_path(self):
        result=compare(self.original,self.rows,self.outdoor,self.cave)
        self.assertEqual(result["source_sign"],{"Galar Mine No. 2":"east","Motostoke":"west"})
        self.assertEqual(result["local_model_path_steps"],(70,70))
        self.assertEqual(result["transfers"],0)
        self.assertFalse(result["cross_map_endpoint_exact"] or result["runtime_train_gate"])

    def test_no_canonical_train_bypass_release_or_shield_inference(self):
        for options, error in [
            (dict(proposed=("hulbury","train","motostoke")),"overland"),
            (dict(proposed=ORDER[::-1]),"overland"),
            (dict(edition="shield"),"edition"),
            (dict(rail_released=True),"opening"),
        ]:
            with self.subTest(options=options),self.assertRaisesRegex(ValueError,error):
                compare(self.original,self.rows,self.outdoor,self.cave,**options)

    def test_same_length_sources_with_arrows_or_refusal_changed_are_rejected(self):
        for n, old, new, reason in [
            (367,"→ ←","← →","arrows"),
            (10131,"the train","the road!","deny rail"),
        ]:
            lines=self.original.decode("utf-8-sig").splitlines()
            self.assertEqual(len(old),len(new))
            lines[n-1]=lines[n-1].replace(old,new,1)
            with self.subTest(n=n),self.assertRaisesRegex(ValueError,reason):
                source_evidence(lines)
        with self.assertRaisesRegex(ValueError,"unrecognized original"):
            compare(self.original[:-1],self.rows,self.outdoor,self.cave)

    def test_editing_a_cap_still_refuses_the_model(self):
        rows=b04e.model_inputs()
        x,y=road.CAPS["motostoke"]
        rows[b04e.OUTSKIRTS][y]=rows[b04e.OUTSKIRTS][y][:x]+"P"+rows[b04e.OUTSKIRTS][y][x+1:]
        with self.assertRaisesRegex(ValueError,"sealed"):
            compare(self.original,rows,self.outdoor,self.cave)


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("one pinned original text path required")
    with Path(sys.argv[1]).open("rb") as f:
        Case.original=f.read(BYTES+1)
    result=compare(Case.original,b04e.model_inputs(),read("galar_route05_source_roles.json"),
                   read("galar_mine01_source_roles.json"))
    tests=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Case))
    if not tests.wasSuccessful():
        raise SystemExit(1)
    print(json.dumps(result,sort_keys=True))
