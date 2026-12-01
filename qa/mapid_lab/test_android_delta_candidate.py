import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import unittest

from android_delta_candidate import candidate,lab_map_match


ROOT=Path(__file__).resolve().parents[2]
CHECKED_IDS=(999,1000,10_000)
SLOT="Data/File A.rxdata"
EXTRA="Data/Map1001.rxdata"
SYNTH_MARKER="Data/blue-update.json"


def map_file(i):
    return f"Data/Map{i:03d}.rxdata"


def put(root,name,data):
    target=root/name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
    return target


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()


def abrupt_commit(ns,root,stage,delta,manifest,backup,marker,expected_files):
    ns["commit_local"](root,stage,delta,manifest,backup,
                       verify=lambda _:os._exit(83),before_marker=marker,
                       before_files=expected_files,baseline="synthetic-original")


class DeltaCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=Path(os.environ.get("MAPID_ANDROID_SOURCE_ROOT",str(ROOT)))
        cls.ns=candidate(base)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="blue-mapid-android-static-")
        self.addCleanup(tmp.cleanup)
        self.temp=Path(tmp.name).resolve()
        self.root=self.temp/"installed-qa"
        self.stage=self.temp/"staged-qa"
        self.root.mkdir()
        self.stage.mkdir()
        self.backup=self.temp/"backup"
        self.old={"revision":"synthetic-original","files":{}}
        for i in CHECKED_IDS:
            self.seed(map_file(i),f"synthetic map {i} original".encode())
        for name in self.ns["K05_RUNTIME"] | self.ns["K05_COMPILED"]:
            self.seed(name,b"unchanged QA-only runtime")
        self.seed(map_file(998),b"synthetic local map 998")
        self.old_marker=encoded(self.old)
        put(self.root,SYNTH_MARKER,self.old_marker)
        put(self.root,SLOT,b"not a real save; synthetic preservation sentinel")
        self.protected=tuple(self.old["files"])+(SLOT,SYNTH_MARKER)
        self.origin=self.snapshot(self.protected)

    def seed(self,name,data):
        self.old["files"][name]=self.ns["manifest_row"](put(self.root,name,data))
        put(self.stage,name,data)

    def snapshot(self,names):
        return {n:sha((self.root/n).read_bytes()) if (self.root/n).is_file() else None for n in names}

    def select(self,*owned, extra=(), installed=None):
        owner={"maps":{f"synthetic_{i}":i for i in owned},
               "installed_sha256":{n:"placeholder for prior compiler phase" for n in (*map(map_file,owned),*extra)}}
        return self.ns["local_delta"](self.root,self.stage,self.old if installed is None else installed,owner)

    def test_canonical_ids_and_aliases(self):
        for i in (1,32,*CHECKED_IDS):
            self.assertEqual(int(lab_map_match(map_file(i))[1]),i)
        for stale in ("Data/Map000.rxdata","Data/Map10001.rxdata","Data/Map0999.rxdata",
                      "data/Map1000.rxdata","Data/map1000.rxdata","Data/Map١٠٠٠.rxdata",
                      "Data/Map+1000.rxdata"):
            with self.subTest(stale=stale),self.assertRaises(ValueError):
                lab_map_match(stale)
        self.assertIsNone(lab_map_match("Data/MapInfos.rxdata"))
        self.assertIsNone(lab_map_match("Data/PluginScripts.rxdata"))

    def test_foreign_999_1000_10000_each_missing_or_tampered(self):
        for i in CHECKED_IDS:
            name=map_file(i)
            path=self.stage/name
            old=path.read_bytes()
            for operation in ("missing","tampered"):
                with self.subTest(i=i,operation=operation):
                    if operation=="missing":
                        path.unlink()
                    else:
                        path.write_bytes(b"wrong synthetic map")
                    with self.assertRaisesRegex(ValueError,"mapa fora de Kanto"):
                        self.select(998)
                    self.assertEqual(self.snapshot(self.protected),self.origin)
                    path.write_bytes(old)

    def test_non_owner_missing_existing_guarded_asset(self):
        for i in CHECKED_IDS:
            with self.subTest(i=i):
                with self.assertRaisesRegex(ValueError,"Caminho não aceito"):
                    self.select(998,extra=(map_file(i),))
        # Also ensure first-time write cannot bypass ownership or save bans.
        put(self.stage,EXTRA,b"new unrelated map")
        with self.assertRaisesRegex(ValueError,"Caminho não aceito"):
            self.select(998,extra=(EXTRA,))
        with self.assertRaisesRegex(ValueError,"Caminho não aceito"):
            self.select(998,extra=(SLOT,))
        self.assertEqual(self.snapshot(self.protected),self.origin)

    def test_owned_maps_source_and_installed_tamper_are_detected(self):
        for i in CHECKED_IDS:
            with self.subTest(i=i):
                name=map_file(i)
                original=(self.root/name).read_bytes()
                put(self.stage,name,b"candidate payload")
                put(self.root,name,b"tampered synthetic installed map")
                with self.assertRaisesRegex(ValueError,"Arquivo original mudou"):
                    self.select(i)
                put(self.root,name,original)
                (self.stage/name).unlink()
                with self.assertRaisesRegex(ValueError,"perdeu um arquivo"):
                    self.select(i)
                put(self.stage,name,original)
        self.assertEqual(self.snapshot(self.protected),self.origin)

    def changed_plan(self):
        owned=(*CHECKED_IDS,1001)
        expected={map_file(i):f"synthetic new {i}".encode() for i in owned}
        for name,data in expected.items():
            put(self.stage,name,data)
        delta=self.select(*owned)
        self.assertEqual(delta,{name:{"size":len(data),"sha256":sha(data)} for name,data in expected.items()})
        manifest={"revision":"synthetic-next","files":{**self.old["files"],**delta}}
        return owned,delta,manifest,{n:self.old["files"].get(n) for n in delta}

    def test_byte_exact_rollback_then_repeat_success_then_nothing_to_do(self):
        owned,delta,manifest,before=self.changed_plan()
        def fail_after_writes(root):
            self.assertEqual(self.snapshot(delta),{n:v["sha256"] for n,v in delta.items()})
            self.assertEqual((root/SYNTH_MARKER).read_bytes(),self.old_marker)
            raise RuntimeError("controlled QA failure")
        with self.assertRaisesRegex(RuntimeError,"controlled QA"):
            self.ns["commit_local"](self.root,self.stage,delta,encoded(manifest),self.backup,verify=fail_after_writes,
                                    before_marker=self.old_marker,before_files=before)
        self.assertEqual(self.snapshot(self.protected),self.origin)
        self.assertFalse((self.root/EXTRA).exists())
        self.assertIsNone(self.ns["recovery_plan"](self.root))
        self.assertIsNone(self.ns["recover_source_install"](self.root,None,True))
        self.assertEqual(self.ns["commit_local"](self.root,self.stage,delta,encoded(manifest),self.backup,
                                                 before_marker=self.old_marker,before_files=before),len(delta))
        new_contents=self.snapshot((*self.protected,EXTRA))
        self.assertEqual(new_contents[SLOT],self.origin[SLOT])
        self.assertEqual(new_contents[map_file(998)],self.origin[map_file(998)])
        self.assertEqual(new_contents[SYNTH_MARKER],sha(encoded(manifest)))
        self.assertEqual(self.select(*owned,installed=manifest),{})
        self.assertIsNone(self.ns["recover_source_install"](self.root,None,True))
        self.assertEqual(self.snapshot((*self.protected,EXTRA)),new_contents)

    @unittest.skipUnless(os.name=="posix","isolated Linux crash recovery proof")
    def test_abrupt_crash_recovered_once_then_idempotent(self):
        owned,delta,manifest,before=self.changed_plan()
        p=multiprocessing.get_context("fork").Process(target=abrupt_commit,
            args=(self.ns,self.root,self.stage,delta,encoded(manifest),self.backup,self.old_marker,before))
        p.start()
        p.join(12)
        if p.is_alive():
            p.kill()
            p.join()
        self.assertEqual(p.exitcode,83)
        self.assertEqual((self.root/SYNTH_MARKER).read_bytes(),self.old_marker)
        self.assertEqual(self.snapshot(delta),{n:v["sha256"] for n,v in delta.items()})
        with self.ns["update_lock"](self.root):
            receipt=self.ns["recovery_plan"](self.root)
            self.assertEqual(set(receipt["rows"]),set(delta)|{SYNTH_MARKER})
            self.assertNotIn(SLOT,receipt["rows"])
            self.assertEqual(self.ns["recover_under_lock"](self.root,self.backup,receipt),"rolled_back")
        self.assertEqual(self.snapshot(self.protected),self.origin)
        self.assertFalse((self.root/EXTRA).exists())
        self.assertIsNone(self.ns["recover_source_install"](self.root,None,True))
        self.assertEqual(self.select(*owned),delta)
