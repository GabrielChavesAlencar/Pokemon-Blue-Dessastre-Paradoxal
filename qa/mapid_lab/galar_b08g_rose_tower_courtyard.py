"""B08g Rose Tower exterior courtyard: original Kanto, source QA only.

In-game screenshot shows the entrance, paved square and geometric hedges:
https://www.wikidex.net/wiki/Archivo:Torre_Rose_EpEc.jpg
Primary gameplay capture shows the exterior before the tower interior:
https://www.youtube.com/watch?v=wJFss6QmtEA
Corroborating recorded walkthrough places the forecourt sign to the right,
walkable short grass, and reachable dry sides of the tower:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/rose-tower/
Geometry only. No copied building, sign, characters or map bytes. The closed
arrival stance is local and does not claim a particular monorail exit facing.
"""
from copy import deepcopy
import json
import unittest

import galar_b06c_outer_spikemuth_sealed as edit
import galar_b05e_ballonlea_stadium_shell as indoors
import galar_b07a_spikemuth_dry_alley as model
import galar_b08f_wyndon_stadium_reception as stadium
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_postwick_pilot import check
from galar_route05 import read

MID, SIZE = 7037, (70, 44)
REG_KEY = "galar:swsh:rose_battle_tower"
PRIOR_SHA = "337a1f2052a3c4fc9d73de397a8af9dfa0660f77dcc89555f68b800d48c990a0"
CAPS = {"local_arrival": (9, 43), "tower_door": (34, 18)}
MARK = {"local_arrival": (9, 42), "tower_door": (34, 19), "plaza": (34, 25),
        "sign_front": (49, 28), "sign_behind": (49, 25), "west_nook": (18, 9),
        "east_nook": (49, 9), "west_lawn": (10, 30), "east_lawn": (58, 32)}
TOWER = rectangle(22, 5, 45, 17) | rectangle(29, 18, 39, 18)
SIGN = rectangle(47, 26, 51, 27)
PLANTERS = rectangle(14, 23, 24, 24) | rectangle(53, 23, 59, 24) | \
    rectangle(20, 31, 28, 32) | rectangle(39, 31, 47, 32)
BUILD = TOWER | SIGN | PLANTERS
WEST = rectangle(16, 8, 21, 22)
EAST = rectangle(46, 8, 52, 22)
CUT_W, CUT_E = rectangle(16, 14, 21, 14), rectangle(46, 14, 52, 14)
GROUND = WEST | EAST | rectangle(8, 20, 61, 36) | rectangle(30, 19, 38, 22) | \
    rectangle(7, 34, 12, 42) | rectangle(8, 39, 16, 41)
ROLES = {k:v for k,v in edit.ROLES.items() if k != "W"}


def layout():
    w,h = SIZE
    return ["".join("X" if (x,y) in BUILD else "B" if (x,y) not in GROUND else
                    "P" if x in (9, 18, 34, 49) or y in (22, 25, 29) else
                    "," if (x+y)%2 else "." for x in range(w)) for y in range(h)]


def reservations(reg, cat):
    stadium.reservations(reg,cat)
    r=reg["maps"]
    check([k for k,v in r.items() if v.get("id")==MID] == [REG_KEY] and r[REG_KEY]["owner"]=="galar" and
          r[REG_KEY]["state"]=="reserved" and [m for m in cat["maps"] if m["id"]==MID or m["key"]==REG_KEY] ==
          [{"key":REG_KEY,"name":"Rose Tower / Battle Tower","source_code":"named_area","state":"reference_only","id":MID}],
          "shared Rose/Battle Tower ID must stay reference-only")


def compile_yard(rows, proof, previous):
    check((proof["palette_slot"],proof["archive_sha256"],proof["receipt"]["atlas_sha256"]) ==
          (1,AUTHOR_ARCHIVE_SHA,OUTSIDE_SHA), "exact Kanto exterior required")
    for tile,mask,tag in ROLES.values():
        check(proof["roles"].get(str(tile))==[mask,0,tag], "verified native exterior role changed")
    field,dry,digest=model.render(rows,SIZE,ROLES,1)
    w,h=SIZE
    check(all(r=="B" for (x,y),r in field.items() if x in (0,w-1) or y in (0,h-1)) and
          field[CAPS["tower_door"]]=="X", "tower and arrival thresholds must stay closed")
    check({p for p,r in field.items() if r=="X"}==BUILD and dry==GROUND-BUILD,
          "tower outline, sign and landscaped planters must remain inert")
    origin=MARK["local_arrival"]
    there=walk(origin,dry)
    check(set(there)==dry and set(MARK.values())<=dry and
          all(p not in dry and sum(abs(a-b) for a,b in zip(p,MARK[k]))==1 for k,p in CAPS.items()),
          "original courtyard dry geometry or adjacent closed stance missing")
    for cut, target, keep in ((CUT_W,"west_nook","east_nook"),(CUT_E,"east_nook","west_nook")):
        available=walk(origin,dry-cut)
        check(cut<=dry and MARK[target] not in available and MARK[keep] in available and
              MARK["tower_door"] in available and MARK["sign_behind"] in available,
              "independent external side runs, not an internal or rear exit")
    around=walk(MARK["sign_front"],dry)
    check(MARK["sign_behind"] in around and around[MARK["sign_behind"]]>3,
          "the sign front and rear are walkable only around the fixture")
    check(previous["map_sha256"]==PRIOR_SHA and previous["closed"]==4 and
          previous["transfers"]==previous["events"]==0 and not previous["cup"],
          "exact stadium reception source receipt must remain sealed")
    return {"marker":"MAPID_GALAR_B08G_ROSE_TOWER_COURTYARD_DRY_SOURCE_OK",
            "tower_reference_only":MID,"size":SIZE,"dry":len(dry),"dry_landmarks":len(MARK),"closed_caps":2,
            "dry_steps":{k:there[MARK[k]] for k in ("tower_door","sign_behind","west_nook","east_nook")},
            "inert_sign":len(SIGN),"steps_around_sign":around[MARK["sign_behind"]],"inert_planters":len(PLANTERS),
            "arrival_facing_world_verified":False,"tower_interior":False,"monorail_service":False,
            "items":0,"events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,"map_sha256":digest}


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=read("galar_route05_source_roles.json")
        cls.prior=stadium.compile_reception(stadium.layout(),indoors.role_observation(),*stadium.prior())

    def compile(self,r):
        return compile_yard(r,self.proof,self.prior)

    def test_authentic_external_shape_only(self):
        r=self.compile(layout())
        self.assertEqual(r,self.compile(layout()))
        self.assertEqual((r["closed_caps"],r["items"],r["new_ids"],r["transfers"]),(2,0,0,0))
        self.assertFalse(r["tower_interior"] or r["monorail_service"] or r["arrival_facing_world_verified"])

    def test_arrival_and_tower_are_never_open(self):
        for p in CAPS.values():
            r=layout()
            edit.change(r,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"must stay closed"):
                self.compile(r)

    def test_no_walkable_sign_or_planter(self):
        for p in ((49,26),(22,31)):
            r=layout()
            edit.change(r,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"stay|remain inert"):
                self.compile(r)

    def test_no_invented_tower_rear_or_city_seam(self):
        r=layout()
        edit.change(r,(21,7),".")
        with self.assertRaisesRegex(ValueError,"remain inert"):
            self.compile(r)

    def test_previous_precincts_preserved(self):
        a=deepcopy(self.prior)
        a["transfers"]=1
        with self.assertRaisesRegex(ValueError,"remain sealed"):
            compile_yard(layout(),self.proof,a)

    def test_no_tower_id_activation_or_second_variant(self):
        reg,cat=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(reg,cat)
        reg["maps"]["galar:swsh:battle_tower_second"]={"id":MID,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError,"must stay reference-only"):
            reservations(reg,cat)


if __name__=="__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    r=stadium.compile_reception(stadium.layout(),indoors.role_observation(),*stadium.prior())
    print(json.dumps(compile_yard(layout(),read("galar_route05_source_roles.json"),r),sort_keys=True))
    unittest.main(verbosity=2)
