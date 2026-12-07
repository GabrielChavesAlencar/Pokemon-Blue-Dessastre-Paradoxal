"""Reserve no ID: project Seaward Recon contact geometry into detached QA bytes.

RPG::Event IDs here are private fixture handles, not real map ownership. The
authored placement is not a claim about the cartridge's coordinate system.
"""
from collections import deque
from copy import deepcopy
from hashlib import sha256
import json
import struct
import unittest

import alola_seaward_approach as cave
import alola_hala_story_readiness as story
from alola_route03_meadow import CAVE, MEADOW, ROUTE, compose, seed
from alola_meadow_seaward_overlay import SPECS
from build_johto_events import EVENT_CLASSES, command, ruby
from server.ruby_marshal import loads
from stage import serialize

KEY = "alola:usum:seaward_cave"
FIXTURE_ACTORS = {990: ("challenger", (11, 15)), 991: ("companion", (12, 15))}
STANDING = (11, 16)
FACING = 8
VARIANTS = {
    "Ultra Sun": ("Dulse", "Zossie", "fc857b3af609c6f7fa0f64ec78cb83cb167091190a5feffe2cebdd40afc73912"),
    "Ultra Moon": ("Soliera", "Phyco", "8b87e7334e84a26ecd3ee9c03adfacb06a09b89465108df5424de9d51b49f009"),
}
DIRECTIONS = {2: (0, 1), 4: (-1, 0), 6: (1, 0), 8: (0, -1)}


def require(ok, issue):
    if not ok:
        raise ValueError(issue)


def distances(origin, floor):
    require(origin in floor, "unwalkable approach")
    state = {origin: 0}
    todo = deque([origin])
    while todo:
        x, y = todo.popleft()
        for dx, dy in DIRECTIONS.values():
            at = (x + dx, y + dy)
            if at in floor and at not in state:
                state[at] = state[(x, y)] + 1
                todo.append(at)
    return state


def inspect_tiles(obj):
    plan = cave.read("alola_seaward_approach_layout.json")
    width, height = cave.SIZE
    data = obj.attrs["@data"].data
    require(len(data) == 20 + 2 * width * height * 3 and
            struct.unpack_from("<5I", data) == (3, width, height, 3, width * height * 3),
            "unexpected map Table")
    tiles = struct.unpack_from(f"<{width * height * 3}H", data, 20)
    expected = tuple(cave.TILES[symbol] for row in plan["rows"] for symbol in row)
    require(tiles == expected + (0,) * (width * height * 2), "exact geometry or palette changed")
    require(plan["key"] == KEY and plan["reference_id"] == CAVE == 6037 and
            plan["caps"] == cave.CAPS and tuple(plan["anchors"]["story_pocket"]) == FIXTURE_ACTORS[990][1],
            "not the authored reserved story pocket")
    dry = {(x, y) for y, row in enumerate(plan["rows"]) for x, symbol in enumerate(row) if symbol == "."}
    return dry


def placement(floor, anchors, position, facing):
    dx, dy = DIRECTIONS[facing]
    require((position[0] + dx, position[1] + dy) == anchors["challenger"], "wrong Action contact")
    require(len(set(anchors.values())) == len(anchors) and set(anchors.values()) <= floor,
            "actor off dry floor or overlapping")
    # Test for future solid actors while the actual detached placeholders
    # remain walk-through and inert.
    after = floor - set(anchors.values())
    entry = SPECS[CAVE][2]
    lower = tuple(cave.CAPS["lower_cave"]["approach"])
    lower_edge = tuple(cave.CAPS["lower_cave"]["edge"])
    require(lower_edge not in floor and position in after and entry in after and lower in after,
            "seaward cap, origin or standing tile changed")
    outward, home = distances(entry, after), distances(position, after)
    require(set(outward) == after and entry in home and lower in home, "actors obstruct dry route or exit")
    return [outward[position], home[entry]], len(after)


def verify_event(actor, label, coordinate, ident):
    attrs = actor.attrs
    require(actor.name == "RPG::Event" and attrs["@id"] == ident and attrs["@name"] == label and
            (attrs["@x"], attrs["@y"]) == coordinate and len(attrs["@pages"]) == 1, "detached actor differs")
    page = attrs["@pages"][0].attrs
    graphic = page["@graphic"].attrs
    require(page["@trigger"] == 0 and page["@through"] is True and not graphic["@character_name"] and
            graphic["@tile_id"] == 0 and
            [(c.attrs["@code"], c.attrs["@indent"], c.attrs["@parameters"])
             for c in page["@list"]] == [(0, 0, [])],
            "placeholder may not carry art, scripts, progress or a transfer")


def project(edition, source, fragment):
    challenger, partner, digest = VARIANTS[edition]
    require(sha256(fragment).hexdigest() == digest and
            story.VARIANTS[edition][:2] == (challenger, partner), "mismatched staged party receipt")
    baseline = compose(seed())
    require(source == baseline and set(source) == {ROUTE, MEADOW, CAVE}, "unexpected source map set or already edited")
    cave.ownership(cave.read("extended_registry.json"), cave.read("alola_lab_candidate.json"))
    obj = loads(source[CAVE])
    events = obj.attrs["@events"]
    require(set(events) == {901}, "edits must not displace source entrance or another actor")
    original_event = deepcopy(events[901])
    floor = inspect_tiles(obj)
    pair = {role: coord for role, coord in FIXTURE_ACTORS.values()}
    walks, count = placement(floor, pair, STANDING, FACING)
    names = {"challenger": challenger, "companion": partner}
    for ident, (role, at) in FIXTURE_ACTORS.items():
        page = deepcopy(events[901].attrs["@pages"][0])
        page.attrs["@list"] = [command(0)]
        page.attrs["@through"] = True
        actor = ruby("RPG::Event", id=ident, x=at[0], y=at[1],
                     name=("ALOLA_QA_PROXY_" + names[role].upper()).encode("ascii"), pages=[page])
        events[ident] = actor
    blob = serialize(obj, EVENT_CLASSES)
    copy = loads(blob)
    fixed_events = copy.attrs["@events"]
    require(set(fixed_events) == {901, *FIXTURE_ACTORS.keys()} and fixed_events[901] == original_event,
            "QA return no longer exact")
    for ident, (role, at) in FIXTURE_ACTORS.items():
        verify_event(fixed_events.pop(ident), ("ALOLA_QA_PROXY_" + names[role].upper()).encode("ascii"), at, ident)
    require(copy == loads(source[CAVE]), "terrain, events or metadata outside proxy placement changed")
    return {
        "edition": edition, "placed": names, "map_reference": CAVE, "map_allocated": False,
        "fixture_sha256": sha256(blob).hexdigest(), "entry_roundtrip": walks, "dry_with_solid_actors": count,
        "standing": STANDING, "looking": FACING, "authored_anchor": pair["challenger"],
        "fixture_only": True, "recon_handlers": 0, "new_transfers": 0, "rewards": 0,
        "story_receipts": 0, "installed": False, "native": False,
    }


class Placement(unittest.TestCase):
    def setUp(self):
        self.source = compose(seed())

    def test_both_variants_keep_route(self):
        reports = [project(edition, self.source, story.candidate_party_fragment(edition)) for edition in VARIANTS]
        self.assertEqual(reports[0]["entry_roundtrip"], reports[1]["entry_roundtrip"])
        self.assertEqual(*reports[0]["entry_roundtrip"])
        self.assertNotEqual(reports[0]["fixture_sha256"], reports[1]["fixture_sha256"])
        self.assertEqual(0, reports[0]["recon_handlers"])

    def test_reject_wrong_edition_party(self):
        with self.assertRaisesRegex(ValueError, "receipt"):
            project("Ultra Sun", self.source, story.candidate_party_fragment("Ultra Moon"))

    def test_refuse_occupied_map(self):
        wrong = loads(self.source[CAVE])
        wrong.attrs["@events"][990] = wrong.attrs["@events"][901]
        self.source[CAVE] = serialize(wrong, EVENT_CLASSES)
        with self.assertRaisesRegex(ValueError, "already edited"):
            project("Ultra Sun", self.source, story.candidate_party_fragment("Ultra Sun"))

    def test_reject_wrong_facing_and_overlaps(self):
        floor = inspect_tiles(loads(self.source[CAVE]))
        with self.assertRaisesRegex(ValueError, "contact"):
            placement(floor, {"challenger": (11,15), "companion": (12,15)}, STANDING, 2)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            placement(floor, {"challenger": (11,15), "companion": (11,15)}, STANDING, 8)

    def test_reject_proxy_with_reward_script(self):
        map_obj = loads(self.source[CAVE])
        page = deepcopy(map_obj.attrs["@events"][901].attrs["@pages"][0])
        page.attrs["@list"] = [command(355, b"unexpected"), command(0)]
        page.attrs["@through"] = True
        actor = ruby("RPG::Event", id=990, x=11, y=15, name=b"bad", pages=[page])
        with self.assertRaisesRegex(ValueError, "placeholder"):
            verify_event(actor, b"bad", (11,15), 990)


if __name__ == "__main__":
    if not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Placement)).wasSuccessful():
        raise SystemExit(1)
    source = compose(seed())
    report = [project(edition, source, story.candidate_party_fragment(edition)) for edition in VARIANTS]
    print("MAPID_ALOLA_SEAWARD_RECON_PLACEMENT_OK " + json.dumps(report, sort_keys=True))
