"""Tests for a pure staging transform; no game runtime or real donor maps."""
from __future__ import annotations

import unittest
from copy import deepcopy

from qa.unified_campaign.johto_mapping import (
    RemapBlocked,
    RemapPlan,
    rewrite_connections,
    rewrite_event_command,
    rewrite_map_events,
    rewrite_map_infos,
    rewrite_staging,
)
from server.ruby_marshal import RubyObject


def obj(class_name, **attrs):
    return RubyObject(class_name, {"@" + key: value for key, value in attrs.items()})


def command(code, *args):
    return obj("RPG::EventCommand", code=code, parameters=list(args), indent=1)


def route(code, *args):
    return obj("RPG::MoveRoute", list=[obj("RPG::MoveCommand", code=code, parameters=list(args))],
               repeat=False, skippable=False)


def native_map(*cmds, move=None):
    return obj("RPG::Map", width=5, height=9, tileset_id=604, events={
        5: obj("RPG::Event", id=5, x=4, y=2, pages=[
            obj("RPG::Event::Page", condition=obj("RPG::Event::Page::Condition", switch1_id=604),
                move_route=route(0) if move is None else move, list=list(cmds)),
        ])
    })


def map_info(parent, name=b"donor name mentions 604, 609"):
    return obj("RPG::MapInfo", parent_id=parent, name=name, order=604, expanded=False)


def commands(native):
    return native.attrs["@events"][5].attrs["@pages"][0].attrs["@list"]


class JohtoTypedMappingTests(unittest.TestCase):
    def setUp(self):
        self.plan = RemapPlan([(604, 653), (609, 654)], allowed_external=[7, 8, 10])

    def blocked(self, reason, op, *args, **kwargs):
        with self.assertRaises(RemapBlocked) as caught:
            op(*args, **kwargs)
        self.assertEqual(caught.exception.reason, reason)
        self.assertTrue(caught.exception.where)

    def test_manifest_injective_validated_and_frozen(self):
        for pairs in ([(604, 653), (604, 654)], [(604, 653), (609, 653)]):
            self.blocked("noninjective_manifest", RemapPlan, pairs)
        for pairs in ([(0, 653)], [(604, 1000)], [(None, 653)], [(604, None)],
                      [(604, True)], [("604", 653)], [(604, 2**31)]):
            self.blocked("invalid_map_id", RemapPlan, pairs)
        self.blocked("invalid_manifest", RemapPlan, [])
        self.blocked("invalid_manifest", RemapPlan, None)
        self.blocked("invalid_manifest", RemapPlan, [(604, 653)], allowed_external=[None])
        self.blocked("invalid_manifest_row", RemapPlan, [(604, 653, 654)])
        self.blocked("duplicate_external_id", RemapPlan, [(604, 653)], allowed_external=[7, 7])
        for overlap in (604, 653):
            self.blocked("internal_external_id_overlap", RemapPlan, [(604, 653)], allowed_external=[overlap])
        with self.assertRaises(TypeError):
            self.plan.old_to_target[604] = 700

    def test_direct_transfer_only_changes_slot_one_and_keeps_external(self):
        a = command(201, 0, 609, 604, 8, 8, 1)
        self.assertEqual(rewrite_event_command(a, self.plan), command(201, 0, 654, 604, 8, 8, 1))
        self.assertEqual(a.attrs["@parameters"], [0, 609, 604, 8, 8, 1])
        external = command(201, 0, 10, 609, 0, 0, 0)
        self.assertEqual(rewrite_event_command(external, self.plan), external)
        identity = RemapPlan({604: 604})
        self.assertEqual(rewrite_event_command(command(201, 0, 604, 1, 2, 2, 0), identity),
                         command(201, 0, 604, 1, 2, 2, 0))

    def test_transfer_unresolved_null_variable_or_malformed_fails_closed(self):
        sample = [0, 604, 5, 7, 2, 0]
        for slot, value, reason in [(0, 1, "dynamic_transfer_mode"), (0, 2, "dynamic_transfer_mode"),
                                    (1, 555, "unknown_map_id"), (1, 653, "unknown_map_id"),
                                    (1, 0, "invalid_map_id"), (1, 1000, "invalid_map_id"),
                                    (1, None, "malformed_transfer"), (1, True, "malformed_transfer"),
                                    (2, -1, "malformed_transfer"), (3, 2**31, "malformed_transfer"),
                                    (4, 9, "malformed_transfer"), (5, 2, "malformed_transfer")]:
            with self.subTest(slot=slot, value=value):
                args = [*sample]
                args[slot] = value
                self.blocked(reason, rewrite_event_command, command(201, *args), self.plan)
        self.blocked("malformed_transfer", rewrite_event_command, command(201, *sample[:-1]), self.plan)

    def test_202_event_position_switch_comment_and_tileset_are_not_map_ids(self):
        untouched = [command(202, 609, 1, 604, 609, 2),
                     command(121, 604, 609, 0), command(108, b"map 604 looks like 609")]
        original = native_map(*untouched, command(201, 0, 604, 4, 2, 2, 0))
        before = deepcopy(original)
        replaced = rewrite_map_events(original, self.plan, old_id=604)
        self.assertEqual(commands(replaced)[:-1], untouched)
        self.assertEqual(commands(replaced)[-1], command(201, 0, 653, 4, 2, 2, 0))
        self.assertEqual(replaced.attrs["@tileset_id"], 604)
        self.assertEqual(original, before)

    def test_closure_blocks_ruby_unknown_code_and_common_events(self):
        for code, reason in [(355, "ruby_script_unreviewed"), (655, "ruby_script_unreviewed"),
                             (117, "common_event_unreviewed"), (111, "conditional_branch_needs_review"),
                             (122, "control_variables_needs_review"), (999, "unknown_event_command")]:
            op = command(code, b"transfer to 604")
            self.blocked(reason, rewrite_event_command, op, self.plan)
        self.blocked("move_route_script_unreviewed", rewrite_event_command,
                     command(209, 5, route(45, b"transfer to 604")), self.plan)
        self.blocked("move_route_script_unreviewed", rewrite_event_command,
                     command(509, obj("RPG::MoveCommand", code=45, parameters=[b"..."])), self.plan)
        self.blocked("move_route_script_unreviewed", rewrite_map_events,
                     native_map(command(0), move=route(45, b"transfer to 604")), self.plan, old_id=604)
        movement = command(209, 5, route(1))
        self.assertEqual(rewrite_event_command(movement, self.plan), movement)

    def test_map_info_scope_parent_and_flags(self):
        infos = {604: map_info(0), 609: map_info(604), 8: map_info(0, b"native 604")}
        before = deepcopy(infos)
        changed = rewrite_map_infos(infos, self.plan)
        self.assertEqual(changed, {653: map_info(0), 654: map_info(653), 8: infos[8]})
        self.assertEqual(infos, before)
        self.assertEqual(rewrite_map_infos({604: map_info(7), 609: map_info(604)}, self.plan)[653],
                         map_info(7))

    def test_map_info_collision_missing_unknown_null_and_cycle(self):
        self.blocked("target_already_in_index", rewrite_map_infos,
                     {604: map_info(0), 609: map_info(0), 653: map_info(0)}, self.plan)
        self.blocked("missing_map_info", rewrite_map_infos, {604: map_info(0)}, self.plan)
        self.blocked("unknown_map_id", rewrite_map_infos, {604: map_info(999), 609: map_info(0)}, self.plan)
        self.blocked("invalid_map_info_parent", rewrite_map_infos,
                     {604: map_info(None), 609: map_info(0)}, self.plan)
        self.blocked("self_parent_map_info", rewrite_map_infos,
                     {604: map_info(604), 609: map_info(0)}, self.plan)
        self.blocked("cyclic_map_info_parent", rewrite_map_infos,
                     {604: map_info(609), 609: map_info(604)}, self.plan)

    def test_pbs_preserves_other_fields_comments_encoding_and_crlf(self):
        before = ("﻿# comentário de 604\r\n\t\r\n"
                  "  604 , North , 0604 , 609, South, 0  # manter 609\r\n"
                  "007,West,604,008,East,609 # externo\n").encode("utf-8")
        expect = before.replace(b"604 , North", b"653 , North").replace(b"609, South", b"654, South")
        self.assertEqual(rewrite_connections(before, self.plan), expect)
        self.assertEqual(rewrite_connections(b"604,West,0,010,East,0", self.plan),
                         b"653,West,0,010,East,0")

    def test_pbs_rejects_duplicates_bad_geometry_unknown_and_invalid_bytes(self):
        for contents, reason in [
            (b"604,North,0,609,South,0\n609,South,000,604,North,0", "duplicate_or_self_connection"),
            (b"604,North,0,604,South,0", "invalid_connection_geometry"),
            (b"604,North,0,0,South,0", "invalid_connection_geometry"),
            (b"604,North,2147483648,609,South,0", "invalid_connection_geometry"),
            (b"604,North,0,609,West,0", "invalid_connection_geometry"),
            (b"604,North,0,701,South,0", "unknown_map_id"),
            (b"604,North,0,1000,South,0", "malformed_connection"),
            (b"604,North,0,,South,0", "malformed_connection"),
            (b"604,Nord,0,609,South,0", "malformed_connection"),
            (b"604,North,0,609,South,0\r!", "invalid_connections_newline"),
            (b"\x00", "invalid_connections_bytes"), (b"\xff", "invalid_connections_encoding"),
        ]:
            with self.subTest(contents=contents):
                self.blocked(reason, rewrite_connections, contents, self.plan)

    def test_batch_roundtrip_exact_and_source_scope(self):
        maps = {604: native_map(command(201, 0, 609, 2, 3, 8, 0), command(0)),
                609: native_map(command(201, 0, 604, 4, 5, 2, 1))}
        info = {604: map_info(0), 609: map_info(604), 7: map_info(0)}
        connections = b"604,North,0,609,South,2\n"
        snapshot = deepcopy((maps, info, connections))
        output = rewrite_staging(maps, info, connections, self.plan)
        self.assertEqual(set(output[0]), {653, 654})
        self.assertEqual(output[1][654].attrs["@parent_id"], 653)
        self.assertEqual(output[2], b"653,North,0,654,South,2\n")
        inverse = RemapPlan([(653, 604), (654, 609)], allowed_external=[7])
        self.assertEqual(rewrite_staging(*output, inverse), snapshot)
        self.assertEqual((maps, info, connections), snapshot)
        self.blocked("staged_map_inventory_does_not_match_manifest", rewrite_staging,
                     {604: maps[604]}, info, connections, self.plan)

    def test_batch_no_partial_output_when_later_reference_is_unreviewed(self):
        maps = {604: native_map(command(201, 0, 609, 2, 3, 8, 0)),
                609: native_map(command(117, 1))}
        info = {604: map_info(0), 609: map_info(604)}
        before = deepcopy((maps, info))
        self.blocked("common_event_unreviewed", rewrite_staging,
                     maps, info, b"604,North,0,609,South,2\n", self.plan)
        self.assertEqual((maps, info), before)


if __name__ == "__main__":
    unittest.main()
