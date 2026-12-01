import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zlib

from qa.unified_campaign import johto_mixed_native_ci as native
from qa.unified_campaign import johto_windows_mixed_trial as mixed
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

ROWS = [("KANTO",250,25,7,40,12,26),("HOENN",700,25,6,40,13,27),("JOHTO",695,6,7,14,11,51)]
TOKEN = "e" * 24
MAIN = """def main
    PluginManager.runPlugins
    Compiler.main
    Game.set_up_system
end
"""


class MixedNativeTests(unittest.TestCase):
    def test_attestation_exact_bytes_and_fresh_receipt_parity(self):
        record={"schema":1,"status":"WINDOWS_SHARED_MIXED_STRUCTURAL_TRIAL_NOT_INSTALLABLE",
                "snapshot_maps":600,"result_map_count":677,"kanto_maps_receipt_verified":182,
                "hoenn_maps_receipt_verified":211,"index_before_sha256":mixed.SHARED_INDEX_SHA,
                "engine_booted":False,"reference_review_complete":False,"safe_to_merge":False,
                "can_install":False,"allocations":[]}
        raw=json.dumps(record).encode("utf8")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); leaf=root/"receipt.json"; leaf.write_bytes(raw)
            with patch.object(native,"PROOF_SHA",mixed.sha(raw)):
                att=native.read_attestation(leaf,root)
                native.assert_attestation(att,record.copy())
                for bad in ({"result_map_count":676},{"new_unknown":None},{"allocations":[622]}):
                    with self.assertRaisesRegex(ValueError,"não reproduziu"):
                        native.assert_attestation(att,{**record,**bad})
                leaf.write_bytes(raw+b"\n")
                with self.assertRaisesRegex(ValueError,"não é o ensaio"):
                    native.read_attestation(leaf,root)
        self.assertEqual(inspect.signature(mixed.trial).parameters["after_proof"].default,None)

    def test_map_difference_reports_structure_but_not_event_text(self):
        from server.ruby_marshal import dumps_simple
        before=dumps_simple([["private script"],5])
        after=dumps_simple([["new private script","dialogue"],6])
        output=native.map_difference(before,after)
        self.assertIn("map[0]:size(1->2)",output)
        self.assertIn("map[0][0]:bytes",output)
        self.assertIn("map[1]:int",output)
        self.assertNotIn("private",output)
        self.assertIn("requires review",native.map_difference(before,before))
        self.assertIn("rejected",native.map_difference(before,b"invalid"))

    def test_copy_never_reads_saves_or_follows_links(self):
        with tempfile.TemporaryDirectory(prefix=mixed.SCRATCH_PREFIX) as tmp:
            root=Path(tmp); base=root/"game"; out=root/"mixed-native-game"
            (base/"Data").mkdir(parents=True)
            required=("Game.exe","Game.ini","mkxp.json","Data/Scripts.rxdata")
            for rel in (*required,"Game.rxdata","Data/Save_1.rxdata","old.sav","Save_2.dat"):
                (base/rel).write_bytes(b"test-"+rel.encode())
            if os.name != "nt":
                (base/"SaveData").symlink_to(root/"external-save-location",target_is_directory=True)
                (base/"Data/Save_9.rxdata").symlink_to(root/"external-save")
                (base/"Data/External.rxdata").symlink_to(root/"external")
                with self.assertRaisesRegex(ValueError,"indireto"):
                    native.file_inventory(base)
                (base/"Data/External.rxdata").unlink()
            paths=native.file_inventory(base)
            self.assertEqual(set(paths),set(required))
            copied=native.copy_runtime(base,out,paths)
            self.assertEqual(set(copied),set(required))
            self.assertEqual(copied["Game.exe"],native.digest_file(out/"Game.exe"))
            self.assertFalse((out/"Data/Save_1.rxdata").exists())

    def test_apply_uses_structural_bytes_and_no_native_map_overwrite(self):
        with tempfile.TemporaryDirectory(prefix=mixed.SCRATCH_PREFIX) as tmp:
            root=Path(tmp); structure=root/"structural-world"; out=root/"mixed-native-game"
            for d in (structure,out): (d/"Data").mkdir(parents=True)
            rel=mixed.INFOS
            (structure/rel).write_bytes(b"original mixed bytes")
            (out/rel).write_bytes(b"native preimage")
            with self.assertRaisesRegex(ValueError,"divergem"):
                native.apply_attested(structure,out,{rel:b"tampered"},{})
            native.apply_attested(structure,out,{rel:b"original mixed bytes"},
                                  {rel:mixed.sha(b"native preimage")})
            map_path="Data/Map695.rxdata"
            for d in (structure,out): (d/map_path).write_bytes(b"native map")
            with self.assertRaisesRegex(ValueError,"arquivo existente"):
                native.apply_attested(structure,out,{map_path:b"native map"},
                                      {map_path:mixed.sha(b"native map")})

    def test_engine_main_patch_has_one_compile_and_no_save_api(self):
        migration="module Compiler\n  def compile_trainer_events(_mustcompile)\n    raise 'rewrite'\n  end\nend\n"
        raw=b"\x04\x08"+dump([[1,RubyString(b"Main"),RubyString(zlib.compress(MAIN.encode()))],
            [2,RubyString(b"Compiler_MapsAndEvents"),RubyString(zlib.compress(migration.encode()))]])
        for compiling in (True,False):
            patched=native.patch_runtime(raw,compile_only=compiling,token=TOKEN)
            rows=Marshal(patched).read()
            body=zlib.decompress(rows[0][2]).decode()
            compiler=zlib.decompress(rows[1][2]).decode()
            self.assertIn("MixedWorldNativeCheck.isolate_save_directory",body)
            self.assertNotIn("JohtoOpeningNativeCheck",body)
            self.assertNotIn("Game.save",body)
            self.assertEqual(body.count("Compiler.main\n"),1 if compiling else 0)
            self.assertIn(f'File.binwrite("{native.PHASE}", "load_plugins")\n    PluginManager.runPlugins',body)
            if not compiling:
                self.assertIn("MixedWorldNativeCheck.run",body)
                self.assertIn(f'File.binwrite("{native.PHASE}", "set_up_system")\n    Game.set_up_system',body)
                self.assertEqual(compiler,migration)
            else:
                self.assertIn("RESULT=PASS",body)
                self.assertIn(f'File.binwrite("{native.PHASE}", "compile_pbs")\n      Compiler.main',body)
                self.assertIn("File::EXCL",compiler)
                self.assertIn("return nil",compiler)
            self.assertNotIn("compile_trainer_events",body)

    def test_engine_timeout_reports_last_phase_and_restores_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            game=root/"game"
            (game/"Data").mkdir(parents=True)
            profile=root/"profile"
            profile.mkdir()
            scripts=game/"Data/Scripts.rxdata"
            scripts.write_bytes(b"original")

            def timeout(argv, **kwargs):
                self.assertEqual((game/native.PHASE).read_bytes(),b"launch_smoke")
                self.assertEqual(kwargs["timeout"],120)
                (game/native.PHASE).write_bytes(b"reload_synthetic_hoenn")
                raise subprocess.TimeoutExpired(argv,kwargs["timeout"])

            with (patch.object(native,"patch_runtime",return_value=b"patched"),
                  patch.object(native.subprocess,"run",side_effect=timeout),
                  patch.object(native.time,"monotonic",side_effect=(10.0,130.0)),
                  self.assertRaisesRegex(ValueError,r"120s em smoke/reload_synthetic_hoenn \(120\.0s")):
                native.run_engine(game,profile,TOKEN,compile_only=False)
            self.assertEqual(scripts.read_bytes(),b"original")

    def test_synthetic_state_allows_only_exact_hoenn_reload_revisions(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby: self.skipTest("Ruby not installed")
        harness=Path(native.ROOT,"qa/unified_campaign/MixedWorldNativeCheck.rb")
        script='''
def rejected(label, stored, observed)
  MixedWorldNativeCheck.verify_reloaded_state(label, stored, observed)
rescue RuntimeError => error
  raise unless error.message.start_with?("Mixed Windows QA:")
else
  abort "unexpected save state accepted"
end
h = { "initial" => "HOENN", "current" => "HOENN", "progress" => [] }
revisions = {
  "presentation_revision" => 1, "h14_currents_revision" => 1, "h14_ship_revision" => 1
}
loaded = h.merge("hoenn_pilot" => revisions)
MixedWorldNativeCheck.verify_reloaded_state("HOENN", h, loaded)
abort "repairs leaked into stored state" if h.key?("hoenn_pilot")
rejected("HOENN", h, h)
rejected("HOENN", h, loaded.merge("hoenn_pilot" => revisions.merge("h14_ship_revision" => 2)))
rejected("HOENN", h, loaded.merge("hoenn_pilot" => revisions.merge("unexpected" => nil)))
rejected("HOENN", h, loaded.merge("progress" => ["unexpected"]))
rejected("HOENN", loaded, loaded)
k = { "initial" => "KANTO", "current" => "KANTO" }
MixedWorldNativeCheck.verify_reloaded_state("KANTO", k, k)
rejected("KANTO", k, k.merge("hoenn_pilot" => revisions))
'''
        subprocess.run([ruby,"--disable-gems","-r",str(harness),"-e",script],check=True,timeout=15)


    def test_rmxp_migration_guard_is_ephemeral_exactly_once_and_narrow(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby: self.skipTest("Ruby not installed")
        harness=('''module Compiler
  def self.compile_trainer_events(_mustcompile)
''' +native.pbs_only_ruby(TOKEN)+'''
    raise "migration ran"
  end
  def self.compile_pbs_files; :still_runs; end
end
abort unless Compiler.compile_pbs_files == :still_runs
begin
  Compiler.compile_trainer_events(false)
  abort "false accepted"
rescue RuntimeError => err
  abort unless err.message.include?("unexpected legacy")
end
Compiler.compile_trainer_events(true)
begin
  Compiler.compile_trainer_events(true)
  abort "duplicate accepted"
rescue Errno::EEXIST
end
''')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"Data").mkdir()
            subprocess.run([ruby,"--disable-gems","-e",harness],cwd=root,check=True,timeout=10)
            self.assertEqual((root/native.MIGRATION_SCOPE).read_bytes(),TOKEN.encode("ascii"))

    def test_require_three_exact_rows_and_nonce_via_actual_ruby_parser(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby: self.skipTest("Ruby not installed")
        harness=Path(native.ROOT,"qa/unified_campaign/MixedWorldNativeCheck.rb")
        script='''abort "unexpected JSON" if defined?(JSON)
t, rows = MixedWorldNativeCheck.parse(ARGV[0])
result = ["BLUE_MIXED_BOOT_PROOF_V1", t, *rows.map { |row| row.join(",") }]
STDOUT.binmode
STDOUT.write(result.join("\\n") + "\\n")
'''
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"conf.txt"
            path.write_bytes(native.ascii_config(ROWS,TOKEN))
            out=subprocess.check_output([ruby,"--disable-gems","-r",str(harness),"-e",script,str(path)],
                                        timeout=10)
            native.validate_report(out,ROWS,TOKEN)
            for bad in (out[:-1],out.replace(b"\n",b"\r\n"),out.replace(b"25,7",b"25,6"),out.replace(b"KANTO",b"JOHTO"),
                        out.replace(TOKEN.encode(),b"a"*24)):
                with self.assertRaisesRegex(ValueError,"não comprovou"):
                    native.validate_report(bad,ROWS,TOKEN)


    def test_full_warp_audit_allows_added_animation_but_rejects_changed_arrival(self):
        from server.ruby_marshal import RubyObject as Obj
        def candidate(target, animate=False, trigger=1):
            transfer=Obj("RPG::EventCommand",{"@code":201,"@parameters":[0,target,6,7,2,0]})
            animation=Obj("RPG::EventCommand",{"@code":209,"@parameters":[]})
            ops=[animation,transfer] if animate else [transfer]
            p=Obj("RPG::Event::Page",{"@trigger":trigger,"@list":ops})
            event=Obj("RPG::Event",{"@x":1,"@y":2,"@pages":[p]})
            return Obj("RPG::Map",{"@events":{n:event for n in range(1,9)}})
        rel="Data/Map622.rxdata"
        with (patch.object(mixed,"READ",return_value=b"compiled"),
              patch.object(native,"loads",side_effect=[candidate(623),candidate(623,True)])):
            self.assertEqual(native.compare_authored_warps({rel:b"source"},Path("tmp")),8)
        for after in (candidate(624,True),candidate(623,True,0)):
            with (patch.object(mixed,"READ",return_value=b"compiled"),
                  patch.object(native,"loads",side_effect=[candidate(623),after]),
                  self.assertRaisesRegex(ValueError,"alterou um")):
                native.compare_authored_warps({rel:b"source"},Path("tmp"))

    def test_mixed_new_bark_wire_follows_only_attested_three_step_chain(self):
        from server.ruby_marshal import RubyObject as Obj
        edges={695:[696],696:[695,697],697:[696,698],698:[697],622:[623],623:[622]}
        maps={}
        for src,dests in edges.items():
            events={}
            for i,dest in enumerate(dests,1):
                op=Obj("RPG::EventCommand",{"@code":201,"@parameters":[0,dest,2,3,2,0]})
                end=Obj("RPG::EventCommand",{"@code":0})
                page=Obj("RPG::Event::Page",{"@trigger":1,"@list":[op,end]})
                events[i]=Obj("RPG::Event",{"@x":4+i,"@y":6,"@pages":[page]})
            maps[str(src).encode()]=Obj("RPG::Map",{"@events":events})
        payload={f"Data/Map{n:03}.rxdata":str(n).encode() for n in edges}
        with patch.object(native,"loads",side_effect=maps.__getitem__):
            wire=native.native_new_bark_config(payload,695,TOKEN)
        self.assertEqual([int(x.split(b",")[0]) for x in wire.splitlines()[2:]],
                         [695,696,697,698,697,696])
        expected=wire.replace(b"BLUE_MIXED_NEW_BARK_V1",b"BLUE_MIXED_NEW_BARK_PROOF_V1",1)
        native.validate_new_bark_witness(expected,wire)
        with self.assertRaisesRegex(ValueError,"seis portas"):
            native.validate_new_bark_witness(expected.replace(TOKEN.encode(),b"a"*24),wire)

    def test_fourth_qa_region_roundtrips_without_changing_three_region_contract(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby: self.skipTest("Ruby not installed")
        rows=ROWS+[("KALOS",18,2,1,14,9,51)]
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"wire.txt"
            config=native.ascii_config(rows,TOKEN)
            f.write_bytes(config)
            harness=Path(native.ROOT,"qa/unified_campaign/MixedWorldNativeCheck.rb")
            out=subprocess.check_output([ruby,"--disable-gems","-r",str(harness),"-e",
                "STDOUT.binmode; t,r=MixedWorldNativeCheck.parse(ARGV[0]); "
                "STDOUT.write(([t]+r.map{|a| a.join(',')}).join(10.chr)+10.chr)",str(f)],timeout=45)
            header=b"BLUE_MIXED_BOOT_PROOF_V1\n"
            native.validate_report(header+out,rows,TOKEN)
            with self.assertRaisesRegex(ValueError,"três quartos"):
                native.validate_report(header+out,ROWS,TOKEN)

    def test_kalos_walk_follows_named_six_door_edges_not_numeric_order(self):
        from server.ruby_marshal import RubyObject as Obj
        names=(b"Kalos QA - Quarto",b"Kalos QA - Casa (terreo)",b"Kalos QA - Vaniville",
               b"Kalos QA - Rota 1 - Trilha de Vaniville")
        mids=[12,17,14,13,16,15,18,19,20,21,22]
        nodes={i:Obj("RPG::MapInfo",{"@name":names[n] if n<4 else str(n).encode()})
               for n,i in enumerate(mids)}
        data={}
        for i,m in enumerate(mids):
            events={}
            for j,n in enumerate(([mids[i-1]] if i else [])+([mids[i+1]] if i+1<len(mids) else []),1):
                op=Obj("RPG::EventCommand",{"@code":201,"@parameters":[0,n,1,2,2,0]})
                pg=Obj("RPG::Event::Page",{"@list":[op],"@trigger":1})
                events[j]=Obj("RPG::Event",{"@x":j+2,"@y":5,"@pages":[pg]})
            data[f"Data/Map{m:03}.rxdata"]=Obj("RPG::Map",{"@events":events})
        with patch.object(mixed,"READ",side_effect=lambda root,p:data[p]),patch.object(native,"loads",side_effect=lambda x:x):
            wire=native.kalos_opening_wire(Path("fake"),set(mids),[mids[0]],nodes,TOKEN)
            self.assertEqual([int(x.split(b",")[0]) for x in wire.splitlines()[2:]],[12,17,14,13,14,17])
            with self.assertRaisesRegex(ValueError,"inicial Kalos"):
                native.kalos_opening_wire(Path("fake"),set(mids),[mids[1]],nodes,TOKEN)

    def test_synthetic_save_witness_requires_exact_four_new_names_and_nonce(self):
        rows=ROWS+[("KALOS",18,2,1,14,9,51)]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"saves").mkdir()
            (root/"Data").mkdir()
            report=root/native.SYNTHETIC_SAVE_PROOF
            report.write_bytes(("BLUE_MIXED_SYNTHETIC_SAVE_PROOF_V1\n"+TOKEN+"\nKANTO\nHOENN\nJOHTO\nKALOS\n").encode())
            for row in rows:
                (root/"saves"/f"Blue Mixed QA {row[0]}.rxdata").write_bytes(b"test")
            native.validated_synthetic_saves(root,root,rows,TOKEN)
            with self.assertRaisesRegex(ValueError,"prova nativa"):
                native.validated_synthetic_saves(root,root,rows,"a"*24)
            (root/"saves"/"Extra.rxdata").write_bytes(b"extra")
            with self.assertRaisesRegex(ValueError,"Inventário de saves"):
                native.validated_synthetic_saves(root,root,rows,TOKEN)

    def test_focused_mode_requires_kalos_scope_and_cannot_claim_ab(self):
        import contextlib, io
        for args in (["--focused-save"],["--focused-save","--full-compiler-ab"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                native.main(["--census","x","--structural-proof","y",*args])
            self.assertEqual(error.exception.code,2)

    def test_cli_never_accepts_workspace_on_non_windows(self):
        with patch.dict(os.environ,{"GITHUB_ACTIONS":"false"}),self.assertRaises(ValueError):
            mixed.this_windows_ci()


if __name__=="__main__":
    unittest.main()
