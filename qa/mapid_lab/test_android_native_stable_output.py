"""Native Ruby reader contract with simulated Android short/bad reads."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import unittest

from qa.mapid_lab.android_native_stable_output import REPLACEMENT


class TestStableNativeOutput(unittest.TestCase):
    def run_reader(self,mode):
        data=bytes(range(256))*6717
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"messages_game.dat"
            f.write_bytes(data)
            driver=r'''require "digest"
            make_sha256 = -> { Digest::SHA256.new }
            rel = ARGV.fetch(0)
            mode = ARGV.fetch(1)
            st = File.lstat(rel)
            opens = 0
            original = File.method(:open)
            File.define_singleton_method(:open) do |path, flags, &block|
              original.call(path,flags) do |fd|
                opens += 1
                if opens == 2 && mode == "mutate"
                  original.call(path,"r+b") { |out| out.write("z"); out.flush }
                end
                native = fd.method(:read)
                fd.define_singleton_method(:read) do |n|
                  raise "request too large" if n > 65536
                  return nil if mode == "truncated"
                  if mode == "short"
                    native.call([n,7013].min)
                  else
                    native.call(n)
                  end
                end
                block.call(fd)
              end
            end
            result = begin
'''+REPLACEMENT+r'''end
            puts result[1].fetch("sha256")
'''
            r=subprocess.run(["ruby","-e",driver,str(f),mode],capture_output=True,timeout=20)
            return r,sha256(data).hexdigest()

    def test_short_reads_over_one_megabyte_keep_exact_digest(self):
        r,expected=self.run_reader("short")
        self.assertEqual((r.returncode,r.stdout.decode().strip(),r.stderr),(0,expected,b""))

    def test_early_eof_and_same_size_mutation_rejected(self):
        for mode,expected in (("truncated",b"was truncated"),("mutate",b"digests disagree")):
            r,_=self.run_reader(mode)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(expected,r.stderr)

    def test_symlink_rejected_without_opening_the_target(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"inert.dat"
            target.write_bytes(b"safe")
            pointer=Path(d)/"messages_game.dat"
            pointer.symlink_to(target)
            driver='rel=ARGV[0]; st=File.lstat(rel); make_sha256=-> {raise "unexpected hash"}\n'
            r=subprocess.run(["ruby","-e",driver+REPLACEMENT,str(pointer)],capture_output=True,timeout=20)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b"not a direct regular file",r.stderr)


    def test_specific_stopped_output_never_counts_as_receipt(self):
        from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED
        from qa.mapid_lab.android_integrated_compile_receipt import ENGINE_REQUEST,ERROR,OUTPUT,RECEIPT,STAGE,record
        from qa.mapid_lab.android_native_stable_retry import EXPECTED,require_known_stopped_output
        from qa.mapid_lab.test_android_compiler_output_receipt import sample
        p={rel:sample(rel,2) for rel in STATIC_AUDITED}
        e=(b"Section404:317:in \x60block (2 levels) in mainFunctionDebug': Android output changed: Data/messages_game.dat (RuntimeError)\n"
           b"\tfrom Section404:309:in \x60open'\n")
        p.update({STAGE:b"geography",ENGINE_REQUEST:None,ERROR:e,OUTPUT:None,RECEIPT:None})
        known={k:record(p[k]) for k in EXPECTED}
        require_known_stopped_output({},p,known)
        with self.assertRaisesRegex(ValueError,"differs from the observed"):
            require_known_stopped_output({},p)
        for key,value,reason in (
            (RECEIPT,b"not a receipt","before writing a receipt"),
            (ERROR,e.replace(b"messages_game",b"messages_core"),"specific Android messages"),
            ("Data/map_metadata.dat",sample("Data/map_metadata.dat",3),"differs from the observed"),
        ):
            with self.assertRaisesRegex(ValueError,reason):
                require_known_stopped_output({},dict(p,**{key:value}),known)

    def test_patch_changes_only_reader_in_existing_regional_compiler(self):
        from qa.mapid_lab.android_integrated_compile_receipt import ARCHIVE,record
        from qa.mapid_lab.android_integrated_script_bridge import entries
        from qa.mapid_lab.android_joiplay_anchored_directory import rebind_exact_archive
        from qa.mapid_lab.android_joiplay_sos_native_merge_archive import seal_merged_archive
        from qa.mapid_lab.android_native_regional_pbs import PATHS
        from qa.mapid_lab.android_native_regional_pbs_archive import patch_regional_archive
        from qa.mapid_lab.android_native_stable_output import MARKER,OLD,patch_stable_output
        from qa.mapid_lab.test_android_integrated_postcompile_v2 import OwnedCompilerV2
        f=OwnedCompilerV2()
        self.addCleanup(f.doCleanups)
        f.setUp()
        b=f.f.base
        n=b.owner["nonce"]
        stock=seal_merged_archive(rebind_exact_archive((b.root/ARCHIVE).read_bytes(),n),n)
        bo=dict(b.owner,compiler=record(stock))
        owner,old=patch_regional_archive(b.source,bo,stock,{k:record(k.encode()) for k in PATHS})
        next_owner,new=patch_stable_output(b.source,owner,old)
        self.assertEqual(next_owner,dict(owner,compiler=record(new)))
        self.assertEqual([r[1] for r,s in zip(entries(old),entries(new)) if r!=s],[b"Main"])
        main=next(r[2] for r in entries(new) if r[1]==b"Main")
        self.assertIn(MARKER,main)
        self.assertNotIn(OLD.encode(),main)
        self.assertIn(b"BLUE_MAPID_ANDROID_EXACT_REGIONAL_PBS",main)
        syntax=subprocess.run(["ruby","-c"],input=b"def mainFunctionDebug\n"+main+b"\nend\n",
                              capture_output=True,timeout=15)
        self.assertEqual((syntax.returncode,syntax.stdout),(0,b"Syntax OK\n"))


    def test_exact_offline_bundle(self):
        import ast
        import base64
        import importlib.util
        from hashlib import sha1
        root=Path(__file__).resolve().parents[2]
        target=root/"downloads/android-mapid/REPARAR-LEITURA-MAPID-ANDROID.py"
        spec=importlib.util.spec_from_file_location("stable_native_fixture",target)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        ast.parse(module.RUNNER)
        for name in ("android_native_regional_retry_plan","android_native_stable_output","android_native_stable_retry"):
            file=name+".py"
            checksum, encoded=module.PATCHES[file]
            raw=base64.b64decode(encoded,validate=True)
            self.assertEqual(raw,(Path(__file__).parent/file).read_bytes())
            self.assertEqual(sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest(),checksum)
        self.assertIn('retry = sys.modules[package + "android_native_stable_retry"]',module.RUNNER)
        self.assertIn("resume_prepared=True",module.RUNNER)
        self.assertNotIn("RECEIPT.write",module.RUNNER)
