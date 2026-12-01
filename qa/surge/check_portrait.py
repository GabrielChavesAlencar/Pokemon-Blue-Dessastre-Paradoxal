"""Exercise the exact Kanto generator and portrait repair without an installed game."""
import ast
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
STOCK = Path(sys.argv.pop(1))
REGIONS = ROOT / "scripts/regions"


def pieces(path, defs=(), assigned=(), env=None):
    src = ast.parse(path.read_text(encoding="utf8"))
    keep = [v for v in src.body if
            (isinstance(v, ast.FunctionDef) and v.name in defs) or
            (isinstance(v, ast.Assign) and any(isinstance(t, ast.Name) and t.id in assigned for t in v.targets))]
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(path), "exec"), env)
    return env


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class SurgeRegression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.game = self.root / "test-game"
        self.gfx = self.game / "Graphics/Trainers"
        self.data = self.game / "Data"
        self.pbs = self.game / "PBS"
        for p in (self.gfx, self.data, self.pbs, self.root / "drafts"):
            p.mkdir(parents=True)
        self.alias = self.gfx / "BLUE_KANTO_LEADER_SURGE.png"
        self.legacy = self.gfx / "ENGINEER.png"
        self.source = self.gfx / "LEADER_Surge.png"
        for f in (self.legacy, self.source):
            shutil.copyfile(STOCK / f.name, f)
        shutil.copyfile(STOCK / "trainer_types.txt", self.pbs / "trainer_types.txt")
        self.assertEqual(sha(self.legacy), "fe500ea95bf46f6eb9d2c285f83047dc2e5aeb91ede16359f2b6342e9c38092a")
        self.assertEqual(sha(self.source), "6247c37d5ea0f64d74bd857af01680ee00d939baf94c88f8824888446cc8c2fe")
        self.e = dict(re=re, Path=Path, os=os, hashlib=hashlib, json=json, tempfile=tempfile, shutil=shutil,
                      datetime=datetime, timezone=timezone, ROOT=self.root, MARKER=Path("Data/blue-kanto-start.txt"),
                      LOCATION_NAMES={}, PORTRAITS=("BLUE_KANTO_LEADER_SURGE.png", "BLUE_KANTO_ENGINEER.png"))
        pieces(REGIONS / "pilot.py", ("install_pbs",), ("TYPES",), self.e)
        actual = self.e["TYPES"]
        self.assertEqual(actual["LEADER_SURGE"], "LEADER_Surge")
        self.assertEqual(actual["ENGINEER"], "ENGINEER")
        self.e["TYPES"] = {k: actual[k] for k in ("LEADER_SURGE", "ENGINEER")}
        pieces(REGIONS / "pbs.py", ("read_blocks",), ("HEADER",), self.e)
        pieces(REGIONS / "install_kanto.py", ("repair_portraits","recorded_hashes","digest","atomic"), env=self.e)
        (self.root / "connections-preview.txt").write_text("")
        for f in ("encounters","trainers"):
            (self.root / "drafts" / f"{f}.txt").write_text("unchanged fixture")
        self.manifest = self.data / "blue-kanto-install.json"
        (self.data / "blue-kanto-start.txt").write_text("fixture")
        shutil.copyfile(self.legacy, self.gfx / "BLUE_KANTO_ENGINEER.png")

    def test_clean_generator_only_changes_surge_identity(self):
        self.e["install_pbs"](self.root, self.game, {}, {"maps":{}})
        self.assertEqual(sha(self.alias), sha(self.source))
        self.assertEqual(sha(self.gfx / "BLUE_KANTO_ENGINEER.png"), sha(self.legacy))
        blocks = self.e["read_blocks"](self.pbs / "trainer_types_kanto.txt")
        upstream = self.e["read_blocks"](self.pbs / "trainer_types.txt")
        old = upstream["ENGINEER"]
        self.assertEqual(blocks["BLUE_KANTO_ENGINEER"], old)
        self.assertEqual(blocks["BLUE_KANTO_LEADER_SURGE"],
                         ["Name = Gym Leader" if x.startswith("Name") else x for x in old])
        self.assertEqual((self.pbs / "trainers_kanto.txt").read_text(), "unchanged fixture")

    def test_existing_recorded_placeholder_repair(self):
        shutil.copyfile(self.legacy, self.alias)
        self.manifest.write_text(json.dumps({"schema":1,"installed_sha256":{
            "Graphics/Trainers/BLUE_KANTO_LEADER_SURGE.png":sha(self.legacy)}}))
        plan = self.e["repair_portraits"](self.game)
        self.assertEqual(len(plan["known_placeholder_replacements"]), 1)
        self.assertEqual(sha(self.alias), sha(self.legacy))
        repaired = self.e["repair_portraits"](self.game, True)
        self.assertEqual(sha(self.alias), sha(self.source))
        self.assertEqual(sha(Path(repaired["backup"]) / "Graphics/Trainers/BLUE_KANTO_LEADER_SURGE.png"),sha(self.legacy))
        self.assertEqual(self.e["repair_portraits"](self.game)["status"], "already_correct")

    def test_manifest_failure_restores_recorded_old_portrait(self):
        shutil.copyfile(self.legacy, self.alias)
        old_manifest = json.dumps({"schema":1,"installed_sha256":{
            "Graphics/Trainers/BLUE_KANTO_LEADER_SURGE.png":sha(self.legacy)}}).encode()
        self.manifest.write_bytes(old_manifest)
        actual_atomic = self.e["atomic"]
        def fail_on_new_manifest(path, data):
            if path == self.manifest and data != old_manifest:
                raise OSError("simulated failure")
            actual_atomic(path, data)
        self.e["atomic"] = fail_on_new_manifest
        with self.assertRaisesRegex(OSError, "simulated failure"):
            self.e["repair_portraits"](self.game, True)
        self.assertEqual(self.manifest.read_bytes(), old_manifest)
        self.assertEqual(sha(self.alias), sha(self.legacy))

    def test_unknown_or_unrecorded_alias_never_overwritten(self):
        for raw in (b"unknown-custom", self.legacy.read_bytes()):
            self.alias.write_bytes(raw)
            self.manifest.write_text(json.dumps({"schema":1,"installed_sha256":{}}))
            with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
                self.e["repair_portraits"](self.game, True)
            self.assertEqual(self.alias.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
