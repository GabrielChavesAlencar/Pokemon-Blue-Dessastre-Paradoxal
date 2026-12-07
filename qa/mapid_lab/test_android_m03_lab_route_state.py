"""Synthetic geometry-only checks; no emulator or inputs."""
from types import SimpleNamespace
import unittest

from qa.mapid_lab.android_m03_lab_route_state import (
    Capture, DOORS, Expected, LabRoute, MAX_ACTION, MAX_MOVE, RouteRefused,
)


def room(doors, x, y=6):
    if doors == 0:
        label, west, east = "first-or-intermediate", False, True
    elif doors == DOORS:
        label, west, east = ("last-layout" if x == 5 else "intermediate-or-last"), True, False
    elif x <= 4:
        label, west, east = "intermediate-or-last", True, False
    elif x <= 9:
        label, west, east = "intermediate-layout", True, True
    else:
        label, west, east = "first-or-intermediate", False, True
    return SimpleNamespace(x=x, y=y, layout=label, west_visible=west, east_visible=east)


def pair(f, since=0):
    return Capture(since+1, f), Capture(since+2, f)


class LabRouteTest(unittest.TestCase):
    def test_full_49_action_contract_and_terminal_state(self):
        state = LabRoute.start(*pair(room(0, 10)))
        seen = []
        while state.expected() is not Expected.AT_TREE_TILE:
            action = state.expected()
            seen.append(action)
            next_room = state.crossed_doors + (action is Expected.EAST_DOOR)
            next_x = 3 if action is Expected.EAST_DOOR else state.x+1
            state = state.observe_next(action, *pair(room(next_room, next_x), state.last_capture),
                                       east_facing_verified=action is Expected.EAST_DOOR)
        self.assertEqual(len(seen), MAX_ACTION)
        self.assertEqual(seen.count(Expected.EAST_STEP), MAX_MOVE)
        self.assertEqual(seen.count(Expected.EAST_DOOR), DOORS)
        self.assertEqual((state.crossed_doors, state.x), (6, 5))
        with self.assertRaises(RouteRefused):
            state.observe_next(Expected.EAST_STEP, *pair(room(6, 6), state.last_capture))

    def test_wrong_noop_overshoot_and_stale_duplicate_captures_fail(self):
        state = LabRoute.start(*pair(room(0, 10)))
        o = room(0, 11)
        mixed = (Capture(3, o), Capture(4, room(0, 10)))
        for inputs in (pair(room(0, 10), 2), pair(room(0, 12), 2), pair(o), mixed,
                       (Capture(3, o), Capture(3, o)), pair(room(0, 11, y=5), 2)):
            with self.subTest(inputs=inputs), self.assertRaises(RouteRefused):
                state.observe_next(Expected.EAST_STEP, *inputs)

    def test_door_requires_independent_facing_and_fresh_x3(self):
        state = LabRoute.start(*pair(room(0, 10)))
        to_door = state.observe_next(Expected.EAST_STEP, *pair(room(0, 11), 2))
        with self.assertRaises(RouteRefused):
            to_door.observe_next(Expected.EAST_DOOR, *pair(room(1, 3), 4))
        with self.assertRaises(RouteRefused):
            to_door.observe_next(Expected.EAST_DOOR, *pair(room(1, 4), 4), east_facing_verified=True)

    def test_second_map_at_x5_cannot_look_like_final_and_vice_versa(self):
        pre_last = LabRoute(6, 4, MAX_MOVE-1, 24)
        pre_intermediate = LabRoute(3, 4, 18, 24)
        with self.assertRaises(RouteRefused):
            pre_last.observe_next(Expected.EAST_STEP, *pair(room(3, 5), 24))
        with self.assertRaises(RouteRefused):
            pre_intermediate.observe_next(Expected.EAST_STEP, *pair(room(6, 5), 24))
        ambiguous = room(6, 5)
        ambiguous.layout = "intermediate-or-last"
        with self.assertRaises(RouteRefused):
            pre_last.observe_next(Expected.EAST_STEP, *pair(ambiguous, 24))


if __name__ == "__main__":
    unittest.main()
