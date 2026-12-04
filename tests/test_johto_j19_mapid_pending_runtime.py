"""Hosted native-Marshal fixtures for Johto-only pending gate projection."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
from build_johto_events import event_page, ruby
from johto_authored_well import _warp
from johto_blackthorn_approach import serialize_reviewed_map
import johto_j19_mapid_bindings as registry
import johto_j19_mapid_pending_runtime as pending
from johto_j19_mapid_static_references import LegacyMapReview


@unittest.skipUnless(os.environ.get("JOHTO_MAPID_REFERENCE_LEDGER"), "Reviewed MapID Lab ledger not staged")
class JohtoPendingRuntimeProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = Path(os.environ["JOHTO_MAPID_REFERENCE_LEDGER"]).read_bytes()
        cls.legacy = {role: mid for (role, _, _), mid in zip(registry.SOURCE_ROLES,
                      (627, 628, 668, 669, 550, 551, 552, 590, 675, 676, 677), strict=True)}

    def event(self, role, name, page, point, *, hidden=False):
        events = self.rooms[role].attrs["@events"]
        eid = len(events) + 1
        pages = [page]
        if hidden:
            vacant = event_page(script="nil", touch=True)
            vacant.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
            pages.append(vacant)
        events[eid] = ruby("RPG::Event", id=eid, name=name.encode("ascii"),
                           x=point[0], y=point[1], pages=pages)
        return eid

    def gate(self, role, target, actor, script, dest, reverse, *, point=None):
        if point is None:
            point = (13 + len(self.rooms[role].attrs["@events"]), 15)
        eid = self.event(role, actor, event_page(script=script, touch=True), point)
        self.event(target, reverse, _warp(self.legacy[role], (13, 16), 4), (16, 18))
        return [self.legacy[role], eid, list(point), [self.legacy[target], *dest]]

    def build(self):
        self.rooms = {role: ruby("RPG::Map", width=40, height=32, tileset_id=23, events={}) for role in self.legacy}
        ext = [644, 2, [2, 3], [self.legacy[pending.R44], 1, 1, 2]]
        r44 = self.gate(pending.R44, pending.ICE, "JH_J16_R44_ICE_MOUTH", "BlueJohtoRoute44Ice.enter(1)",
                        (8, 5, 2), "JH_J16_R44_BACK_TO_R44")
        stairs = [self.gate(left, right, f"JH_J16_ICE_DEPTHS_DOWN{i}", f"BlueJohtoIceDepths.down({i})",
                            pending.LAND[i], f"JH_J16_ICE_DEPTHS_UP{i}", point=pending.NEXT[i - 1] if i else None)
                  for i, (left, right) in enumerate(((pending.ICE, pending.B1), (pending.B1, pending.B2),
                                                    (pending.B2, pending.B3)))]
        rocks, pits = [], []
        for i in range(4):
            rocks.append(self.event(pending.B2, f"JH_J16_ICE_DEPTHS_ROCK{i}",
                                    event_page(script=f"BlueJohtoIceDepths.push({i})"), (pending.START_X, pending.TRACKS[i]), hidden=True))
            pits.append(self.event(pending.B2, f"JH_J16_ICE_DEPTHS_PIT{i}",
                                    event_page(script=f"BlueJohtoIceDepths.pit({i})", touch=True),
                                    (pending.PIT_X, pending.TRACKS[i]), hidden=True))
        reset = self.event(pending.B2, "JH_J16_ICE_DEPTHS_RESET", event_page(script="BlueJohtoIceDepths.reset"), pending.RESET)
        item = self.event(pending.B3, "JH_J16_ICE_DEPTHS_HM", event_page(script="BlueJohtoIceDepths.claim"),
                          pending.CACHE, hidden=True)
        black = [self.gate(left, right, f"JH_J16_BLACKTHORN_GO{i}", f"BlueJohtoBlackthornApproach.enter({i})",
                           (7, 8, 4), f"JH_J16_BLACKTHORN_BACK{i}", point=pending.BOTTOM_EAST.trigger if i == 0 else None)
                 for i, (left, right) in enumerate(pending.BLACKTHORN_EDGES)]
        cave = [self.gate(left, pending.WEST, f"JH_J19_DARK_CAVE_GO{i}", f"BlueJohtoDarkCave.enter({i})",
                           (7 + i, 8, 4), f"JH_J19_DARK_CAVE_BACK{i}")
                for i, left in enumerate((pending.R31, pending.R46))]
        self.plans = [
            {"method": pending.R44_METHOD, "links": [ext, r44]},
            {"method": pending.ICE_METHOD, "stairs": stairs, "rocks": rocks, "pits": pits, "reset": reset,
             "item": item, "waterfall_key": "HM07"},
            {"method": pending.BLACKTHORN_METHOD, "links": black, "isolated_review": {}, "needs_reviewed_isolated_root": True},
            {"method": pending.CAVE_METHOD, "links": cave},
        ]

    def inputs(self):
        maps = {self.legacy[role]: serialize_reviewed_map(room) for role, room in self.rooms.items()}
        reviews = tuple(LegacyMapReview(role, source, self.legacy[role], hashlib.sha256(maps[self.legacy[role]]).hexdigest())
                        for role, source, _name in registry.SOURCE_ROLES)
        plans = deepcopy(self.plans)
        for plan in plans:
            if plan["method"] == pending.BLACKTHORN_METHOD:
                roles = {role for _, role in pending.BLACKTHORN_EDGES[2:len(plan["links"])]}
                if roles:
                    plan["isolated_review"] = {"scope": pending.SCOPE, "copies": [
                        [r.role, r.map_id, r.staged_sha256] for r in reviews if r.role in roles
                    ]}
                else:
                    plan.pop("isolated_review")
                    plan.pop("needs_reviewed_isolated_root")
        raw = json.dumps(plans, sort_keys=True, separators=(",", ":")).encode()
        return dict(ledger=self.ledger, legacy_reviews=reviews, legacy_maps=maps,
                    reviewed_registrations=raw, registration_sha256=hashlib.sha256(raw).hexdigest())

    def test_eleven_pending_gates_and_non_map_actor_slots(self):
        self.build()
        result = pending.project_pending_runtime(**self.inputs())
        self.assertFalse(result["can_install"])
        self.assertFalse(result["runtime_enabled"])
        self.assertEqual(result["deferred"], ((pending.R44_METHOD, 0, "mahogany_identity_out_of_scope"),))
        self.assertEqual([(g.origin_stable_id, g.target_stable_id) for g in result["gates"]], [
            (1054, 1055), (1055, 1056), (1056, 1057), (1057, 1058), (1058, 1055), (1055, 1010),
            (1010, 1059), (1059, 1061), (1059, 1060), (1028, 1029), (1061, 1029),
        ])
        self.assertEqual(result["gates"][0].original_index, 1)
        self.assertEqual(result["gates"][0].landing, (8, 5, 2))
        self.assertEqual(result["gates"][0].trigger, (13, 15))
        self.assertEqual(result["ice_controls"].rock_event_ids, tuple(self.plans[1]["rocks"]))
        self.assertEqual(result["ice_controls"].waterfall_item_event_id, self.plans[1]["item"])

    def test_nonmatching_gate_script_site_target_index_and_no_return_refused(self):
        for issue in ("script", "trigger", "foreign-target", "wrong-slot", "no-return", "remote-return", "overlapping-callback"):
            with self.subTest(issue=issue):
                self.build()
                row = self.plans[0]["links"][1]
                if issue == "script":
                    e = self.rooms[pending.R44].attrs["@events"][row[1]]
                    e.attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"] = [b"BlueJohtoRoute44Ice.enter(0)"]
                elif issue == "trigger":
                    row[2][0] += 1
                elif issue == "foreign-target":
                    row[3][0] = 5001
                elif issue == "wrong-slot":
                    row[1] = 999
                elif issue == "overlapping-callback":
                    src, eid, at, goal = self.plans[2]["links"][3]
                    at[:] = self.plans[2]["links"][4][2]
                    self.rooms[pending.R45].attrs["@events"][eid].attrs["@x"] = at[0]
                    self.rooms[pending.R45].attrs["@events"][eid].attrs["@y"] = at[1]
                else:
                    events = self.rooms[pending.ICE].attrs["@events"]
                    eid = next(i for i, obj in events.items()
                               if obj.attrs["@name"] == b"JH_J16_R44_BACK_TO_R44")
                    if issue == "no-return":
                        events.pop(eid)
                    else:
                        events[eid].attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][1] = 628
                with self.assertRaises(ValueError):
                    pending.project_pending_runtime(**self.inputs())

    def test_unverified_bytes_duplicate_methods_wrong_controls_and_wrong_scope_refused(self):
        for issue in ("registration-digest", "repeat-method", "wrong-controls", "fake-mahogany",
                      "late-without-east", "bad-isolated-receipt", "shifted-rock", "shifted-fixed-stair"):
            with self.subTest(issue=issue):
                self.build()
                if issue == "repeat-method":
                    self.plans[-1] = deepcopy(self.plans[0])
                elif issue == "wrong-controls":
                    self.plans[1]["rocks"][0] = self.plans[1]["rocks"][1]
                elif issue == "fake-mahogany":
                    self.plans[0]["links"][0][0] = self.legacy[pending.ICE]
                elif issue == "late-without-east":
                    self.plans[2]["links"].pop()
                elif issue == "shifted-rock":
                    self.rooms[pending.B2].attrs["@events"][self.plans[1]["rocks"][0]].attrs["@y"] += 1
                elif issue == "shifted-fixed-stair":
                    row = self.plans[1]["stairs"][1]
                    row[2][1] += 1
                    self.rooms[pending.B1].attrs["@events"][row[1]].attrs["@y"] = row[2][1]
                args = self.inputs()
                if issue == "registration-digest":
                    args["reviewed_registrations"] += b" "
                elif issue == "bad-isolated-receipt":
                    plans = json.loads(args["reviewed_registrations"])
                    plans[2]["isolated_review"]["copies"][0][2] = "0" * 64
                    raw = json.dumps(plans).encode()
                    args.update(reviewed_registrations=raw, registration_sha256=hashlib.sha256(raw).hexdigest())
                with self.assertRaises(ValueError):
                    pending.project_pending_runtime(**args)

    def test_dormant_gate_without_pending_source_is_not_invented(self):
        self.build()
        self.plans = [self.plans[-1]]
        self.plans[0]["links"].pop()
        result = pending.project_pending_runtime(**self.inputs())
        self.assertEqual([g.event_name for g in result["gates"]], ["JH_J19_DARK_CAVE_GO0"])
        self.assertFalse(result["runtime_enabled"])


if __name__ == "__main__":
    unittest.main()
