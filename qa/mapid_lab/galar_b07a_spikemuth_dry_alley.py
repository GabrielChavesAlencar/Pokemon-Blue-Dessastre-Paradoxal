"""B07a dry Spikemuth street and unlinked building detour.

Original Kanto geometry based on the observed side entrance opposite the Center,
shutters west, then eastern street, rubble, building detour and street stage:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-2/spikemuth-dark
https://www.eurogamer.de/pokemon-schwert-und-schild-so-schnappt-ihr-euch-den-unlicht-orden-von-arenaleiter-nezz
https://www.youtube.com/watch?v=3Tkl6FST8Vs
No copied game media, installed maps, transfers, stage/gym battle or NPCs.
"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
import galar_b05e_ballonlea_stadium_shell as inside
import galar_b06c_outer_spikemuth_sealed as coast
import galar_b06e_hotel_ionia_dry_shells as hotel
import galar_b06i_outer_west_tunnel as revised
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
from galar_route05 import read

SIZE, ROOM = (88, 33), (25, 14)
PREV = "9506990920b8307932269f77914564d22c92a30a49deff9aec2e2d0401fa656e"
CAP = {"shutter": (0, 16), "side": (14, 32), "center": (14, 10),
       "west_detour": (51, 13), "east_detour": (69, 13), "stage": (82, 10)}
MARK = {"shutter": (1, 16), "side": (14, 31), "center": (14, 11),
        "west_detour": (51, 14), "east_detour": (69, 14), "stage": (82, 11),
        "rubble": (56, 16), "first_east_block": (29, 16), "stage_approach": (78, 16)}
RUBBLE = rectangle(57, 14, 61, 18)
ARCH = RUBBLE | rectangle(10, 6, 18, 10) | rectangle(79, 6, 85, 10) | \
       rectangle(46, 9, 53, 13) | rectangle(67, 9, 72, 13)
FLOOR = rectangle(1, 14, 85, 18) | rectangle(12, 11, 16, 31) | rectangle(80, 11, 84, 15)
RFLOOR = rectangle(3, 6, 21, 11) | rectangle(3, 11, 5, 12) | rectangle(19, 11, 21, 12)
RCAPS, RSTANDS = ((4, 13), (20, 13)), ((4, 12), (20, 12))


def street():
    w, h = SIZE
    return ["".join("X" if (x, y) in ARCH else "P" if (x, y) in FLOOR and (y == 16 or x in (14, 82))
                    else "." if (x, y) in FLOOR else "B" for x in range(w)) for y in range(h)]


def room():
    w, h = ROOM
    trim = rectangle(2, 3, 22, 3)
    return ["".join("." if (x, y) in RFLOOR else "T" if (x, y) in trim else "B"
                    for x in range(w)) for y in range(h)]


def render(rows, size, roles, slot):
    w, h = size
    check(len(rows) == h and all(len(r) == w and set(r) <= roles.keys() for r in rows), "invalid study grid")
    fields = {(x, y): r for y, row in enumerate(rows) for x, r in enumerate(row)}
    flags = [0] * (max(t[0] for t in roles.values())+1)
    for tile, mask, _ in roles.values():
        flags[tile] = mask
    flat = [roles[r][0] for r in fields.values()] + [0] * (2*w*h)
    dry = dry_cells(w, h, flat, flags)
    check(dry == {p for p, r in fields.items() if not roles[r][1]}, "native mask drift")
    blob = map_bytes(w, h, flat, slot)
    node = loads(blob)
    a = node.attrs
    check(node.name == "RPG::Map" and (a["@width"], a["@height"], a["@tileset_id"]) == (w, h, slot) and
          a["@events"] == {} and a["@encounter_list"] == [] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"] and
          table_values(a["@data"]) == ((3, w, h, 3), tuple(flat)), "three-layer event-free round trip failed")
    return fields, dry, sha256(blob).hexdigest()


def compile_layout(rows, detached, proof, inproof, old):
    check((proof["palette_slot"], proof["archive_sha256"], proof["receipt"]["atlas_sha256"]) ==
          (1, AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA), "wrong authenticated Kanto Outside source")
    for tile, mask, tag in coast.ROLES.values():
        check(proof["roles"].get(str(tile)) == [mask, 0, tag], "Kanto Outside role drift")
    hotel.check_roles(inproof)
    sf, dry, street_hash = render(rows, SIZE, coast.ROLES, 1)
    iw, ih = ROOM
    w, h = SIZE
    check(all(role == "B" for (x, y), role in sf.items() if x in (0, w-1) or y in (0, h-1)) and
          all(sf[p] == "X" for k, p in CAP.items() if k not in ("side", "shutter")),
          "street thresholds must stay shut")
    check({p for p, r in sf.items() if r == "X"} == ARCH and "W" not in sf.values(),
          "dry street building, stage and rubble footprints must remain exact")
    a, b = walk(MARK["side"], dry), walk(MARK["stage"], dry)
    check(set(a) | set(b) == dry and not set(a)&set(b) and
          all(MARK[k] in a for k in ("shutter", "center", "west_detour", "rubble")) and
          all(MARK[k] in b for k in ("east_detour", "stage_approach")),
          "rubble must separate the two visitable street halves")
    check(CAP["center"][0] == CAP["side"][0] and
          CAP["shutter"][0] < CAP["center"][0] < CAP["west_detour"][0] <
          CAP["east_detour"][0] < CAP["stage"][0], "source street landmark ordering changed")
    check(all(p not in dry and sum(abs(i-j) for i,j in zip(p, MARK[k])) == 1 for k,p in CAP.items()),
          "closed approaches must have safe standing points")
    rf, rdry, room_hash = render(detached, ROOM, inside.ROLE, 3)
    check(all(rf[p] == "B" for p in RCAPS) and
          all(r == "B" for (x,y),r in rf.items() if x in (0, iw-1) or y in (0, ih-1)),
          "interior doors must stay shut")
    l, r = RSTANDS
    ra, rb = walk(l, rdry), walk(r, rdry)
    check(set(ra) == set(rb) == rdry == RFLOOR and ra[r] == rb[l], "exact detached dry interior only")
    check(old["map_sha256"] == PREV and old["closed_coast_caps"] == 4 and old["unchanged_marnie_and_shutter"] and
          not old["local_profile"]["transfer_enabled"] and old["transfers"] == 0,
          "exact sealed Outer Spikemuth required")
    return {"marker": "MAPID_GALAR_B07A_SPIKEMUTH_STREET_DETOUR_SEALED_SOURCE_OK",
            "city_reference_only": 7009, "street_size": SIZE, "interior_size": ROOM, "street_dry": len(dry),
            "street_halves": [len(a), len(b)], "street_landmarks": len(MARK), "interior_dry": len(rdry),
            "street_steps": {k: a[MARK[k]] for k in ("shutter", "center", "west_detour")},
            "east_door_to_stage": b[MARK["east_detour"]], "detour_steps_each_way": ra[r],
            "rubble_tiles": len(RUBBLE), "sealed": len(CAP)+len(RCAPS), "street_sha": street_hash, "room_sha": room_hash,
            "new_ids": 0, "room_id": None, "events": 0, "transfers": 0, "stadium": False, "power_spot": False,
            "story": False, "installed": False, "native": False}


def no_allocations(reg, cat):
    coast.reservations(reg, cat)
    ks = set(reg["maps"]) | {m["key"] for m in cat["maps"]}
    check(not any("galar" in k and "spikemuth" in k and any(
        label in k for label in ("detour", "interior", "stage", "stadium", "gym")) for k in ks),
        "no Spikemuth secondary reservation here")


def evidence():
    args = revised.inputs()
    return args[0], args[-1], revised.compile_coast(revised.layout(), *args)


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = evidence()

    def compile(self, s, r):
        return compile_layout(s, r, *self.proof)

    def test_geometry_reproduces_two_halves_no_stadium(self):
        a = self.compile(street(), room())
        self.assertEqual(a, self.compile(street(), room()))
        self.assertEqual((a["sealed"], a["transfers"], a["new_ids"]), (8, 0, 0))
        self.assertFalse(a["stadium"] or a["power_spot"] or a["story"])

    def test_no_gate_or_room_threshold_may_open(self):
        for p in CAP.values():
            s = street()
            coast.change(s, p, ".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "street thresholds"):
                self.compile(s, room())
        for p in RCAPS:
            r = room()
            coast.change(r, p, ".")
            with self.subTest(p=p), self.assertRaisesRegex(ValueError, "interior doors"):
                self.compile(street(), r)

    def test_no_direct_path_through_rubble(self):
        s = street()
        for x in range(57, 62):
            coast.change(s, (x, 16), ".")
        with self.assertRaisesRegex(ValueError, "rubble footprints"):
            self.compile(s, room())

    def test_no_fake_detour_room(self):
        r = room()
        coast.change(r, (2, 7), ".")
        with self.assertRaisesRegex(ValueError, "detached dry interior"):
            self.compile(street(), r)

    def test_no_outer_link(self):
        old = deepcopy(self.proof[-1])
        old["transfers"] = 1
        with self.assertRaisesRegex(ValueError, "sealed Outer Spikemuth"):
            compile_layout(street(), room(), *self.proof[:2], old)

    def test_no_interior_activation(self):
        reg, cat = read("extended_registry.json"), read("galar_lab_candidate.json")
        no_allocations(reg, cat)
        reg["maps"]["galar:swsh:spikemuth_detour"] = {"owner": "galar", "id": 7099, "state": "reserved"}
        with self.assertRaisesRegex(ValueError, "no Spikemuth secondary"):
            no_allocations(reg, cat)


if __name__ == "__main__":
    no_allocations(read("extended_registry.json"), read("galar_lab_candidate.json"))
    print(json.dumps(compile_layout(street(), room(), *evidence()), sort_keys=True))
    unittest.main(verbosity=2)
