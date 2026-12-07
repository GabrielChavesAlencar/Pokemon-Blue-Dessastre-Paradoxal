"""Synthetic source-boundary regressions, not gameplay proof."""
from dataclasses import replace
from itertools import permutations
from pathlib import Path
import argparse
import json
import unittest

import paldea_a13am_zero_lab_entry_evidence as a
import test_paldea_a13ak_zero_lab_external_action as f

c = a.exterior


def sample(ed):
    return (*c.scene_order(ed), *c.expected_rounds(ed), c.handoff(ed))


def score(ed, notes, conflict=None):
    return a.matching_checkpoints(f.base.opening(), ed, f.base.exact(ed),
        c.external.station.landing.expected_landing(ed), f.prior(ed), c.external.expected(ed),
        sample(ed) if conflict is None else conflict, notes)


class EntryScope(unittest.TestCase):
    def test_editions_and_exact_prefix(self):
        for ed in a.Edition:
            notes = a.checkpoints(ed)
            self.assertEqual([score(ed, notes[:i]) for i in range(5)], [0, 1, 2, 3, 4])

    def test_observed_exterior_handoff_has_zero_interior_checkpoints(self):
        for ed in a.Edition:
            self.assertEqual(score(ed, ()), 0)
            self.assertEqual(score(ed, a.checkpoints(ed)[:1]), 1)

    def test_cannot_substitute_handoff_for_separate_crossing(self):
        for ed in a.Edition:
            notes = a.checkpoints(ed)
            self.assertEqual(score(ed, (notes[0], *notes[2:])), 0)
            self.assertEqual(score(ed, notes, sample(ed)[:-1]), 0)
            self.assertEqual(a.matching_checkpoints(notes=notes), 0)

    def test_exact_order_including_work_room_before_detection(self):
        for ed in a.Edition:
            expected = a.checkpoints(ed)
            self.assertEqual([p for p in permutations(expected) if score(ed, p) == 4], [expected])

    def test_cross_edition_or_wrong_physical_landmark_rejected(self):
        for ed, other in ((a.Edition.SCARLET, a.Edition.VIOLET), (a.Edition.VIOLET, a.Edition.SCARLET)):
            wanted = a.checkpoints(ed)
            self.assertEqual(score(ed, a.checkpoints(other)), 0)
            self.assertEqual(score(ed, (*wanted[:1], replace(wanted[1], landmark=a.Landmark.OUTER_PORTAL))), 0)

    def test_malformed_duplicate_and_future_notes_rejected(self):
        ed = a.Edition.SCARLET
        wanted = a.checkpoints(ed)
        for notes in (list(wanted), (*wanted, wanted[-1]), (*wanted[:2], ("elevator", "boarded")),
                      (replace(wanted[0], recorded=wanted[0].recorded.value),), (True,)):
            self.assertEqual(score(ed, notes), 0)

    def test_loss_has_no_entry_observation_pair(self):
        ed = a.Edition.VIOLET
        forecourt = sample(ed)
        lost = replace(forecourt[-2], outcome=c.Outcome.LOSS_REPORTED)
        self.assertEqual(score(ed, a.checkpoints(ed), (*forecourt[:-2], lost)), 0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    t = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(EntryScope))
    if not t.wasSuccessful() or t.testsRun != 7:
        raise SystemExit(1)
    p = {"editions": 2, "checkpoints_per_edition": 4, "synthetic_full_orders_checked": 48,
         "matching_full_orders": 2, "geometry_authored": False,
         "entry_orientation_proven": False, "room_elevator_alignment_proven": False,
         "runtime_admission": False, "elevator_activated": False, "events_written": 0,
         "maps_written": 0, "ids_allocated": 0, "save_writes": 0, "installed": False}
    receipt = json.dumps(p, sort_keys=True)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "Paldea-A13am-evidencia-da-entrada.json").write_text(receipt + "\n", encoding="utf-8")
    print("PALDEA_A13AM_ZERO_LAB_ENTRY_EVIDENCE_OK " + receipt)
