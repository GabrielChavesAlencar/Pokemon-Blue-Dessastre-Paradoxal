#!/usr/bin/env python3
"""Test owned 6814 patch contract without media, snapshots, games or saves."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import patch_kanto_music_6814 as p
from qa.mapid_lab.android_kanto_overworld_music import active_relative_paths
from scripts.music.compile_kanto_music import compile_bytes

ROOT = Path(__file__).resolve().parents[3]

class PatchTests(unittest.TestCase):
    def test_payload_matches_real_compiler(self):
        catalog = json.loads((ROOT/"data/kanto-music.json").read_bytes())
        mapping_file = json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_bytes())
        expected = {str(x["source_id"]):x["candidate_id"] for x in mapping_file["maps"].values()}
        supplements = mapping_file["supplements"]["k06_celadon_services"]["maps"]
        self.assertEqual({**expected,**{str(x["source_id"]):x["candidate_id"] for x in supplements.values()}}, p.MAPPING)
        with tempfile.TemporaryDirectory() as td:
            game = Path(td)
            data = game/"Data"; data.mkdir()
            for mid in expected.values():
                (data/f"Map{mid:03d}.rxdata").touch()
            for row in catalog["files"]:
                dest = game/row["game_path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.touch()
            raw, report = compile_bytes(ROOT, game, expected)
        self.assertFalse(report["missing_audio"])
        lines = raw.splitlines(keepends=True)
        self.assertEqual(lines[0]+b"".join(r for r in lines[1:] if r.startswith((b"SCOPE\t",b"MAP\t"))), p.MANIFEST)
        self.assertEqual({a.split("/")[-1] for a in active_relative_paths(p.MANIFEST,p.MAPPING)},p.TRACKS.keys())
        actual = {row["filename"]:[row["bytes"],row["git_blob_sha"]] for row in catalog["files"] if row["filename"] in p.TRACKS}
        self.assertEqual(actual,p.TRACKS)
        self.assertEqual(report["active_map_bindings"],93)
        self.assertEqual(len(p.TRACKS),17)

    def test_exclusive_write_idempotent_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            unrelated=root/"unrelated.txt"; unrelated.write_bytes(b"original")
            fd=os.open(root,p.DIR)
            try:
                self.assertIn("pronta",p.update_manifest(fd,"verificar",lambda:None))
                self.assertFalse((root/p.MANIFEST_NAME).exists())
                self.assertIn("93 locais",p.update_manifest(fd,"aplicar",lambda:None))
                self.assertEqual((root/p.MANIFEST_NAME).read_bytes(),p.MANIFEST)
                self.assertIn("já aplicado",p.update_manifest(fd,"aplicar",lambda:None))
                self.assertIn("Removido",p.update_manifest(fd,"desfazer",lambda:None))
                self.assertFalse((root/p.MANIFEST_NAME).exists())
                self.assertEqual(unrelated.read_bytes(),b"original")
            finally:
                os.close(fd)

    def test_unknown_or_link_never_replaced_or_removed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); dest=root/p.MANIFEST_NAME
            other=root/"other"; other.write_bytes(b"unrelated")
            fd=os.open(root,p.DIR)
            try:
                dest.write_bytes(b"other manifest")
                for action in ("aplicar","desfazer"):
                    with self.assertRaises(ValueError):
                        p.update_manifest(fd,action,lambda:None)
                self.assertEqual(dest.read_bytes(),b"other manifest")
                dest.unlink(); dest.symlink_to(other)
                with self.assertRaises(OSError):
                    p.update_manifest(fd,"aplicar",lambda:None)
                self.assertTrue(dest.is_symlink())
                self.assertEqual(other.read_bytes(),b"unrelated")
            finally:
                os.close(fd)

    def test_refuse_before_writing_when_origin_missing(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as d:
            home=os.open(h,p.DIR); download=os.open(d,p.DIR)
            try:
                with self.assertRaises(FileNotFoundError):
                    p.execute(home,download,"aplicar")
                self.assertEqual(os.listdir(download),[])
            finally:
                os.close(download); os.close(home)

    def test_interrupted_operation_cleans_only_its_new_file(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            fd=os.open(root,p.DIR)
            n=[0]
            def confirm():
                n[0]+=1
                if n[0]==2:
                    raise ValueError("owner changed during final check")
            try:
                with self.assertRaises(ValueError):
                    p.update_manifest(fd,"aplicar",confirm)
                self.assertFalse((root/p.MANIFEST_NAME).exists())
            finally:
                os.close(fd)

if __name__ == "__main__":
    unittest.main(verbosity=2)
