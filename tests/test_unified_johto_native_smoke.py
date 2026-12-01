import os
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_native_overlay as overlay


MAIN = """def main
    PluginManager.runPlugins
    Compiler.main
    Game.set_up_system
    $scene = pbCallTitle
end
"""
TOKEN = "d" * 24


class NativeSmokeTests(unittest.TestCase):
    def test_non_runner_refused_before_any_build(self):
        with patch.dict(os.environ,{"GITHUB_ACTIONS":"false"}), \
                self.assertRaisesRegex(source.SourceError,"hospedado"):
            ci.only_ci()

    def test_dispatch_has_read_only_token_no_release_and_json_only(self):
        workflow=Path(ci.ROOT,".github/workflows/johto-opening-windows-smoke.yml").read_text("utf8")
        self.assertIn("workflow_dispatch:",workflow)
        self.assertIn("types: [labeled]",workflow)
        self.assertIn("github.event.number == 465",workflow)
        self.assertIn("github.event.label.name == 'johto-native-smoke'",workflow)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository",workflow)
        self.assertIn("github.event.pull_request.head.ref == 'feature/campanha-unica-preflight'",workflow)
        self.assertNotIn("synchronize",workflow)
        self.assertIn("contents: read",workflow)
        self.assertIn("persist-credentials: false",workflow)
        self.assertNotIn("pull_request_target",workflow)
        self.assertNotIn("contents: write",workflow)
        self.assertNotIn("gh release",workflow)
        self.assertNotIn("game/**",workflow)
        self.assertIn("/blue-johto-opening-windows-receipt.json",workflow)

    def test_config_parser_preserves_comments_in_strings(self):
        parsed=ci.jsonc('{"uri": "https://url.example//sup", // comment\n "x": [1,2,],}')
        self.assertEqual(parsed,{"uri":"https://url.example//sup","x":[1,2]})
        with self.assertRaises(source.SourceError):
            ci.jsonc("[]")

    def test_compile_and_runtime_patches_fail_closed(self):
        compile=ci.patch_main(MAIN,compile_only=True,token=TOKEN)
        run=ci.patch_main(MAIN,compile_only=False,token=TOKEN)
        self.assertLess(compile.index("isolate_save_directory"),compile.index("Compiler.main"))
        self.assertIn(ci.COMPILED,compile)
        self.assertIn("rescue SystemExit => finished",compile)
        self.assertIn("RESULT=PASS",compile)
        self.assertIn("blue-verify-request.txt",compile)
        self.assertLess(compile.index("RESULT=PASS"), compile.index(ci.COMPILED))
        self.assertIn(TOKEN,compile)
        self.assertLess(run.index("isolate_save_directory"),run.index("Game.set_up_system"))
        self.assertIn(ci.RESULT,run)
        self.assertNotIn("Compiler.main",run)
        self.assertIn("exit! 1",run)
        with self.assertRaises(source.SourceError):
            ci.patch_main(MAIN.replace("Compiler.main","Unknown.compile"),compile_only=True,token=TOKEN)
        with self.assertRaises(source.SourceError):
            ci.patch_main(MAIN,compile_only=False,token='";')
        with self.assertRaises(source.SourceError):
            ci.patch_main(run,compile_only=False,token=TOKEN)

    def test_77_temp_slots_exclude_shared_map_ids(self):
        source_ids=range(600,677)
        result=overlay.scratch_ids(source_ids,{800,801,825,900,609})
        self.assertEqual(len(result),77)
        self.assertTrue(set(result.values()).isdisjoint({800,801,825,900,609}))
        self.assertGreaterEqual(min(result.values()),800)
        with self.assertRaises(source.SourceError):
            overlay.scratch_ids(range(600,677),set(range(800,960)))

    def test_overlay_validates_all_preimages_and_protects_base(self):
        files=(overlay.INFOS,overlay.TILES,overlay.SYSTEM,overlay.CONNECTIONS,overlay.METADATA)
        with tempfile.TemporaryDirectory(prefix="blue-johto-native-") as tmp:
            root=Path(tmp); base=root/"game"; target=root/"native-game"
            for loc in (base,target):
                (loc/"Data").mkdir(parents=True)
                (loc/"PBS").mkdir()
                for name in files:
                    (loc/name).write_bytes(b"original")
            plan={name:b"edited" for name in files}
            old={name:overlay.sha(b"original") for name in files}
            plan["Data/Map800.rxdata"]=b"new"; old["Data/Map800.rxdata"]=None
            with self.assertRaises(source.SourceError):
                overlay.apply_to_copy(base,base,plan,old)
            (target/overlay.METADATA).write_bytes(b"bad")
            with self.assertRaisesRegex(source.SourceError,"Alvo alterado"):
                overlay.apply_to_copy(base,target,plan,old)
            self.assertFalse((target/"Data/Map800.rxdata").exists())
            self.assertEqual((target/overlay.INFOS).read_bytes(),b"original")
            (target/overlay.METADATA).write_bytes(b"original")
            overlay.apply_to_copy(base,target,plan,old)
            self.assertEqual((target/"Data/Map800.rxdata").read_bytes(),b"new")
            self.assertFalse((base/"Data/Map800.rxdata").exists())
            self.assertEqual((base/overlay.INFOS).read_bytes(),b"original")

    def test_paths_invalid_before_disk_access(self):
        for p in ("../game/Data/Map800.rxdata","C:/game/hidden","Data//Other","Data\\Other"):
            with self.subTest(p=p),self.assertRaises(source.SourceError):
                overlay.read(Path.cwd(),p)

    def test_embedded_ruby_protocol_needs_no_gems(self):
        ruby = os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby not installed")
        harness = Path(ci.ROOT, "qa/unified_campaign/JohtoOpeningNativeCheck.rb")
        mock_doors = [
            {"source": 800 + i, "event": 1, "threshold": [5, 4],
             "destination": 801 + i, "arrival": [2, 3]} for i in range(6)
        ]
        scenario = {"spawn": [800, 6, 7], "doors": mock_doors}
        program = """
abort "json unexpectedly loaded" if defined?(JSON)
c = JohtoOpeningNativeCheck.read_config(ARGV[0])
doors = c["doors"].map do |row|
  abort "threshold" unless row.fetch("threshold") == [5, 4]
  row.merge("arrived" => [row.fetch("destination"), *row.fetch("arrival")], "steps" => 2)
end
JohtoOpeningNativeCheck.write_proof(ARGV[1], c["token"], c["spawn"], doors[2]["arrived"], doors)
"""
        with tempfile.TemporaryDirectory() as tmp:
            conf, proof = Path(tmp, "conf.txt"), Path(tmp, "proof.txt")
            conf.write_bytes(ci.engine_config(scenario, TOKEN))
            subprocess.run([ruby, "--disable-gems", "-r", str(harness), "-e", program,
                            str(conf), str(proof)], check=True, timeout=10)
            raw = proof.read_bytes()
            ci.validate_runtime_proof(ci.engine_report(raw), scenario, TOKEN)
            for tampered in (raw[:-1], raw + b"\n", raw.replace(b"800,6,7", b"0800,6,7")):
                with self.assertRaises(source.SourceError):
                    ci.engine_report(tampered)

    def test_receipt_checks_individual_warps_and_real_checkpoint(self):
        spawn=[800,6,7]
        doors=[{"source":800+i,"event":1,"destination":801+i,"arrival":[2,3]} for i in range(6)]
        recorded=[{"source":d["source"],"event":1,"arrived":[d["destination"],2,3],"steps":3} for d in doors]
        scenario={"spawn":spawn,"doors":doors}
        proof={"boot":spawn,"doors":recorded,"token":TOKEN,"round_trip":True,
               "saved_and_reloaded":True,"saved_at":[803,2,3],"isolated_save":True}
        ci.validate_runtime_proof(proof,scenario,TOKEN)
        with self.assertRaises(source.SourceError):
            ci.validate_runtime_proof(proof,scenario,"different token")
        proof["doors"][2]["steps"]=0
        with self.assertRaises(source.SourceError):
            ci.validate_runtime_proof(proof,scenario,TOKEN)


if __name__=="__main__":
    unittest.main()
