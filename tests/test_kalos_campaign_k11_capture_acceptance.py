"""Verify QA matrix and actual closed topology; nothing is mounted."""
import ast
from collections import defaultdict
import json
from pathlib import Path
import unittest

from qa.kalos_campaign.k11_capture_acceptance import disposition

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "qa/kalos_campaign/k11_capture_acceptance.json"
SOURCE = ROOT / "scripts/regions"
DRAFT = dict(party_free=1, box_free=1, result=4, same_attempt=True,
             capacity_rechecked_before_capture=True, exact_encounter_instance=True,
             owned_delta=1, storage_destinations=1)


def edges(name):
    tree = ast.parse((SOURCE / name).read_text(encoding="utf-8"))
    statement = next(node for node in tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == "EDGES" for t in node.targets))
    return ast.literal_eval(statement.value)


class CaptureAcceptance(unittest.TestCase):
    def test_all_data_only_cases_and_unselected_production(self):
        spec = json.loads(DATA.read_text())
        self.assertEqual(spec["scope"], "QA_ONLY_NO_RUNTIME_OR_ROUTE_AUTHORIZATION")
        self.assertIsNone(spec["version_choice"])
        self.assertIsNone(spec["capture_objective"])
        self.assertIs(spec["production_completion_allowed"], False)
        self.assertEqual(disposition(DRAFT), "qa_candidate_needs_native_proof")
        for case in spec["cases"]:
            with self.subTest(case["name"]):
                self.assertEqual(disposition(DRAFT | case["patch"]), case["expected"])

    def test_guard_false_values_reject_unknown_context_and_receipt(self):
        for key, val in (("result", 1.0), ("owned_delta", True),
                         ("storage_destinations", 1.0), ("party_free", -1),
                         ("same_attempt", 1), ("exact_encounter_instance", 1)):
            with self.subTest(key):
                self.assertNotEqual(disposition(DRAFT | {key: val}), "qa_candidate_needs_native_proof")

    def test_existing_hq_topology_has_no_r18_route_and_egress_survives(self):
        hq = edges("kalos_flare_hq.py")
        egress = edges("kalos_flare_egress.py")
        downstream = edges("kalos_couriway.py")
        # May include future local routes, but the full authored subgraph is
        # not permitted to link the sealed HQ with the disconnected R18 pilot.
        graph = defaultdict(set)
        for src, dst in hq + egress + downstream:
            graph[src].add(dst)
            graph[dst].add(src)
        reach, queue = set(), ["GEOSENGE"]
        while queue:
            node = queue.pop()
            if node not in reach:
                reach.add(node)
                queue.extend(graph[node] - reach)
        self.assertIn("HQ_FLARE_PERIMETRO", reach)
        self.assertIn("HQ_FLARE_SAIDA_SERVICO", reach)
        self.assertNotIn("R18", reach)
        self.assertNotIn("COURIWAY", reach)
        self.assertEqual(egress, (("HQ_FLARE_PERIMETRO", "HQ_FLARE_SAIDA_SERVICO"),
                                  ("HQ_FLARE_SAIDA_SERVICO", "GEOSENGE")))
        runtime = (SOURCE/"KalosFlareHQ.rb").read_text(encoding="utf-8")
        deep = runtime.split("def self.deep_seal", 1)[1].split("def self.battle_allowed?", 1)[0]
        self.assertIn("continua fechado", deep)
        self.assertNotIn("pbTransfer", deep)
        self.assertNotIn("WildBattle", runtime)
        self.assertNotIn("k11_capture_acceptance", runtime)


if __name__ == "__main__":
    unittest.main(verbosity=2)
