"""B08n original Wyndon pitch study, separate from its reception and locker.

Recorded Wyndon Finals field, stadium stands and striped turf:
https://www.youtube.com/watch?v=2V-k1pzYw1M
https://www.gamerguides.com/assets/media/17/168/190_Gym_Leader_Nessa.jpg
https://www.pokeballinsider.com/images/sword-shield/walkthrough/ch10_screen28.jpg
Marked field and club spectator separation in the Wyndon Championship capture:
https://cdn-ak.f.st-hatena.com/images/fotolife/a/akirapuch/20191211/20191211121057.jpg
Game walk-through's tunnel and its distinct locker-room/field rooms:
https://www.youtube.com/watch?v=QY43L3REPxY

Reauthored orthographic footprint using authenticated Kanto Outside roles;
88/3D proportions, north orientation, chalk art, lighting and traversal outside
a cutscene are not source claims. No screenshot, fonts or geometry are copied.
The small central meeting stripe, ring and pitch paint use Kanto substitutes.
"""
from copy import deepcopy
import json
import unittest

import galar_b08f_wyndon_stadium_reception as reception
import galar_b08k_wyndon_finals_checkin as finals
import galar_b07a_spikemuth_dry_alley as model
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_b06c_outer_spikemuth_sealed import change
from galar_postwick_pilot import check
from galar_route05 import read

SIZE = (65, 42)
ARENA_CENTER = (32, 18)
TUNNEL_CAP = (32, 41)
TUNNEL_STANCE = (32, 40)
TURF = rectangle(11, 8, 53, 29)
APRON = rectangle(9, 6, 55, 31) - {
    (9, 6), (10, 6), (9, 7), (54, 6), (55, 6), (55, 7),
    (9, 31), (55, 31),
}
TUNNEL = rectangle(29, 31, 35, 40)
GROUND = APRON | TUNNEL
RING = {p for p in TURF if 23 <= (p[0] - 32) ** 2 + (p[1] - 18) ** 2 <= 40}
PAINT = RING | {p for p in TURF if p[0] in (11, 32, 53) or p[1] in (8, 29)}
WEST_STANDS = rectangle(3, 10, 8, 27)
EAST_STANDS = rectangle(56, 10, 61, 27)
TOP_STANDS = rectangle(12, 2, 52, 5)
BOARD = rectangle(25, 5, 39, 5)
PADS = (rectangle(20, 17, 24, 21), rectangle(40, 17, 44, 21))
LANDMARKS = (TUNNEL_STANCE, (32, 31), ARENA_CENTER, (22, 19), (42, 19), (32, 6),
             (9, 18), (55, 18), (11, 18), (53, 18))
ROLES = {"B": (808,15,0), "S": (809,15,0), "D": (1668,15,0),
         ".": (385,0,0), ",": (386,0,0), "L": (485,0,0),
         "P": (484,0,0), "T": (688,0,0)}


def layout():
    w, h = SIZE
    def at(p):
        if p in BOARD: return "D"
        if p in TOP_STANDS or p in WEST_STANDS or p in EAST_STANDS: return "S"
        if p in PAINT: return "L"
        if p in TURF: return "," if (p[0] // 3) % 2 else "."
        if p in TUNNEL: return "T"
        if p in APRON: return "P"
        return "B"
    return ["".join(at((x,y)) for x in range(w)) for y in range(h)]


def compile_pitch(rows, proof, previous):
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "wrong authenticated Kanto palette")
    for tile, mask, tag in ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask,0,tag], "native Kanto role drift")
    f, dry, digest = model.render(rows, SIZE, ROLES, 1)
    w, h = SIZE
    check(f[TUNNEL_CAP] == "B" and
          all(r == "B" for (x,y),r in f.items() if x in (0,w-1) or y in (0,h-1)),
          "pitch rim and tunnel return cap must stay sealed")
    check({p for p,r in f.items() if r == "D"} == BOARD and
          {p for p,r in f.items() if r == "S"} == (WEST_STANDS | EAST_STANDS | TOP_STANDS) - BOARD and
          not ((WEST_STANDS | EAST_STANDS | TOP_STANDS) & dry), "stands and north board are separated from pitch")
    check(dry == GROUND and {p for p,r in f.items() if r == "T"} == TUNNEL and
          dry == {(w-1-x,y) for x,y in dry}, "original dry floor and single authored tunnel changed")
    check({p for p,r in f.items() if r == "L"} == PAINT and
          {p for p,r in f.items() if r in ".,L"} == TURF and len({f[p] for p in TURF}) == 3 and
          PAINT <= dry, "markings and pitch stripes are walkable and pitch-local")
    steps = walk(TUNNEL_STANCE,dry)
    check(set(steps) == dry and set(LANDMARKS) <= dry and
          all(walk(p,dry)[TUNNEL_STANCE] == steps[p] for p in LANDMARKS),
          "native dry masks do not give complete reversible access")
    for y in range(32,40):
        cross = {(x,y) for x in range(29,36)}
        check({p for p in dry if p[1] == y} == cross and
              ARENA_CENTER not in walk(TUNNEL_STANCE,dry-cross), "secondary backstage bypass")
    left, right = LANDMARKS[3:5]
    # A staging footprint on either half cannot trap the other half,
    # remove access to central stripes or block return to the tunnel.
    for pad, his, other in zip(PADS,(left,right),(right,left)):
        check(len(pad) == 25 and pad <= dry and his in pad and other not in pad and
              set(walk(TUNNEL_STANCE,dry-pad)) == dry-pad and
              set(walk(other,dry-pad)) == dry-pad, "one isolated court footprint traps the other side")
    check(steps[left] == steps[right] and
          walk(left,dry)[right] == walk(right,dry)[left], "opposing positions not symmetric")
    check(previous["map_sha256"] == finals.GEOMETRY[1] and previous["closed"] == 4 and
          previous["events"] == previous["transfers"] == 0 and
          not previous["locker_room"] and not previous["registration_service"] and not previous["cup"],
          "prior separate reception must remain unchanged and capped")
    return {"marker":"MAPID_GALAR_B08N_WYNDON_PITCH_SOURCE_OK","stadium_ref_only":7036,
            "native_map_id":None,"size":SIZE,"dry":len(dry),"turf":len(TURF),"dry_marks":len(LANDMARKS),
            "ring_cells":len(RING),"chalk_surrogate_cells":len(PAINT),"tunnel_caps":1,
            "tunnel_cut_rows":8,"step_counts_to_center_each_way":steps[ARENA_CENTER],
            "step_counts_to_either_stance_each_way":steps[left],
            "stand_fixture_tiles":len(WEST_STANDS|EAST_STANDS|TOP_STANDS),"side_pad_pressure_test":2,
            "native":False,"installed":False,"reception_connected":False,"locker_connected":False,
            "story_trainer_bound":False,"events":0,"transfers":0,"new_ids":0,"map_sha256":digest}


def reservations(reg,cat):
    reception.reservations(reg,cat)
    check(not any(k != "galar:swsh:wyndon_stadium" and k.startswith("galar:") and
                  "wyndon" in k and any(s in k for s in ("pitch","field","stadium")) for k in
                  (set(reg["maps"]) | {m["key"] for m in cat["maps"]})),
          "pitch is a distinct source study, not a second reservation")


def previous():
    e, h = reception.prior()
    return reception.compile_reception(reception.layout(),reception.indoor.role_observation(),e,h)


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=read("galar_route05_source_roles.json")
        cls.prev=previous()

    def run_case(self, rows, proof=None, prev=None):
        return compile_pitch(rows,proof or self.proof,prev or self.prev)

    def test_deterministic_detached_pressure_test(self):
        a=self.run_case(layout())
        self.assertEqual(a,self.run_case(layout()))
        self.assertEqual((a["tunnel_cut_rows"],a["side_pad_pressure_test"],a["events"],a["transfers"]),(8,2,0,0))
        self.assertIsNone(a["native_map_id"])

    def test_caps_do_not_become_an_exit(self):
        rows=layout()
        change(rows,TUNNEL_CAP,"T")
        with self.assertRaisesRegex(ValueError,"return cap"):
            self.run_case(rows)

    def test_no_seating_or_north_board_access(self):
        for p in ((8,17),(56,24),(32,5)):
            rows=layout()
            change(rows,p,"P")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"stands and north board"):
                self.run_case(rows)

    def test_no_extra_dry_tunnel_lane(self):
        rows=layout()
        change(rows,(28,36),"T")
        with self.assertRaisesRegex(ValueError,"single authored tunnel"):
            self.run_case(rows)

    def test_paint_not_obstacle_or_missing(self):
        rows=layout()
        change(rows,ARENA_CENTER,",")
        with self.assertRaisesRegex(ValueError,"markings"):
            self.run_case(rows)

    def test_unchanged_masks_and_previous_reception(self):
        p=deepcopy(self.proof)
        p["roles"]["485"][0]=15
        with self.assertRaisesRegex(ValueError,"role drift"):
            self.run_case(layout(),proof=p)
        with self.assertRaisesRegex(ValueError,"prior separate reception"):
            self.run_case(layout(),prev={**self.prev,"closed":3})

    def test_no_early_pitch_id(self):
        r,c=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(r,c)
        r["maps"]["galar:swsh:wyndon_stadium_pitch"]={"id":7088,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError,"second reservation"):
            reservations(r,c)


if __name__ == "__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    print(json.dumps(compile_pitch(layout(),read("galar_route05_source_roles.json"),previous()),sort_keys=True))
    unittest.main(verbosity=2)
