"""Detached K11 collision proof. The first free ID is a proposal, not an allocation."""
import ast
from copy import deepcopy
from hashlib import sha1
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from urllib.request import urlopen

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
HOST = "https://raw.githubusercontent.com"
PATH_REGISTRY = "qa/mapid_lab/extended_registry.json"
WINDOWS = "424a6226e14617e2dd89a07e9b03bf44ef75b9bf"
TRAVEL = "50db5b29a6dc91afe80150424a159a5dd241d955"
ANDROID = "b9ac708127c3b79b77c468b0727116277a01d2e0"
PENDING_ELM = "d5cb634677db1fe102b3b1020b3fe348e646b76f"
REGISTRY_BLOB = "0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"
K11_KEY = "kalos:xy:final_weapon_chamber"
PERIMETER = "kalos:xy:hq_flare_perimetro"
PROPOSAL = 5165
ROOT = Path(__file__).resolve().parents[2]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(blob, expected):
    header = b"blob " + str(len(blob)).encode("ascii") + b"\x00"
    require(bool(blob) and sha1(header + blob).hexdigest() == expected, "Git blob differs from pinned audit source")
    return blob


def fetch(ref, path, blob):
    with urlopen(f"{HOST}/{REPO}/{ref}/{path}", timeout=20) as response:
        bounded = response.read(1_500_001)
    require(len(bounded) <= 1_500_000, "oversized pinned source")
    return pinned(bounded, blob)


def assignment(source, name):
    rows = [statement.value for statement in ast.parse(source).body
            if isinstance(statement, ast.Assign) and len(statement.targets) == 1
            and isinstance(statement.targets[0], ast.Name) and statement.targets[0].id == name]
    require(len(rows) == 1, f"{name}: expected exact literal declaration")
    return ast.literal_eval(rows[0])


def analyze(registry, windows_raw, travel_raw, android_raw, pending_raw, catalog, overlays, hq_source):
    require(windows_raw == travel_raw == android_raw, "the three cross-platform registry snapshots differ")
    base = registry.parse(windows_raw)
    pending = registry.parse(pending_raw)
    registry.audit_transition(base, pending)
    require(set(pending["maps"]) - set(base["maps"]) == {"johto:elm_laboratory"} and
            pending["maps"]["johto:elm_laboratory"]["id"] == 1074 and
            all(pending["maps"][k] == v for k, v in base["maps"].items()) and
            pending["quarantine"] == base["quarantine"], "pending Elm ledger contains an unexpected change")
    require(catalog["schema"] == "blue-mapid-kalos-xy-candidate-v1", "unexpected Kalos catalog schema")
    kalos = {k: v for k, v in base["maps"].items() if v["owner"] == "kalos"}
    rows = catalog["maps"]
    require(len(kalos) == len(rows) == 165 and len({row["key"] for row in rows}) == 165 and
            all(row["id"] == kalos.get(row["key"], {}).get("id") and
                kalos[row["key"]]["state"] == "reserved" and
                kalos[row["key"]]["evidence"] == "klr01:authored:" + row["geometry_sha256"] for row in rows),
            "Kalos catalog and registry ownership differ")
    require({row["id"] for row in rows} == set(range(5000, 5165)), "Kalos reservation span drifted")
    require(kalos[PERIMETER]["id"] == 5062 and K11_KEY not in base["maps"], "perimeter or chamber identity changed")
    events = assignment(hq_source, "ACTIONS")["HQ_FLARE_PERIMETRO"]
    require((4303, (12, 4), "HQ_DEEP_SEAL", "deep_seal") in events, "existing perimeter seal was not verified")
    require(4303 != PROPOSAL and PROPOSAL not in overlays and
            overlays == (999, 1000, 1001, 5000, 9000, 9999, 10000), "unexpected Android pilot IDs or proposed collision")
    require(registry.BLOCKS["kalos"] == (5000, 5999), "Kalos allocation block changed")
    for ledger in (base, pending):
        require(PROPOSAL not in registry.validate(ledger) and str(PROPOSAL) not in ledger["quarantine"],
                "proposed MapID already held")
        trial = deepcopy(ledger)
        require(registry.reserve(trial, K11_KEY, "k11:disposable-audit-only") == PROPOSAL,
                "the real registry allocator no longer selects this candidate")
        registry.audit_transition(ledger, trial)
        require(K11_KEY not in ledger["maps"], "ledger was mutated during detached check")
    return {"classification": "candidate_not_allocated", "candidate": PROPOSAL, "key": K11_KEY,
            "same_registry_snapshots": 3, "registry_rows": len(base["maps"]),
            "pending_registry_rows": len(pending["maps"]), "kalos_reserved_rows": len(rows),
            "perimeter_map_id": 5062, "perimeter_sealed_event": 4303,
            "android_pilot_special_slot_in_kalos_block": 5000,
            "candidate_absent_in_android_pilot": True, "ledger_changed": False,
            "art_review_required": True, "platform_mount_needed": True}


def checked_inputs(tmp):
    registry_py = fetch(WINDOWS, "qa/mapid_lab/registry.py", "37a357051a1fb74b5a7aad01fac76bfff251a920")
    path = tmp / "registry.py"
    with path.open("xb") as f:
        f.write(registry_py)
    spec = importlib.util.spec_from_file_location("pinned_mapid_registry", path)
    registry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(registry)
    common = [fetch(ref, PATH_REGISTRY, REGISTRY_BLOB) for ref in (WINDOWS, TRAVEL, ANDROID)]
    pending = fetch(PENDING_ELM, PATH_REGISTRY, "93f2cf0a423b2e22575d0f39006651b174f7d167")
    catalog = json.loads(fetch(WINDOWS, "qa/mapid_lab/kalos_lab_candidate.json",
                               "d226d569e872c33b6655b2b41bec30efa45ccd21"))
    overlays = assignment(fetch(ANDROID, "qa/mapid_lab/verify_android_pilot_overlay.py",
                                "a534f305aef364c018fc91d42ddf1bb539212c11"), "IDS")
    hq = pinned((ROOT / "scripts/regions/kalos_flare_hq.py").read_bytes(),
                "c48243801e11a221922faced61116cf2bf1bf6c6")
    return (registry, *common, pending, catalog, overlays, hq)


def tests(inputs):
    class OwnershipTests(unittest.TestCase):
        def test_pinned_real_registry_and_allocator(self):
            proof = analyze(*inputs)
            self.assertEqual((proof["candidate"], proof["registry_rows"], proof["pending_registry_rows"]),
                             (5165, 952, 953))
            self.assertFalse(proof["ledger_changed"])

        def mutate(self, index, change):
            args = list(inputs)
            args[index] = change(args[index])
            return analyze(*args)

        def test_platform_mismatch_refused(self):
            with self.assertRaisesRegex(ValueError, "snapshots differ"):
                self.mutate(3, lambda raw: raw + b" ")

        def test_android_collision_refused(self):
            with self.assertRaisesRegex(ValueError, "pilot IDs"):
                self.mutate(6, lambda ids: ids + (5165,))

        def test_catalog_renumber_refused(self):
            def move(catalog):
                changed = deepcopy(catalog)
                changed["maps"][0]["id"] = 5165
                return changed
            with self.assertRaisesRegex(ValueError, "ownership differ"):
                self.mutate(5, move)

        def test_perimeter_change_refused(self):
            with self.assertRaisesRegex(ValueError, "seal was not verified"):
                self.mutate(7, lambda hq: hq.replace(b"(4303, (12, 4)", b"(4303, (13, 4)"))

        def test_additional_pending_reservation_refused(self):
            def extend(raw):
                reg = inputs[0].parse(raw)
                self.assertEqual(inputs[0].reserve(reg, "kalos:xy:other_test", "test:pending-conflict"), 5165)
                return json.dumps(reg).encode()
            with self.assertRaisesRegex(ValueError, "unexpected change"):
                self.mutate(4, extend)

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OwnershipTests))
    require(result.wasSuccessful() and result.testsRun == 6, "detached reservation checks failed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="k11-pinned-mapid-audit-") as folder:
        inputs = checked_inputs(Path(folder))
        tests(inputs)
        print("KALOS_K11_UNASSIGNED_MAPID_CANDIDATE " + json.dumps(analyze(*inputs), sort_keys=True))
