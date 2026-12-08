"""Wyndon first semifinal pair: a source comparator only, not game data.

Sword capture: Marriland's original gameplay chapters at
https://www.youtube.com/watch?v=QY43L3REPxY&t=405s (Marnie) and
https://www.youtube.com/watch?v=QY43L3REPxY&t=1074s (Hop).
The independently pinned v1.3.0 Sword text banks 1510–1540 corroborate
the rounds and distinguish Hop's other pairing from the player's second fight.
No Shield edition equivalence, party contents, level, moves or engine event
behavior is inferred from these sources.
"""
from pathlib import Path
import json
import sys
import unittest

from galar_b08z_wyndon_qualified_text import DRAFT, STORY_SIZE, group, require, verify


EDITION = "sword"
PHASE = "wyndon_initial_semifinals"
OPPONENTS = ("Marnie", "Hop")
BANKS = (
    ("main_event_1510", "main_event_1520", 11462, 7),
    ("main_event_1520", "main_event_1530", 11472, 8),
    ("main_event_1530", "main_event_1540", 11483, 6),
    ("main_event_1540", "main_event_1550", 11492, 8),
)
# Human-reviewed chapter anchors; not proof of input, AI decisions or party slots.
CAPTURE = (405, 1074)


def source_order(lines):
    observed = []
    for name, next_name, offset, rows in BANKS:
        heading, body = group(lines, name, next_name)
        require((heading, len(body)) == (offset, rows), "bank order or length differs")
        observed.append(body)

    entry, first_battle, interlude, second_battle = observed
    require("first opponent" in entry[4] and all("Marnie" in line for line in entry[5:7]),
            "first opponent identity unestablished")
    require("may have lost" in first_battle[5] and "stands" in first_battle[6],
            "first bout outcome boundary changed")
    require("match before yours" in interlude[4] and interlude[5].startswith("Challenger Hop won"),
            "other-pairing handoff changed")
    require("facing you" in second_battle[1]
            and "victor of the Semifinals" in second_battle[3],
            "second bout outcome boundary changed")
    return OPPONENTS


def compare(raw, previous, *, edition, phase, proposed):
    # Refuse partial source, accidental episode conflation and guessed variants.
    require((edition, phase) == (EDITION, PHASE), "edition or round not verified")
    require(type(proposed) is tuple and proposed == OPPONENTS, "unexpected opponent order or extra round")
    verify(raw, previous)
    confirmed = source_order(raw.decode("utf-8-sig", errors="strict").splitlines())
    return dict(marker="MAPID_GALAR_B08AB_SWORD_SEMIFINAL_ORDER_ONLY",
                edition=edition, phase=phase, opponents=confirmed,
                reviewed_capture_seconds=CAPTURE, shield_primary_evidence=False,
                party_rows=0, exact_levels_verified=False, native=False, bindings=0)


class Test(unittest.TestCase):
    def test_sword_order_without_party_or_runtime_assertions(self):
        report = compare(self.raw, self.draft, edition=EDITION, phase=PHASE, proposed=OPPONENTS)
        self.assertEqual(report["opponents"], ("Marnie", "Hop"))
        self.assertEqual(report["party_rows"], 0)
        self.assertFalse(report["exact_levels_verified"] or report["shield_primary_evidence"] or report["native"])
        self.assertEqual(report["bindings"], 0)

    def test_other_round_edition_or_pairing_does_not_fall_back(self):
        for edition, phase, order in [
            ("shield", PHASE, OPPONENTS), (EDITION, "wyndon_finals", OPPONENTS),
            (EDITION, PHASE, ("Hop", "Marnie")), (EDITION, PHASE, ("Bede", "Nessa")),
            (EDITION, PHASE, ("Marnie", "Hop", "Bede")),
        ]:
            with self.subTest(edition=edition, phase=phase, order=order), self.assertRaises(ValueError):
                compare(self.raw, self.draft, edition=edition, phase=phase, proposed=order)

    def test_other_pairing_win_cannot_be_replaced_with_player_victory(self):
        lines = self.raw.decode("utf-8-sig").splitlines()
        lines[11489] = "The player won the second battle."
        with self.assertRaisesRegex(ValueError, "other-pairing"):
            source_order(lines)

    def test_truncated_dump_cannot_backfill_finals_or_levels(self):
        with self.assertRaisesRegex(ValueError, "unrecognized source"):
            compare(self.raw[:-17], self.draft, edition=EDITION, phase=PHASE, proposed=OPPONENTS)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: galar_b08ab_wyndon_semifinal_order.py PATH_TO_PINNED_TEXT")
    with Path(sys.argv[1]).open("rb") as source:
        Test.raw = source.read(STORY_SIZE + 1)
    Test.draft = DRAFT.read_bytes()
    result = compare(Test.raw, Test.draft, edition=EDITION, phase=PHASE, proposed=OPPONENTS)
    tests = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Test))
    if not tests.wasSuccessful():
        raise SystemExit(1)
    print(json.dumps(result, sort_keys=True))
