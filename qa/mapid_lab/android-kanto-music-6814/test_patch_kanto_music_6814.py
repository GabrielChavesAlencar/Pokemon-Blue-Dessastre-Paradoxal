#!/usr/bin/env python3
"""Test owned 6814 patch contract without media, snapshots, games or saves."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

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

    def test_exact_identity_gate_and_end_to_end_fixture(self):
        with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as d:
            home, download = Path(h), Path(d)
            session, nonce = "session-"+"a"*32,"b"*32
            area = home/p.CACHE/p.REV
            session_dir = area/session
            stage = session_dir/"scratch"/(p.COMPILE+nonce)
            candidate = download/(p.PREFIX+nonce)
            compiled = download/(p.COMPILE+nonce)
            journal = session_dir/"candidate-private"/("workshop-export-candidate-"+nonce)
            def set_file(path, raw):
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                path.write_bytes(raw); path.chmod(0o600)
            def write(path, obj):
                raw = p.stable_json(obj)
                set_file(path,raw)
                return raw
            active = {"schema":1,"revision":p.REV,"session":session}
            write(area/"active.json",active)
            write(session_dir/".blue-mapid-termux-workshop.json",{**active,"channel":p.CHANNEL})
            raw_remap=write(candidate/p.REMAP,{"maps":p.MAPPING,"lab_only":True,
                                               "content_stage":"K06_CELADON_SERVICES_CI"})
            exe=b"fake fixture exe"; set_file(candidate/"Game.exe",exe)
            source_files={path:{"size":len(raw),"sha256":p.digest(raw)}
                          for path,raw in ((p.REMAP,raw_remap),("Game.exe",exe))}
            src_raw=write(stage/p.SOURCE,{"schema":2,"revision":p.REV,"channel":p.CHANNEL,
                                          "files":source_files})
            scope=p.digest(src_raw)
            before={"fake":None}
            authority={"schema":2,"scope_digest":scope,"nonce":nonce}
            write(stage/p.OWNER,{**authority,"channel":p.CHANNEL,"before_outputs":before})
            out=write(compiled/p.OUTPUT,{**authority,"counts":[42,2,2,1,20],
                       "before_outputs_sha256":p.digest(p.stable_json(before))})
            write(candidate/p.READY,{**authority,"schema":1})
            hashes={}
            for f in p.FIXED:
                if f == "mkxp.json":
                    raw=write(candidate/f,{"dataPathApp":"Android Verificacao "+nonce,
                                           "windowTitle":"Blue MapID - teste Android"})
                else:
                    raw=f.encode()
                    set_file(candidate/f,raw)
                hashes[f]=p.digest(raw)
            write(candidate/p.STAMP,{**authority,"schema":1,"channel":p.VERIFY_CHANNEL,
                                      "output_digest":p.digest(out),"files":hashes,"manual_play_verified":False})
            ledger={"schema":1,"source":p.identity(compiled.stat()),"download":p.identity(download.stat()),
                    "workshop":p.identity(candidate.stat()),"next":29041,"current":None,"inventory":"9"*64}
            write(journal/"state.json",ledger)
            for f in home.rglob("*"):
                if f.is_dir(): f.chmod(0o700)
            music=b"test track"
            path = candidate/"Audio/BGM/Kanto/test.mp3"
            set_file(path,music)
            track_sha=hashlib.sha1(f"blob {len(music)}\0".encode()+music).hexdigest()
            hfd=os.open(home,p.DIR); dfd=os.open(download,p.DIR)
            try:
                with patch.multiple(p, SESSION_FINGERPRINT=p.digest(session.encode()),
                                    NONCE_FINGERPRINT=p.digest(nonce.encode()),
                                    TRACKS={"test.mp3":[len(music),track_sha]}):
                    self.assertIn("pronta",p.execute(hfd,dfd,"verificar"))
                    self.assertFalse((candidate/"Data"/p.MANIFEST_NAME).exists())
                    write(journal/"state.json",{**ledger,"next":29040})
                    with self.assertRaisesRegex(ValueError,"exportação"):
                        p.execute(hfd,dfd,"aplicar")
                    write(journal/"state.json",ledger)
                    set_file(path,b"bad")
                    with self.assertRaisesRegex(ValueError,"tamanho alterado"):
                        p.execute(hfd,dfd,"aplicar")
                    set_file(path,music)
                    self.assertIn("93 locais",p.execute(hfd,dfd,"aplicar"))
                    self.assertEqual((candidate/"Data"/p.MANIFEST_NAME).read_bytes(),p.MANIFEST)
                    self.assertIn("Removido",p.execute(hfd,dfd,"desfazer"))
                    self.assertEqual((candidate/"Game.exe").read_bytes(),exe)
            finally:
                os.close(dfd); os.close(hfd)

if __name__ == "__main__":
    unittest.main(verbosity=2)
