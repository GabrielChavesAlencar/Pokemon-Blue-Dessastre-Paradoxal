"""Synthetic observations over original recorded dialogue; no native event."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import unittest

import paldea_a13an_zero_lab_dialogue as c


def detected(edition):
    return c.entry.checkpoints(edition)[-1]


class Dialogue(unittest.TestCase):
    def test_instruction_separate_from_work_room(self):
        for ed in c.Edition:
            valid = c.expected(ed)
            self.assertEqual(c.compare(ed, detected(ed), valid[:-1]), c.Comparison(9, True, False))
            self.assertEqual(c.compare(ed, detected(ed), valid), c.Comparison(10, True, True))

    def test_requires_terminal_detection_note_not_boolean(self):
        for ed in c.Edition:
            for bad in (True, None, *c.entry.checkpoints(ed)[:-1]):
                self.assertEqual(c.compare(ed, bad, c.expected(ed)), c.Comparison())
        self.assertEqual(c.compare(), c.Comparison())

    def test_cross_edition_speaker_or_species_refuses(self):
        a,b = tuple(c.Edition)
        scarlet = c.expected(a)
        self.assertIs(scarlet[2].edition_species, c.Carrier.KORAIDON)
        self.assertIs(c.expected(b)[2].edition_species, c.Carrier.MIRAIDON)
        self.assertEqual(c.compare(a, detected(b), scarlet), c.Comparison())
        self.assertEqual(c.compare(a, detected(a), c.expected(b)), c.Comparison())
        self.assertEqual(c.compare(a, detected(a), (*scarlet[:2],
            replace(scarlet[2], edition_species=c.Carrier.MIRAIDON), *scarlet[3:])), c.Comparison())

    def test_every_adjacent_inversion_rejected(self):
        for ed in c.Edition:
            valid = c.expected(ed)
            for i in range(9):
                self.assertEqual(c.compare(ed, detected(ed),
                    (*valid[:i], valid[i+1], valid[i], *valid[i+2:])), c.Comparison())

    def test_every_skipped_required_work_room_beat_refuses_completion(self):
        for ed in c.Edition:
            valid = c.expected(ed)
            for i in range(9):
                self.assertEqual(c.compare(ed, detected(ed), (*valid[:i], *valid[i+1:])), c.Comparison())
                self.assertFalse(c.compare(ed, detected(ed), valid[:i]).work_room_sequence_observed)

    def test_lift_instruction_cannot_be_placed_in_work_room_or_car(self):
        for ed in c.Edition:
            valid = c.expected(ed)
            for location in (c.Segment.WORK_ROOM, "inside_elevator"):
                altered = replace(valid[-1], segment=location)
                self.assertEqual(c.compare(ed, detected(ed), (*valid[:-1], altered)), c.Comparison())

    def test_boarding_and_unrelated_notes_out_of_scope(self):
        ed = c.Edition.VIOLET
        valid = c.expected(ed)
        for extra in (valid[-1], ("inside_elevator", "question_menu"), True):
            self.assertEqual(c.compare(ed, detected(ed), (*valid, extra)), c.Comparison())
        self.assertEqual(set(c.Comparison.__dataclass_fields__),
                         {"exact_prefix", "work_room_sequence_observed", "lift_instruction_observed"})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Dialogue))
    if not result.wasSuccessful() or result.testsRun != 7:
        raise SystemExit(1)
    report = {"editions": 2, "work_room_beats_per_edition": 9, "pre_boarding_instructions_per_edition": 1,
              "adjacent_inversions_rejected": 18, "skipped_work_room_beats_rejected": 18,
              "lift_activated": False, "boarding_or_travel_observed": False, "party_changed": False,
              "geometry_written": 0, "ids_allocated": 0, "events_written": 0, "save_writes": 0}
    receipt = json.dumps(report, sort_keys=True)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "Paldea-A13an-dialogo-e-instrucao.json").write_text(receipt + "\n", encoding="utf-8")
    print("PALDEA_A13AN_ZERO_LAB_DIALOGUE_OK " + receipt)
