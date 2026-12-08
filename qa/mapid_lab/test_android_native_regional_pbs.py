"""Exercise exact regional inventory through the same Ruby method call order."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from qa.mapid_lab.android_integrated_compile_receipt import record
from qa.mapid_lab.android_native_regional_pbs import PATHS, render_regional_inputs


class RegionalNativeInputs(unittest.TestCase):
    def test_restored_data_mtime_does_not_skip_full_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in PATHS:
                (root/name).parent.mkdir(exist_ok=True)
                (root/name).write_bytes((name+"\n").encode())
            bindings = {name:record((root/name).read_bytes()) for name in PATHS}
            pre, post = render_regional_inputs(bindings)
            stub = '''
module Kernel
  alias regional_fixture_require require
  def require(name)
    return false if name == "digest/sha2"
    regional_fixture_require(name)
  end
end
module Compiler
  extend self
  def get_all_pbs_files_to_compile
    {
      TownMap: ["town_map",nil],
      Connection: ["map_connections",["PBS/map_connections.txt"]],
      Encounter: ["encounters",["PBS/encounters.txt"]],
      TrainerType: ["trainer_types",nil],
      Trainer: ["trainers",["PBS/trainers_other.txt","PBS/trainers_kanto.txt"]],
      Metadata: ["metadata",nil],
      MapMetadata: ["map_metadata",["PBS/map_metadata.txt"]]
    }
  end
  def compile_pbs_files
    @actual = get_all_pbs_files_to_compile
  end
  def compile_all(must)
    compile_pbs_files if must
  end
  def main
    get_all_pbs_files_to_compile
    compile_all(false)
  end
  def assert_fixture
    raise "lost full graph" unless @actual[:Connection].last ==
        ["PBS/map_connections.txt","PBS/map_connections_kanto.txt"]
    raise "lost trainer paths" unless @actual[:Trainer].last ==
        ["PBS/trainers.txt","PBS/trainers_kanto.txt","PBS/trainers_other.txt"]
    raise "lost projected meta" unless @actual[:MapMetadata].last ==
        ["PBS/map_metadata.txt","PBS/map_metadata_kanto.txt"]
  end
end
'''
            run = stub + pre + "Compiler.main\n" + post + "Compiler.assert_fixture\n"
            result = subprocess.run(["ruby","-e",run],cwd=root,capture_output=True,timeout=20)
            self.assertEqual((result.returncode,result.stderr),(0,b""))
            changed = root/"PBS/map_metadata.txt"
            data = changed.read_bytes()
            changed.write_bytes(data.lower().replace(b"pbs",b"key"))
            bad = subprocess.run(["ruby","-e",run],cwd=root,capture_output=True,timeout=20)
            self.assertNotEqual(bad.returncode,0)
            self.assertIn(b"does not match owned content: PBS/map_metadata.txt",bad.stderr)

    def test_cannot_bind_partial_or_unknown_inventory(self):
        records = {name:record(b"") for name in PATHS}
        records.pop("PBS/trainers_kanto.txt")
        with self.assertRaisesRegex(ValueError,"exactly"):
            render_regional_inputs(records)


    def test_exact_partial_receipt_and_archive_retry_preserves_public_gate(self):
        from unittest.mock import patch
        from qa.mapid_lab import android_integrated_compile_receipt as cr
        from qa.mapid_lab import android_integrated_compile_handoff as hand
        from qa.mapid_lab.android_compiler_output_receipt import PAIR
        from qa.mapid_lab.android_integrated_no_json_upgrade import handoff
        from qa.mapid_lab.android_integrated_script_bridge import entries
        from qa.mapid_lab.android_joiplay_anchored_directory import rebind_exact_archive
        from qa.mapid_lab.android_joiplay_digest_retry_transaction import MAPS, RESET
        from qa.mapid_lab.android_joiplay_sos_native_merge_archive import seal_merged_archive
        from qa.mapid_lab.android_native_regional_pbs_archive import MARKER
        from qa.mapid_lab.android_native_regional_retry_plan import OBSERVED_PARTIAL, plan
        from qa.mapid_lab.test_android_compiler_output_receipt import sample
        from qa.mapid_lab.test_android_integrated_postcompile_v2 import OwnedCompilerV2
        from qa.mapid_lab.test_android_integrated_postcompile_plan import PostcompilePlan

        original = PostcompilePlan.make_archive
        def physical_crlf(self, active, main=None):
            main = (self.startup if main is None else main).replace(b"    Compiler.main\n",b"    Compiler.main\r\n")
            return original(self,active,main)

        fixture = OwnedCompilerV2()
        self.addCleanup(fixture.doCleanups)
        with patch.object(PostcompilePlan,"make_archive",physical_crlf):
            fixture.setUp()
        b = fixture.f.base
        nonce = b.owner["nonce"]
        old = seal_merged_archive(rebind_exact_archive((b.root/cr.ARCHIVE).read_bytes(),nonce),nonce)
        owner = dict(b.owner,compiler=record(old))
        blobs = {p:("source "+p).encode("ascii") for p in PATHS}
        files = dict(fixture.f.transport,**{p:record(v) for p,v in blobs.items()})
        archive_owner = cr.canonical_json(owner)
        files.update({cr.ARCHIVE:record(old),cr.OWNER:record(archive_owner)})
        inputs = {p:(b.files[p] if p in MAPS else sample(p) if p in files else None) for p in RESET}
        inputs.update({cr.ARCHIVE:old,cr.ENGINE_REQUEST:b"compile"})
        public = {}
        for p in RESET:
            if p in PAIR:
                public[p] = sample(p)
            elif p in MAPS:
                public[p] = b.files[MAPS[p]]
            else:
                public[p] = b.artifacts[p]
        token = hand.scope_bytes(owner)
        public.update({cr.ARCHIVE:old,cr.OWNER:archive_owner,cr.REQUEST:token,cr.ENGINE_REQUEST:None,
                       cr.ERROR:None,cr.STAGE:b"geography",hand.HANDOFF:handoff(owner,files),
                       cr.RECEIPT:token+b",42,2,2,1,20",cr.OUTPUT:cr.canonical_json(b.output)})
        journal = dict(schema=1,next=len(hand.order(files)),current=None,download=[1,11],
                       source=[1,22],workshop=[1,33],inventory=record(cr.canonical_json(files))["sha256"])
        probe = {p:record(public[p]) for p in OBSERVED_PARTIAL}
        with self.assertRaisesRegex(ValueError,"not the observed partial"):
            plan(b.source,owner,files,journal,inputs,public)
        revised, proposed, steps = plan(b.source,owner,files,journal,inputs,public,observed=probe)
        self.assertEqual(steps[0][1].path,cr.REQUEST)
        self.assertIsNone(steps[0][1].after)
        self.assertEqual([op.path for _,op in steps[1:4]],[cr.RECEIPT,cr.OUTPUT,cr.STAGE])
        self.assertEqual(steps[-1][1].after,token)
        new = next(op.after for loc,op in steps if loc=="private" and op.path==cr.ARCHIVE)
        self.assertEqual(record(new),revised["compiler"])
        self.assertEqual(proposed[cr.RECEIPT] if cr.RECEIPT in proposed else None,None)
        prior, after = entries(old),entries(new)
        self.assertEqual([a[1] for a,z in zip(prior,after) if a!=z],[b"Main"])
        main = next(row[2] for row in after if row[1]==b"Main")
        self.assertEqual(main.count(MARKER),1)
        self.assertLess(main.index(MARKER),main.index(b"    Compiler.main"))
        self.assertIn(b'# BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1',main)
        self.assertIn(b"make_sha256.call.update(",main)
        self.assertEqual(main.count(b"    Compiler.main\r\n"),1)
        syntax = subprocess.run(["ruby","-c"],input=b"def mainFunctionDebug\n"+main+b"\nend\n",
                                capture_output=True,timeout=15)
        self.assertEqual((syntax.returncode,syntax.stdout),(0,b"Syntax OK\n"))
        bad = dict(public,**{"Data/encounters.dat":b"not the native data"})
        with self.assertRaisesRegex(ValueError,"does not match its receipt"):
            plan(b.source,owner,files,journal,inputs,bad,observed=probe)


    def test_offline_bundle_uses_exact_regional_code(self):
        import ast
        import base64
        import importlib.util
        from hashlib import sha1
        root = Path(__file__).resolve().parents[2]
        bundle = root/"downloads/android-mapid/REPARAR-PBS-REGIONAL-MAPID-ANDROID.py"
        spec = importlib.util.spec_from_file_location("test_regional_bundle",bundle)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        ast.parse(module.RUNNER)
        for name in ("android_native_regional_pbs", "android_native_regional_pbs_archive",
                     "android_native_regional_retry_plan", "android_native_regional_retry_session",
                     "android_joiplay_digest_retry_session"):
            filename = name+".py"
            checksum, encoded = module.PATCHES[filename]
            raw = base64.b64decode(encoded,validate=True)
            self.assertEqual(raw,(Path(__file__).parent/filename).read_bytes())
            self.assertEqual(sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest(),checksum)
        self.assertIn("resume_prepared=True",module.RUNNER)
        self.assertIn('retry = sys.modules[package + "android_native_regional_retry_session"]',module.RUNNER)


    def test_regional_gate_rejects_equal_counts_with_legacy_ids(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from qa.mapid_lab import android_native_regional_output as guard

        def row(**fields):
            return SimpleNamespace(attrs={"@"+key:value for key,value in fields.items()})

        def headers(items):
            return ("\n".join("["+",".join(map(str,i if type(i) is tuple else (i,)))+"]" for i in items)
                    +"\n").encode()

        kanto = set(range(1,183))
        decades = set(range(9001,9185))
        world = kanto|decades|set(range(1000,1620))|{2000,2002,2003,2004,4002}
        self.assertEqual(len(world),991)
        encounters = {(9001+v%184,v//184) for v in range(749)}
        kanto_wild = {(v,0) for v in range(1,40)}
        pbs = {
            "PBS/map_metadata.txt":headers(sorted(decades)),
            "PBS/map_metadata_kanto.txt":headers(sorted(kanto)),
            "PBS/encounters.txt":headers(sorted(encounters)),
            "PBS/encounters_kanto.txt":headers(sorted(kanto_wild)),
            "PBS/trainer_types_kanto.txt":b"[YOUNGSTER_KANTO]\n",
            "PBS/trainers_kanto.txt":b'[YOUNGSTER_KANTO,"A, Jr.",0]\n',
        }
        tables = {p:p.encode() for p in guard.TABLES}
        dataset = {
            "Data/map_metadata.dat":{i:row(id=i) for i in kanto|decades|guard.NEW_METADATA},
            "Data/map_connections.dat":[[1,b"E",5,2,b"W",1]]*110,
            "Data/metadata.dat":{0:row(id=0,home=[9032,12,16,2])},
            "Data/town_map.dat":{0:row(point=[[1,2,b"name",b"desc",v] for v in range(9001,9102)])},
            "Data/encounters.dat":{
                (mid,v):row(map=mid,version=v,pbs_file_suffix=suffix)
                for source,suffix in ((encounters,b""),(kanto_wild,b"kanto"),({(4002,0)},b"unova"))
                for mid,v in source
            },
            "Data/trainer_types.dat":{0:row(id="YOUNGSTER_KANTO",pbs_file_suffix=b"kanto")},
            "Data/trainers.dat":{0:row(id=["YOUNGSTER_KANTO",b"A, Jr.",0],pbs_file_suffix=b"kanto")},
        }
        with patch.object(guard,"verify_output_family"), patch.object(
            guard,"compiled_load",side_effect=lambda b:dataset[b.decode()]
        ):
            self.assertEqual(guard.prove(pbs,tables,world)["kanto_trainers"],1)
            info = dataset["Data/map_metadata.dat"]
            del info[9001]
            info[7999] = row(id=7999)
            with self.assertRaisesRegex(ValueError,"metadata identities"):
                guard.prove(pbs,tables,world)
            del info[7999]
            info[9001] = row(id=9001)
            dataset["Data/metadata.dat"][0] = row(id=0,home=[32,12,16,2])
            with self.assertRaisesRegex(ValueError,"Home is not projected"):
                guard.prove(pbs,tables,world)
            dataset["Data/metadata.dat"][0] = row(id=0,home=[9032,12,16,2])
            dataset["Data/trainers.dat"][0] = row(id=["YOUNGSTER_KANTO",b"A, Jr.",0],pbs_file_suffix=b"")
            with self.assertRaisesRegex(ValueError,"trainer or trainer-type"):
                guard.prove(pbs,tables,world)


    def test_offline_regional_verifier_gates_export(self):
        import ast
        import base64
        import importlib.util
        from hashlib import sha1
        root = Path(__file__).resolve().parents[2]
        f = root/"downloads/android-mapid/VERIFICAR-PBS-REGIONAL-MAPID-ANDROID.py"
        spec = importlib.util.spec_from_file_location("test_regional_verify_bundle",f)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        parsed = ast.parse(module.RUNNER)
        name = "android_native_regional_output.py"
        checksum, encoded = module.PATCHES[name]
        raw = base64.b64decode(encoded,validate=True)
        self.assertEqual(raw,(Path(__file__).parent/name).read_bytes())
        self.assertEqual(sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest(),checksum)
        callback = [x for x in parsed.body if isinstance(x,ast.FunctionDef) and x.name=="verified_regional_candidate"]
        self.assertEqual(len(callback),1)
        tree = ast.unparse(callback[0])
        self.assertLess(tree.index("checked = verify_owned("),tree.index("return export.candidate("))
        self.assertIn("launcher.export_manual_candidate=verified_regional_candidate",module.RUNNER)
        self.assertIn("# BLUE_MAPID_ANDROID_EXACT_REGIONAL_PBS",module.RUNNER)
        self.assertNotIn("retry.migrate(",module.RUNNER)


    def test_alternate_lease_survives_interruption_and_is_read_back(self):
        from unittest.mock import patch
        from qa.mapid_lab import android_joiplay_digest_retry_session as owner
        from qa.mapid_lab.test_android_joiplay_sos_native_merge_archive import DigestRetry

        disk = DigestRetry()
        self.addCleanup(disk.doCleanups)
        leases = []

        def under_region_lease(private, download, parent, *, source, owner, checkpoint=None):
            lease = "fixture-regional-lease.json"
            leases.append(parent)
            return implementation._migrate(private,download,parent,source=source,owner=owner,
                checkpoint=checkpoint,lease=lease,planner=implementation.plan)

        implementation = owner
        with patch.object(implementation,"migrate",under_region_lease):
            disk.test_disk_retry_survives_interruption_without_touching_saves()
        self.assertTrue(leases)
        self.assertEqual(len(list(leases[0].glob("*/fixture-regional-lease.json"))),1)
        self.assertFalse(list(leases[0].glob("*/"+implementation.LEASE)))
