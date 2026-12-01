import os
import hashlib
import copy
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_native_overlay as overlay
from qa.unified_campaign import johto_violet_corridor as violet
from qa.unified_campaign import johto_sprout_entry as sprout
from qa.unified_campaign import johto_violet_gym as gym
from qa.unified_campaign import johto_route32_gate as route32


MAIN = """def main
    PluginManager.runPlugins
    Compiler.main
    Game.set_up_system
    $scene = pbCallTitle
end
"""
TOKEN = "d" * 24
R29_CASE = {
    "spawn": [890, 83, 14], "city": [891, 52, 24],
    "doors": [
        {"source": 890, "event": 1, "threshold": [13, 12], "destination": 891, "arrival": [73, 24]},
        {"source": 891, "event": 1, "threshold": [74, 24], "destination": 890, "arrival": [14, 12]},
    ],
}
R30_CASE = [[891,44,0], [892,23,60], [892,22,0], [893,44,62], [893,44,59]]
R30_BORDERS = [[*R30_CASE[a],d,*R30_CASE[b]] for a,d,b in [(0,8,1),(2,8,3),(3,2,2),(1,2,0)]]
R30_PROOF={"walks":[32,101,3,3,101,32],"borders":R30_BORDERS,
           "reached":R30_CASE[4],"returned":R29_CASE["city"]}
VIOLET_CASE={
    "route_border":[893,0,32],"violet_border":[894,69,38],"tower":[894,37,16],
    "doors":[{"source":mid,"event":number,"threshold":list(trigger),"destination":mid,"arrival":list(arrive)}
             for (symbol,trigger,arrive,_,_),(mid,number) in
             zip(violet.ORDER,[(893,1),(893,2),(894,1),(894,2),(893,3),(893,4)],strict=True)],
}


def proof_rows(doors, steps):
    return [{"source": d["source"], "event": d["event"],
             "arrived": [d["destination"], *d["arrival"]], "steps": n}
            for d,n in zip(doors,steps,strict=True)]


VIOLET_PROOF={
    "doors":proof_rows(VIOLET_CASE["doors"],[33,26,6,21,6,26]),
    "borders":[[893,0,32,4,894,69,38],[894,69,38,6,893,0,32]],
    "tower":VIOLET_CASE["tower"],"returned":R30_CASE[4],"walks":[5,41,5,32],
}
SPROUT_CASE={
    "outside":[894,37,17],"inside":[895,9,6],
    "doors":[{"source":894,"event":3,"threshold":[37,16],"destination":895,"arrival":[9,12]},
             {"source":895,"event":1,"threshold":[9,13],"destination":894,"arrival":[37,17]}],
}
SPROUT_PROOF={"doors":proof_rows(SPROUT_CASE["doors"],[1,7]),"waypoint":SPROUT_CASE["inside"],
              "returned":SPROUT_CASE["outside"],"walk_steps":6}
GYM_CASE={
    "outside":[894,32,31],"inside":[896,10,6],
    "doors":[{"source":894,"event":4,"threshold":[32,30],"destination":896,"arrival":[9,12]},
             {"source":896,"event":1,"threshold":[9,13],"destination":894,"arrival":[32,31]}],
}
GYM_PROOF={"doors":proof_rows(GYM_CASE["doors"],[1,8]),"waypoint":GYM_CASE["inside"],
           "returned":GYM_CASE["outside"],"walk_steps":[23,7],"profiles":2,
           "combat":{"version":0,"decision":1,"choices":2,"ko":2,"awarded":1,"refused":2,"runs":1,
                     "foes":[("PIDGEY",9),("PIDGEOTTO",11)]}}
R32_CASE={
    "gate":{"source":894,"event":5,"threshold":[42,44],"destination":897,"arrival":[7,3]},
    "return":{"source":897,"event":1,"threshold":[6,3],"destination":894,"arrival":[42,43]},
    "waypoint":[897,12,5],"bypass":[[894,28,48],[894,29,48]],
}
R32_PROOF={"before":[894,42,44,41],"after":[897,7,3,23],"walk":[897,12,5,7],
           "bypass":[[894,28,48,42],[894,29,48,1]],
           "return":proof_rows([R32_CASE["return"]],[8])[0]}


class NativeSmokeTests(unittest.TestCase):
    def run_ruby_fixture(self, ruby, harness, program, *args, env=None):
        # Pass the Ruby exercise as a short .rb path, not a quoted multiline
        # Windows process argument. Keep the runtime/header/proof checks in Ruby.
        def detail(stdout, stderr):
            return "\n".join((part or b"").decode("utf8",errors="replace")[-4000:]
                             for part in (stdout,stderr))
        with tempfile.TemporaryDirectory(prefix="blue-johto-ruby-") as folder:
            probe=Path(folder,"probe.rb")
            probe.write_bytes(program.encode("utf8"))
            try:
                result=subprocess.run([ruby,"--disable-gems","-r",str(harness),str(probe),
                                       *map(str,args)],env=env,stdin=subprocess.DEVNULL,
                                      capture_output=True,timeout=45,check=False)
            except subprocess.TimeoutExpired as exc:
                self.fail("Ruby fixture exceeded 45 seconds:\n"+detail(exc.stdout,exc.stderr))
            self.assertEqual(result.returncode,0,"Ruby fixture failed:\n"+detail(result.stdout,result.stderr))

    def test_stock_plugin_accepts_only_exact_lf_or_crlf_checkout_bytes(self):
        raw=b"source line 1\nsource line 2\n"
        with patch.object(ci,"AUTOSAVE_SHA256",hashlib.sha256(raw).hexdigest()):
            self.assertEqual(ci.pin_autosave_plugin(raw),raw)
            self.assertEqual(ci.pin_autosave_plugin(raw.replace(b"\n",b"\r\n")),raw)
            for tampered in (b"\xef\xbb\xbf"+raw,b"source line 1\r\nsource line 2\n",raw+b"#"):
                with self.assertRaisesRegex(source.SourceError,"Plugin nativo"):
                    ci.pin_autosave_plugin(tampered)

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
        scenario = {"spawn": [800, 6, 7], "doors": mock_doors, "r29": R29_CASE,"r30":R30_CASE,
                    "violet":VIOLET_CASE,"sprout":SPROUT_CASE,"gym":GYM_CASE,"route32":R32_CASE}
        program = """
abort "json unexpectedly loaded" if defined?(JSON)
c = JohtoOpeningNativeCheck.read_config(ARGV[0])
doors = c["doors"].map do |row|
  abort "threshold" unless row.fetch("threshold") == [5, 4]
  row.merge("arrived" => [row.fetch("destination"), *row.fetch("arrival")], "steps" => 2)
end
r = c.fetch("r29")
r["finish"] = r.fetch("spawn")
r["walks"] = [21, 75]
r["doors"] = r.fetch("doors").zip([76, 22]).map do |row, steps|
  row.merge("arrived" => [row.fetch("destination"), *row.fetch("arrival")], "steps" => steps)
end
m = c.fetch("r30")
r["r30"] = {"walks" => [32,101,3,3,101,32], "reached" => m.fetch(4), "returned" => r["city"],
            "borders" => [[0,8,1],[2,8,3],[3,2,2],[1,2,0]].map { |i,d,j| [*m[i],d,*m[j]] }}
r["synthetic_autosaves"] = [12,851,263,2,2,1]
v = c.fetch("violet")
a, b = v.values_at("route_border", "violet_border")
r["r30"]["violet"] = {
  "doors" => v.fetch("doors").zip([33,26,6,21,6,26]).map do |row, steps|
    row.merge("arrived" => [row.fetch("destination"), *row.fetch("arrival")], "steps" => steps)
  end,
  "borders" => [[*a,4,*b],[*b,6,*a]], "tower" => v["tower"],
  "returned" => m.fetch(4), "walks" => [5,41,5,32]
}
s = c.fetch("sprout")
r["r30"]["violet"]["sprout"] = {
  "doors" => s.fetch("doors").zip([1,7]).map do |row, steps|
    row.merge("arrived" => [row.fetch("destination"), *row.fetch("arrival")], "steps" => steps)
  end,
  "waypoint" => s["inside"], "returned" => s["outside"], "walk_steps" => 6
}
g = c.fetch("gym")
r["r30"]["violet"]["gym"] = {
  "doors" => g.fetch("doors").zip([1,8]).map do |row, steps|
    row.merge("arrived" => [row.fetch("destination"), *row.fetch("arrival")], "steps" => steps)
  end,
  "waypoint" => g["inside"], "returned" => g["outside"], "walk_steps" => [23,7], "profiles" => 2
}
r["r30"]["violet"]["gym"]["combat"] = {
  "version"=>0,"decision"=>1,"choices"=>2,"ko"=>2,"awarded"=>1,"refused"=>2,"runs"=>1,
  "foes"=>[["PIDGEY",9],["PIDGEOTTO",11]]
}
k = c.fetch("route32")
d = k.fetch("return")
r["r30"]["violet"]["route32"] = {
  "before"=>[894,42,44,41], "after"=>[897,7,3,23],"walk"=>[*k.fetch("waypoint"),7],
  "bypass"=>k.fetch("bypass").zip([42,1]).map { |tile,n| [*tile,n] },
  "return"=>d.merge("arrived"=>[d.fetch("destination"),*d.fetch("arrival")],"steps"=>8)
}
JohtoOpeningNativeCheck.write_proof(ARGV[1], c["token"], c["spawn"], doors[2]["arrived"], doors, r)
"""
        with tempfile.TemporaryDirectory() as tmp:
            conf, proof = Path(tmp, "conf.txt"), Path(tmp, "proof.txt")
            conf.write_bytes(ci.engine_config(scenario, TOKEN))
            self.run_ruby_fixture(ruby,harness,program,conf,proof)
            raw = proof.read_bytes()
            ci.validate_runtime_proof(ci.engine_report(raw), scenario, TOKEN)
            for tampered in (raw[:-1], raw + b"\n", raw.replace(b"800,6,7", b"0800,6,7"),
                             raw.replace(b"RESULT_V12", b"RESULT_V11"),
                             raw.replace(b"890,1,891,73,24,76\n", b"")):
                with self.assertRaises(source.SourceError):
                    ci.engine_report(tampered)

    def test_receipt_checks_individual_warps_and_real_checkpoint(self):
        spawn=[800,6,7]
        doors=[{"source":800+i,"event":1,"destination":801+i,"arrival":[2,3]} for i in range(6)]
        recorded=[{"source":d["source"],"event":1,"arrived":[d["destination"],2,3],"steps":9} for d in doors]
        scenario={"spawn":spawn,"doors":doors,"r29":R29_CASE,"r30":R30_CASE,
                  "violet":VIOLET_CASE,"sprout":SPROUT_CASE,"gym":GYM_CASE,"route32":R32_CASE}
        proof={"boot":spawn,"doors":recorded,"token":TOKEN,"round_trip":True,
               "saved_and_reloaded":True,"saved_at":[803,2,3],"isolated_save":True,
               "r29": {"spawn": R29_CASE["spawn"], "city": R29_CASE["city"], "finish": R29_CASE["spawn"],
                       "walks": [21,75], "doors": proof_rows(R29_CASE["doors"],[76,22])},
               "r30":R30_PROOF,"violet":VIOLET_PROOF,"sprout":SPROUT_PROOF,"gym":GYM_PROOF,
               "route32":R32_PROOF,"synthetic_autosaves":[54,851,5,3,2,1]}
        ci.validate_runtime_proof(proof,scenario,TOKEN)
        broken = (
            ("city", [891, 73, 24]),
            ("finish", [890, 14, 12]),
            ("walks", [20, 75]),
            ("walks", [21, 76]),
            ("doors", list(reversed(proof["r29"]["doors"]))),
            ("doors", proof_rows(R29_CASE["doors"], [1, 22])),
            ("doors", proof["r29"]["doors"][:1]),
        )
        for key,value in broken:
            with self.subTest(key=key,value=value), self.assertRaisesRegex(source.SourceError, "Game.exe"):
                tmp = copy.deepcopy(proof)
                tmp["r29"][key] = value
                ci.validate_runtime_proof(tmp,scenario,TOKEN)
        broken_r30=(
            ("reached",[893,44,62]), ("returned",[891,44,0]),
            ("walks",[32,60,3,3,101,32]), ("borders",R30_BORDERS[:-1]),
            ("borders",[[891,44,0,2,892,23,60],*R30_BORDERS[1:]]),
        )
        for key,value in broken_r30:
            with self.subTest(key=key,value=value), self.assertRaisesRegex(source.SourceError,"Game.exe"):
                tmp=copy.deepcopy(proof); tmp["r30"][key]=value
                ci.validate_runtime_proof(tmp,scenario,TOKEN)
        ci.validate_runtime_proof({**proof,"synthetic_autosaves":[0,851,251,2,2,1]},scenario,TOKEN)
        for witness in (3,[53,851,4,3,2,1],[54,850,4,3,1,1],[54,850,5,3,2,1],
                        [54,851,5,2,2,1],[0,851,251,3,2,1],[True,851,251,2,2,1],
                        [54,852,6,3,2,2],[54,850,4,3,2,0],[54,853,7,3,4,1]):
            with self.subTest(witness=witness),self.assertRaisesRegex(source.SourceError,"cadência observada"):
                ci.validate_runtime_proof({**proof,"synthetic_autosaves":witness},scenario,TOKEN)
        for k,v in (("tower",[894,37,21]), ("doors",VIOLET_PROOF["doors"][:-1]),
                    ("borders",list(reversed(VIOLET_PROOF["borders"])))):
            with self.subTest(k=k),self.assertRaisesRegex(source.SourceError,"porta externa"):
                ci.validate_runtime_proof({**proof,"violet":{**VIOLET_PROOF,k:v}},scenario,TOKEN)
        for k,v in (("waypoint",[895,9,12]), ("doors",SPROUT_PROOF["doors"][:-1]),
                    ("returned",[894,37,21]), ("walk_steps",1)):
            with self.subTest(k=k),self.assertRaises(source.SourceError):
                ci.validate_runtime_proof({**proof,"sprout":{**SPROUT_PROOF,k:v}},scenario,TOKEN)
        for k,v in (("waypoint",[896,10,5]), ("profiles",1), ("returned",[894,43,31]),
                    ("doors",GYM_PROOF["doors"][:1]),("walk_steps",[1,7])):
            with self.subTest(k=k),self.assertRaises(source.SourceError):
                ci.validate_runtime_proof({**proof,"gym":{**GYM_PROOF,k:v}},scenario,TOKEN)
        for k,v in (("version",1),("decision",2),("choices",0),("ko",1),("awarded",2),
                    ("refused",1),("runs",2),("foes",[("PIDGEY",101),("PIDGEOTTO",11)])):
            with self.subTest(k=k),self.assertRaisesRegex(source.SourceError,"combate e Zephyr"):
                combat={**GYM_PROOF["combat"],k:v}
                ci.validate_runtime_proof({**proof,"gym":{**GYM_PROOF,"combat":combat}},scenario,TOKEN)
        for k,v in (("before",[897,7,3,41]),("after",[894,42,44,23]),("walk",[897,13,5,7]),
                    ("bypass",R32_PROOF["bypass"][:1]),("return",{})):
            with self.subTest(k=k),self.assertRaisesRegex(source.SourceError,"dois bloqueios"):
                ci.validate_runtime_proof({**proof,"route32":{**R32_PROOF,k:v}},scenario,TOKEN)
        with self.assertRaises(source.SourceError):
            ci.validate_runtime_proof(proof,scenario,"different token")
        proof["doors"][2]["steps"]=0
        with self.assertRaises(source.SourceError):
            ci.validate_runtime_proof(proof,scenario,TOKEN)

    def test_require_both_exact_authored_compiled_connections(self):
        rows=[[891,b"N",21,892,b"S",0],[893,b"S",22,892,b"N",0],[893,b"E",0,895,b"W",2]]
        ci.confirm_route30_connections(rows,R30_CASE)
        for changed in (rows[1:], [*rows,[891,b"N",21,892,b"S",0]],
                        [[891,b"N",20,892,b"S",0],*rows[1:]]):
            with self.assertRaisesRegex(source.SourceError,"bordas compiladas"):
                ci.confirm_route30_connections(changed,R30_CASE)

    def test_violet_route32_only_exact_unrestricted_seam_is_suspended(self):
        edge="894,South,0,897,North,0"
        keep=["893,South,22,892,North,0","894,East,6,893,West,0","897,South,0,898,North,0"]
        self.assertEqual(route32.bypass_row([keep[0],edge,*keep[1:]],894,897),keep)
        for unexpected in (keep, [*keep,edge,edge],
                           [*keep,"897,North,0,894,South,0"], [*keep,"894,South,1,897,North,0"]):
            with self.assertRaisesRegex(ValueError,"não corresponde"):
                route32.bypass_row(unexpected,894,897)
        ci.ensure_no_route32_bypass([[894,b"E",6,893,b"W",0]],R32_CASE)
        for bad in ([894,b"S",0,897,b"N",0],[897,b"N",0,894,b"S",0]):
            with self.assertRaisesRegex(ValueError,"contorna"):
                ci.ensure_no_route32_bypass([bad],R32_CASE)

    def test_sprout_uses_registered_own_blueprint_but_never_legacy_mapid(self):
        self.assertEqual(sprout.room_slot({677,678,800,801,802}),803)
        with self.assertRaisesRegex(ValueError,"descartável"):
            sprout.room_slot(set(range(800,1000)))
        grid,passage,unpack=sprout.room_blueprint(Path(ci.ROOT))
        self.assertEqual(len(grid("tower",(0,)*4096)),20+20*16*3*2)
        self.assertEqual(sprout.THRESHOLD,(37,16))
        self.assertNotEqual(sprout.THRESHOLD,sprout.OUTSIDE)

    def test_falkner_fixture_only_compiles_reviewed_variants(self):
        stage=gym.stage11(Path(ci.ROOT))
        self.assertEqual(gym.THRESHOLD,(32,30))
        self.assertNotEqual(gym.THRESHOLD,(43,30))
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); p=base/"PBS"; p.mkdir()
            (p/"trainer_types.txt").write_text("[BIRDKEEPER]\nName = Bird Keeper\nGender = Male\n")
            species=sorted({n for team in gym.TEAMS for n,_ in team})
            (p/"pokemon.txt").write_text("".join(f"[{n}]\nMoves = 1,TACKLE\n" for n in species))
            (p/"moves.txt").write_text("[TACKLE]\nName = Tackle\n")
            files=gym.pbs(base,stage)
            self.assertEqual(files.keys(),gym.PBS_FILES)
            self.assertEqual(files[gym.PBS_TRAINERS].count(b"Pokemon = "),6)
            self.assertIn(b"[BLUE_JOHTO_FALKNER,Falkner,1]",files[gym.PBS_TRAINERS])
            self.assertNotIn(b"BLUE_JOHTO_SAGE",files[gym.PBS_TRAINERS])
            (base/gym.PBS_TRAINERS).write_bytes(files[gym.PBS_TRAINERS])
            with self.assertRaisesRegex(ValueError,"já existe"):
                gym.pbs(base,stage)

    def test_falkner_live_harness_uses_exact_production_handlers(self):
        root=Path(ci.ROOT)
        files=[path for path,_ in ci.FALKNER_MODULES.values()]
        harness="qa/unified_campaign/JohtoFalknerNativeBattleCheck.rb"
        with tempfile.TemporaryDirectory() as tmp:
            stage=Path(tmp)
            for rel in [*files,harness]:
                (stage/rel).parent.mkdir(parents=True,exist_ok=True)
                raw=(root/rel).read_bytes()
                # Source fixture on Git-for-Windows may itself check out CRLF.
                (stage/rel).write_bytes(raw.replace(b"\r\n",b"\n"))
            loaded=ci.falkner_modules(stage)
            self.assertEqual(len(loaded),3)
            self.assertIn(b"won = TrainerBattle.start(",loaded["Data/blue-johto-falkner-violet-source.rb"])
            self.assertIn(b"BlueRegions.award(",loaded["Data/blue-johto-falkner-violet-source.rb"])
            for rel in files:
                p=stage/rel
                p.write_bytes(p.read_bytes().replace(b"\n",b"\r\n"))
            self.assertEqual(ci.falkner_modules(stage),loaded)
            original=(stage/files[0]).read_bytes()
            for altered in (original.replace(b"\r\n",b"\n",1),
                            original.replace(b"\r\n",b"\r",1),
                            b"\xef\xbb\xbf"+original):
                (stage/files[0]).write_bytes(altered)
                with self.assertRaisesRegex(source.SourceError,"Runtime Johto mudou"):
                    ci.falkner_modules(stage)
            (stage/files[0]).write_bytes(original)
            with (stage/files[0]).open("ab") as f:
                f.write(b"\n# changed")
            with self.assertRaisesRegex(source.SourceError,"Runtime Johto mudou"):
                ci.falkner_modules(stage)

    def test_falkner_commands_extend_only_the_native_graphical_scene(self):
        ruby = os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby not installed")
        harness=Path(ci.ROOT,"qa/unified_campaign/JohtoFalknerNativeBattleCheck.rb")
        self.run_ruby_fixture(ruby,harness,"""
module Battle
  class Scene
    def pbUpdateSubstituteSprite(*); :native_sprite; end
    def pbForceEndSpeech(*); :native_speech; end
    def pbCommandMenu(*); :native_input; end
    def pbDisplayMessage(text,brief)
      [text,brief,yield]
    end
  end
end
module NativeFactory
  def create_battle_scene
    Battle::Scene.new
  end
end
go=Object.new
go.extend(NativeFactory)
go.extend(JohtoFalknerNativeBattleCheck::SceneSelector)
plain=go.create_battle_scene
abort "factory changed outside fixture" unless plain.pbCommandMenu == :native_input
JohtoFalknerNativeBattleCheck.instance_variable_set(:@active,true)
scene=go.create_battle_scene
abort "not a real scene instance" unless scene.instance_of?(Battle::Scene)
abort "DBK visuals overridden" unless scene.pbUpdateSubstituteSprite == :native_sprite &&
  scene.pbForceEndSpeech == :native_speech && plain.pbCommandMenu == :native_input
abort "player input changed" unless scene.pbCommandMenu == 0 && scene.pbDisplayConfirmMessage == false
abort "dropped native message block" unless scene.pbDisplayPausedMessage("text") {:effect} ==
  ["text",true,:effect]
""")

    def test_ruby_checks_stock_thresholds_before_accepting_third_synthetic_autosave(self):
        ruby = os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby not installed")
        harness = Path(ci.ROOT, "qa/unified_campaign/JohtoOpeningNativeCheck.rb")
        program = """
module SaveData
  SAVE_DIR = "never-use-a-real-save-directory"
  AUTO_SLOTS = ["Auto 1", "Auto 2", "Auto 3"]
  def self.get_full_path(slot)
    File.join(SAVE_DIR, slot+".rxdata")
  end
  def self.read_from_file(path)
    Marshal.load(File.binread(path))
  end
end
SmokePlayer = Struct.new(:autosave_steps)
SmokeSystem = Struct.new(:save_count)
SmokeGlobal = Struct.new(:ice_sliding)
SmokeMap = Struct.new(:map_id)
SmokeFactory = Struct.new(:map)
SmokeStats = Struct.new(:distance_walked,:bump_count)
Game_Player = Struct.new(:x,:y) do
  def moving?; false; end
end
Game_Player.class_eval(("def update_event_triggering\n" + "\n"*8 +
                         "  pbOnStepTaken\nend"),"Stock Game_Player",546)
def reject(pattern)
  yield
  abort "accepted " + pattern
rescue RuntimeError => error
  abort error.full_message unless error.message.include?(pattern)
end
r = JohtoOpeningNativeCheck
$game_map=SmokeMap.new(825)
$game_player=Game_Player.new(5,5)
$stats=SmokeStats.new(0,0)
$game_system=SmokeSystem.new(1)
start=Integer(ARGV.fetch(0))
$player=SmokePlayer.new(start)
$PokemonGlobal=SmokeGlobal.new(false)
fake_source="[Auto Multi Save] Auto Multi Save.rb"
eval(<<~FIXTURE, TOPLEVEL_BINDING, fake_source, 40)
  module EventHandlers
    def self.trigger(_event)
      $player.autosave_steps += 1
      if $player.autosave_steps >= 300
        $player.autosave_steps = 0; Game.auto_save
      end
    end
  end
FIXTURE
eval(<<~FIXTURE, TOPLEVEL_BINDING, fake_source, 563)
  module Game
    def self.auto_save
      slot=SaveData::AUTO_SLOTS.find { |name| !File.file?(SaveData.get_full_path(name)) }
      $game_system.save_count += 1
      File.binwrite(SaveData.get_full_path(slot), Marshal.dump({
        map_factory: SmokeFactory.new($game_map), player: $player, game_system: $game_system}))
      true
    end
  end
FIXTURE
eval(("def pbOnStepTaken\n" + "\n"*8 +
      "  EventHandlers.trigger(:on_player_step_taken)\nend"),TOPLEVEL_BINDING,"Stock Overworld",172)
r.isolate_save_directory
manual = r.safe_slot_path(r::SYNTHETIC_SLOT)
File.binwrite(manual, "synthetic manual bytes")
snapshot = r.manual_before_walk
r.begin_autosave_audit(start)
reject("fora do callback") { Game.auto_save }
auto3 = r.safe_slot_path("Auto 3")
reject("tick extra em Falkner") do
  r.scene_stage("Falkner") { $game_player.update_event_triggering }
end
reject("não correspondeu") { r.measure_foot_action(:bump,[825,5,5]) { nil } }
reject("não veio de pbOnStepTaken") do
  r.measure_foot_action(:bump,[825,5,5]) { pbOnStepTaken }
end
reject("outra animação") do
  r.scene_stage("Route32 before badge") do
    r.measure_foot_action(:landing,[826,7,3]) { abort "wrong phase" }
  end
end
848.times do
  next_x=$game_player.x+1
  r.measure_foot_action(:walk,[825,next_x,5]) do
    $game_player.x=next_x
    $stats.distance_walked += 1
    $game_player.update_event_triggering
  end
end
denied = [[825,853,5],[825,854,5]]
denied.each do |tile|
  $game_player.x=tile[1]  # only set exact synthetic test fixture start
  r.measure_foot_action(:bump,tile) do
    $stats.bump_count += 1
    $game_player.update_event_triggering
  end
end
landing=[826,7,3]
r.scene_stage("Route32 after badge") do
  reject("tick extra") do
    r.measure_foot_action(:landing,landing) { $game_player.update_event_triggering }
  end
  r.measure_foot_action(:landing,landing) do
    $game_map=SmokeMap.new(826)
    $game_player.x, $game_player.y=7,3
    $game_player.update_event_triggering
  end
  reject("outra animação") do
    r.measure_foot_action(:landing,[827,5,5]) { abort "duplicate landing" }
  end
end
count=(start+851)/300
abort "didn't see stock thresholds" unless r.verify_walk_autosave(snapshot,[825],848,denied,landing) ==
                                           [start,851,(start+851)%300,count,2,1]
reject("divergência de cadência") { r.verify_walk_autosave(snapshot,[825],849,denied,landing) }
reject("divergência de cadência") { r.verify_walk_autosave(snapshot,[825],848,denied.reverse,landing) }
reject("divergência de cadência") { r.verify_walk_autosave(snapshot,[825],848,denied,[826,6,3]) }
reject("não contém") { r.verify_walk_autosave(snapshot,[801],848,denied,landing) }
if count == 3
  old=File.binread(auto3)
  File.delete(auto3)
  reject("inventário") { r.verify_walk_autosave(snapshot,[825],848,denied,landing) }
  File.binwrite(auto3,Marshal.dump({map_factory: SmokeFactory.new(SmokeMap.new(801)),
                                  player: SmokePlayer.new(0),game_system: SmokeSystem.new(4)}))
  reject("não contém") { r.verify_walk_autosave(snapshot,[825,801],848,denied,landing) }
  File.binwrite(auto3,old)
else
  File.binwrite(auto3,"unexpected")
  reject("inventário") { r.verify_walk_autosave(snapshot,[825],848,denied,landing) }
  File.delete(auto3)
end
File.binwrite(manual, "changed")
reject("modificou") { r.verify_walk_autosave(snapshot,[825],848,denied,landing) }
"""
        for opening_steps in (0,58):
            with self.subTest(opening_steps=opening_steps), tempfile.TemporaryDirectory() as tmp:
                Path(tmp,"saves").mkdir()
                env={**os.environ,"BLUE_JOHTO_QA_PROFILE":tmp}
                self.run_ruby_fixture(ruby,harness,program,opening_steps,env=env)

    def test_ruby_dry_walk_rejects_water_and_existing_touch_tiles(self):
        ruby = os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby not installed")
        harness = Path(ci.ROOT, "qa/unified_campaign/JohtoOpeningNativeCheck.rb")
        program = """
class DryMap
  attr_reader :events
  def initialize
    @events = {9 => Struct.new(:x, :y).new(2, 0)}
  end
  def map_id; 890; end
  def valid?(x, y); (0..3).cover?(x) && (0..2).cover?(y); end
  def terrain_tag(x, y)
    Struct.new(:can_surf, :ledge, :ice, :waterfall, :waterfall_crest).new([x,y] == [1,0])
  end
end
class DryPlayer
  attr_reader :x, :y
  def initialize; @x = @y = 0; end
  def through; false; end
  def passable?(*); true; end
  def move_generic(dir, _)
    dx, dy = JohtoOpeningNativeCheck::DIRS.fetch(dir)
    @x += dx
    @y += dy
    abort "unsafe tile" if [[1,0],[2,0]].include?([@x,@y])
  end
  def update; end
  def moving?; false; end
end
module Graphics
  def self.update; end
end
module System
  def self.uptime; 0; end
end
def pbMapInterpreter
  Struct.new(:running?).new(false)
end
$game_map = DryMap.new
$game_player = DryPlayer.new
$PokemonGlobal = Struct.new(:bicycle, :surfing, :diving).new(false, false, false)
abort "missing valid detour" unless JohtoOpeningNativeCheck.dry_walk([890,3,0]) == 5
$PokemonGlobal.surfing = true
begin
  JohtoOpeningNativeCheck.dry_walk([890,0,0])
rescue RuntimeError => e
  abort e.to_s unless e.message.include?("modo especial")
  exit 0
end
abort "accepted surf"
"""
        self.run_ruby_fixture(ruby,harness,program)


if __name__=="__main__":
    unittest.main()
