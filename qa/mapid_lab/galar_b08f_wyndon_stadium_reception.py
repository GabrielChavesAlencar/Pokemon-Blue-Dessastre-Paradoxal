"""B08f Wyndon Stadium public reception surface, not a competition flow.

Captured circular central staffed desk, flanking gates and public foyer:
https://www.supersoluce.com/sites/default/files/node/2802345/soluce-pokemon-epee-bouclier-winscor-015.jpg
https://www.youtube.com/watch?v=qUJq1DvRQE8
Separate locker room and Cup flow documented but not implemented:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon-stadium-finals/
Original Kanto ground-floor design only. No media/geometry copied, no exact
gate destinations or balcony crossings, no staff, lifts, enrollment or Cup.
"""
from copy import deepcopy
import json
import unittest

import galar_b05e_ballonlea_stadium_shell as indoor
import galar_b06c_outer_spikemuth_sealed as edit
import galar_b06e_hotel_ionia_dry_shells as roles
import galar_b07a_spikemuth_dry_alley as model
import galar_b08c_wyndon_stadium_forecourt as face
import galar_b08d_rondelands_riverwalk_fork as west
import galar_b08e_rondelands_lobby as lobby
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import check
from galar_route05 import read

SIZE = (61, 39)
GROUND = rectangle(10, 12, 50, 32) | rectangle(27, 31, 33, 37) | \
    rectangle(17, 8, 21, 13) | rectangle(39, 8, 43, 13)
ISLAND = rectangle(27, 13, 33, 20) | rectangle(25, 15, 35, 18)
CAP = {"forecourt": (30, 38), "reception_desk": (30, 20),
       "west_gate": (19, 7), "east_gate": (41, 7)}
MARK = {"forecourt": (30, 37), "reception_desk": (30, 21),
        "west_gate": (19, 8), "east_gate": (41, 8),
        "public_floor": (30, 28), "west_desk_flank": (23, 17),
        "east_desk_flank": (37, 17), "south_queuing_area": (30, 24)}
GATES = (rectangle(16, 7, 22, 7) | rectangle(38, 7, 44, 7)) - set(CAP.values())
FIXTURES = GATES | (ISLAND - set(CAP.values()))
W_CUT, E_CUT = rectangle(17, 10, 21, 10), rectangle(39, 10, 43, 10)
EXTERIOR_SHA = "088187fc649e8e90d0a07d52c8d6db7670db7a21a5bed458325d8775e87a9826"
LOBBY_SHA = "9830d0a079071f47aac92e5ec62c7f4463ea65c58142207bd703c4c3e7db76fc"


def layout():
    w,h = SIZE
    floor = GROUND - ISLAND
    return ["".join("." if (x,y) in floor else "T" if (x,y) in FIXTURES else "B"
                    for x in range(w)) for y in range(h)]


def reservations(reg, cat):
    west.reservations(reg,cat)
    keys = set(reg["maps"]) | {row["key"] for row in cat["maps"]}
    check(not any("galar" in k and "wyndon" in k and ("reception" in k or "locker" in k or "stadium_lobby" in k)
                  for k in keys), "no stadium reception or pre-competition area ID may be allocated here")


def compile_reception(rows, proof, outside, hotel):
    roles.check_roles(proof)
    field, dry, digest = model.render(rows, SIZE, indoor.ROLE, 3)
    w,h = SIZE
    check(all(field[p] == "B" for p in CAP.values()) and
          all(role == "B" for (x,y),role in field.items() if x in (0,w-1) or y in (0,h-1)),
          "both visibly separate gates, desk and forecourt must stay capped")
    check({p for p,r in field.items() if r == "T"} == FIXTURES and dry == GROUND-ISLAND,
          "central desk island and fixed gate geometry must not be walkable through")
    start = MARK["forecourt"]
    steps = walk(start,dry)
    check(set(steps) == dry and set(MARK.values()) <= dry and
          all(p not in dry and sum(abs(a-b) for a,b in zip(p,MARK[k])) == 1 for k,p in CAP.items()),
          "closed stances still require connected public floor")
    for key, cut, keep in (("west_gate", W_CUT, "east_gate"), ("east_gate", E_CUT, "west_gate")):
        paths = walk(start,dry-cut)
        check(cut <= dry and MARK[key] not in paths and MARK[keep] in paths and MARK["reception_desk"] in paths and
              steps[MARK[key]] == walk(MARK[key],dry)[start], "gate aisles must be distinct and reversible")
    check((outside["map_sha256"], hotel["map_sha256"]) == (EXTERIOR_SHA,LOBBY_SHA) and
          outside["lower_and_station_preserved"] and outside["closed_approaches"] == 3 and
          not outside["stadium_interior"] and hotel["capped_stances"] == 3 and not hotel["exterior_seam"] and
          outside["transfers"] == hotel["transfers"] == 0, "both prior exterior and unrelated hotel must remain sealed")
    return {"marker": "MAPID_GALAR_B08F_WYNDON_STADIUM_RECEPTION_SOURCE_OK", "size": SIZE, "reception_id": None,
            "dry": len(dry), "dry_marks": len(MARK), "closed": len(CAP), "inert_checkin_island": len(ISLAND),
            "approach_steps": {k: steps[MARK[k]] for k in CAP if k != "forecourt"}, "paired_gate_aisles": True,
            "gate_destinations_verified": False, "locker_room": False, "arena": False, "cup": False,
            "registration_service": False, "upper_gallery_modeled": False, "events": 0, "transfers": 0,
            "new_ids": 0, "installed": False, "native": False, "map_sha256": digest}


def prior():
    p=read("galar_route05_source_roles.json")
    e=face.compile_forecourt(face.layout(),p,face.prior(p))
    h=lobby.compile_lobby(lobby.layout(),indoor.role_observation(),lobby.prior())
    return e,h


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=indoor.role_observation()
        cls.prior=prior()

    def compile(self,rows):
        return compile_reception(rows,self.proof,*self.prior)

    def test_source_ground_floor_distinct_from_locker_room(self):
        a=self.compile(layout())
        self.assertEqual(a,self.compile(layout()))
        self.assertEqual((a["closed"],a["new_ids"],a["transfers"],a["events"]),(4,0,0,0))
        self.assertTrue(a["paired_gate_aisles"])
        self.assertFalse(a["locker_room"] or a["arena"] or a["cup"] or a["registration_service"])

    def test_fail_if_any_of_the_four_caps_open(self):
        for p in CAP.values():
            r=layout()
            edit.change(r,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"must stay capped"):
                self.compile(r)

    def test_no_dry_bypass_through_central_reception(self):
        r=layout()
        edit.change(r,(31,18),".")
        with self.assertRaisesRegex(ValueError,"desk island"):
            self.compile(r)

    def test_no_extra_balcony_or_service_annex(self):
        r=layout()
        edit.change(r,(51,21),".")
        with self.assertRaisesRegex(ValueError,"fixed gate geometry"):
            self.compile(r)

    def test_existing_exterior_cannot_be_replaced_or_imply_connection(self):
        a,b=deepcopy(self.prior)
        a["stadium_interior"]=True
        with self.assertRaisesRegex(ValueError,"must remain sealed"):
            compile_reception(layout(),self.proof,a,b)

    def test_no_new_receipt_bound_to_map_id(self):
        reg,cat=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(reg,cat)
        reg["maps"]["galar:swsh:wyndon_stadium_reception"]={"id":7099,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError,"may be allocated"):
            reservations(reg,cat)


if __name__ == "__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    print(json.dumps(compile_reception(layout(),indoor.role_observation(),*prior()),sort_keys=True))
    unittest.main(verbosity=2)
