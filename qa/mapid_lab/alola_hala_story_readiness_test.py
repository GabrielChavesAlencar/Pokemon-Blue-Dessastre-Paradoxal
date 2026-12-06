from copy import deepcopy
import json
import unittest

from alola_hala_story_readiness import (HERE, VARIANTS, CHAIN, candidate_party_fragment,
                                       section, validate_source_identity)


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


class StoryReadiness(unittest.TestCase):
    def setUp(self):
        self.args = [read(n) for n in ("alola_lab_candidate.json", "extended_registry.json",
                     "alola_verdant_trial_source_contract.json", "alola_hala_grand_trial_contract.json")]

    def test_fixed_order_and_both_unbound_party_variants(self):
        validate_source_identity(*self.args)
        self.assertEqual([mid for _, mid in CHAIN], [6032, 6037, 6036, 6012, 6012, 6010, 6000])
        self.assertEqual(VARIANTS["Ultra Sun"][:2], ("Dulse", "Zossie"))
        self.assertEqual(VARIANTS["Ultra Moon"][:2], ("Soliera", "Phyco"))
        common = b"Pokemon = FURFROU,13\n    Moves = GROWL,SANDATTACK,BABYDOLLEYES,HEADBUTT\n    Ability = FURCOAT\n"
        self.assertEqual(candidate_party_fragment("Ultra Sun"), common + b"    Gender = male\n")
        self.assertEqual(candidate_party_fragment("Ultra Moon"), common + b"    Gender = female\n")
        with self.assertRaises(KeyError):
            candidate_party_fragment("Sun")

    def test_no_reused_owner_or_active_world_gates(self):
        cases = ((1, lambda r: r["maps"].update({"other:x": {"id": 6037}})),
                 (2, lambda r: r.update(active=True)),
                 (3, lambda r: r.update(awards_live=True)),
                 (3, lambda r: r.update(region_linked=True)),
                 (3, lambda r: r.update(expected_receipts=["hala_qa_win"])))
        for offset, mutate in cases:
            inputs = deepcopy(self.args)
            mutate(inputs[offset])
            with self.assertRaises(ValueError):
                validate_source_identity(*inputs)

    def test_pbs_selector_cannot_silently_accept_duplicate_rows_or_keys(self):
        self.assertEqual(section("[TM54]\nMove = FALSESWIPE\n[OTHER]\nMove = FLY", "TM54"),
                         {"Move": "FALSESWIPE"})
        for pbs in ("[TM54]\nMove = A\n[TM54]\nMove = B", "[TM54]\nMove = A\nMove = B"):
            with self.assertRaises(ValueError):
                section(pbs, "TM54")
