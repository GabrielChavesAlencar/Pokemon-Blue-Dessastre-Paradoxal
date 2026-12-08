"""JV30: prove the detached theater descent coverage; no mounted event."""
from collections import deque
from hashlib import sha1
import json
from pathlib import Path
import unittest

SOURCE = Path(__file__).with_name("johto_jv25_dance_theater_geometry.json")
PIN = "b87bb51b59a16c9453261ad58aa551dc9cf1cb70"
VECTORS = ((0, 1), (1, 0), (0, -1), (-1, 0))
ROOM = "johto:hgss:ecruteak_dance_theater"


def load_geometry():
    raw = SOURCE.read_bytes()
    header = f"blob {len(raw)}\0".encode("ascii")
    if sha1(header + raw).hexdigest() != PIN:
        raise ValueError("unexpected JV25 authored geometry")
    j = json.loads(raw)
    w, h, rows = (j["room"][k] for k in ("width", "height", "rows"))
    if (w, h) != (35, 26) or len(rows) != h or any(len(r) != w for r in rows):
        raise ValueError("unexpected theater dimensions")
    st = {k: tuple(v) for k, v in j["stance"].items()}
    dry = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in ".=s"}
    if len(dry) != 396 or st["sealed_entry"] in dry:
        raise ValueError("authored dry cells or sealed entrance changed")
    actors = {st[k] for k in ("rocket_space", "miki_space", "gentleman_space")}
    if len(actors) != 3 or not actors <= dry:
        raise ValueError("authored actor references changed")
    return dry - actors, st


def shortest(floor, start, finish, removed=()):
    removed = set(removed)
    if start not in floor or finish not in floor:
        return None
    prev = {start: None}
    queue = deque([start])
    while queue:
        a = queue.popleft()
        if a == finish:
            path = []
            while a is not None:
                path.append(a)
                a = prev[a]
            return list(reversed(path))
        for dx, dy in VECTORS:
            b = (a[0] + dx, a[1] + dy)
            if b in floor and b not in prev and (a, b) not in removed:
                prev[b] = a
                queue.append(b)
    return None


def south_edges(floor, anchor):
    x, y = anchor
    if y != 12:
        raise ValueError("descent row changed")
    # JV25's adaptation has three lanes at each of the two authentic exits.
    return {((i, y - 1), (i, y)) for i in (x - 1, x, x + 1)
            if (i, y - 1) in floor and (i, y) in floor and (i, y + 1) in floor}


def witness():
    floor, st = load_geometry()
    left, right = (south_edges(floor, st[k]) for k in ("left_descent", "right_descent"))
    covers = left | right
    actual_row_edges = {((x, 11), (x, 12)) for x, y in floor
                        if y == 11 and (x, 12) in floor}
    if len(left) != 3 or len(right) != 3 or left & right or covers != actual_row_edges:
        raise ValueError("detached descent geometry differs from the six covered lanes")
    anchors = {edge for edge in covers if edge[1] in {st["left_descent"], st["right_descent"]}}
    audiences = (st["audience_aisle"], st["return_approach"])
    stages = (st["rocket_facing_space"], st["miki_facing_space"], st["stage_center"])
    return floor, st, left, right, covers, anchors, audiences, stages


def classify_descent(start, finish, *, symbolic_room, trigger, won, awarded, edges):
    """QA-only candidate signal; never grants Surf or touches a game."""
    if (symbolic_room, trigger) != (ROOM, "player_step") or won is not True or awarded is not False:
        return None
    return "propose_gentleman_contact" if (start, finish) in edges else None


class Coverage(unittest.TestCase):
    floor, st, left, right, covers, anchors, audiences, stages = witness()

    def test_old_two_points_leave_bypass_and_route_is_original(self):
        p = shortest(self.floor, self.stages[0], self.audiences[1], self.anchors)
        self.assertIsNotNone(p)
        used = set(zip(p, p[1:]))
        self.assertTrue(used.isdisjoint(self.anchors))
        self.assertEqual(len(used & self.covers), 1)
        self.assertEqual(len(p) - 1, 29)

    def test_both_complete_descents_form_directed_minimal_cut(self):
        for start in self.stages:
            for finish in self.audiences:
                with self.subTest(start=start, finish=finish):
                    self.assertIsNotNone(shortest(self.floor, start, finish))
                    self.assertIsNone(shortest(self.floor, start, finish, self.covers))
                    self.assertIsNotNone(shortest(self.floor, finish, start, self.covers))
        for omitted in self.covers:
            with self.subTest(omitted=omitted):
                route = shortest(self.floor, self.stages[0], self.audiences[1],
                                 self.covers - {omitted})
                self.assertIsNotNone(route)
                self.assertEqual(set(zip(route, route[1:])) & self.covers, {omitted})

    def test_contact_requires_exact_source_direction_and_post_victory_pre_award(self):
        kw = dict(symbolic_room=ROOM, trigger="player_step", won=True, awarded=False, edges=self.covers)
        for a, b in self.covers:
            self.assertEqual(classify_descent(a, b, **kw), "propose_gentleman_contact")
            self.assertIsNone(classify_descent(b, a, **kw))
            self.assertIsNone(classify_descent(b, (b[0] + 1, b[1]), **kw))
            for key, val in (("symbolic_room", "Ecruteak"), ("trigger", "action"),
                             ("won", False), ("won", 1), ("awarded", True), ("awarded", None)):
                self.assertIsNone(classify_descent(a, b, **{**kw, key: val}))

    def test_both_descent_paths_allow_backtrack_and_retry_in_unmodified_geometry(self):
        for a, b in self.covers:
            self.assertEqual(shortest(self.floor, b, a), [b, a])
            self.assertEqual(shortest(self.floor, a, b), [a, b])
        self.assertNotIn(self.st["sealed_entry"], self.floor)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Coverage)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(json.dumps({
        "marker": "JOHTO_JV30_DETACHED_THEATER_DESCENT_COVERAGE_OK",
        "old_anchors": len(Coverage.anchors), "old_bypass_shortest_steps": 29,
        "covered_edges": len(Coverage.covers), "essential_edges": 6,
        "open_stage_to_audience_bypasses": 0,
        "map_id": None, "event_bindings": 0, "native": False, "published": False,
    }, sort_keys=True))
