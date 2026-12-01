import os
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from qa.unified_campaign import johto_azalea_approach_ci as a
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import RubyObject

T="c"*24
REF="refs/heads/feature/johto-azalea-approach-qa"
ROW=dict(from_id=109,from_edge="West",from_offset=8,to_id=82,to_edge="East",to_offset=0)


class AzaleaApproachContract(unittest.TestCase):
    def test_regional_guard_refuses_pr_main_and_shared_workflow(self):
        good={"GITHUB_EVENT_NAME":"push","GITHUB_REF":REF,
              "GITHUB_REPOSITORY":"GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
              "GITHUB_WORKFLOW_REF":
              "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/johto-azalea-approach.yml@"+REF}
        with patch.object(a.ci,"only_ci",return_value=Path("/tmp")):
            with patch.dict(os.environ,good,clear=True):
                self.assertEqual(a.require_regional_environment(),Path("/tmp"))
            for bad in ({"GITHUB_EVENT_NAME":"pull_request"},{"GITHUB_REF":"refs/heads/main"},
                        {"GITHUB_REF":"refs/heads/feature/campanha-unica-preflight"},
                        {"GITHUB_WORKFLOW_REF":"other/.github/workflows/blue-story.yml@"+REF},
                        {"GITHUB_REPOSITORY":"fork/project"}):
                with patch.dict(os.environ,{**good,**bad},clear=True),self.assertRaises(source.SourceError):
                    a.require_regional_environment()

    def test_exact_authored_lower_seam_and_no_duplicate_native_pairs(self):
        self.assertEqual(a.exact_author_seam([ROW]),ROW)
        for rows in ([] , [ROW,ROW], [{**ROW,"from_offset":7}],
                     [{**ROW,"from_id":82,"to_id":109,"from_edge":"East","to_edge":"West"}]):
            with self.assertRaises(source.SourceError):
                a.exact_author_seam(rows)
        ids=[800,801]
        got=[[80,b"W",3,81,b"E",0],[800,b"W",8,801,b"E",0]]
        a.compiled_seam(got,ids)
        for fault in (got[:1],got+[[801,b"W",0,800,b"E",8]],got+[[200,b"W",0,801,b"E",0]]):
            with self.assertRaises(source.SourceError):
                a.compiled_seam(fault,ids)

    def test_slots_never_use_collision_or_nominal_id(self):
        self.assertEqual(a.select_pair({800,801,805},{802,803}),[804,806])
        with self.assertRaises(source.SourceError):
            a.select_pair(set(range(800,999)),set())

    def test_ilex_wire_executes_real_ruby_parser(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby standalone ausente; Game.exe ainda verifica o mesmo parser")
        files=[a.ci.ROOT/"qa/unified_campaign"/name for name in (
             "JohtoOpeningNativeCheck.rb","JohtoAzaleaApproachNativeCheck.rb",
             "JohtoWellRocket0Check.rb","JohtoIlexCutCheck.rb")]
        driver=("ARGV.each { |file| load file }; STDIN.binmode; STDOUT.binmode; "
                "token, ids = JohtoIlexCutCheck.decode_config(STDIN.read); puts token, ids.join(',')")
        def native(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        ids=[800,812,903,999]
        token="0123456789abcdef0123456f"
        positive=a.config(token,ids)
        result=native(positive)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[token.encode(),b"800,812,903,999"])
        for broken in (positive.replace(token.encode(),token.upper().encode()),
                       positive.replace(b"ILEX_CUT_CONFIG_V1",b"BUGSY_CONFIG_V1"),
                       positive.replace(bytes([10]),bytes([13,10])),
                       positive[:-1], a.config(token,[800,812,903,903])):
            self.assertNotEqual(native(broken).returncode,0)

    def test_evidence_requires_physical_forest_actual_reward_and_no_fake_cut(self):
        cfg={"ids":[800,801,802,803],"spawn":[801,24,20]}
        raw=("JOHTO_ILEX_CUT_RESULT_V1\n"+T+
             "\n801,24,20\n801,1,18,22,803,9,7,4,8\n803,1,7,0,0\n803,1,7,1,0\n"
             "803,1,1,7,802,24,70,4,1\n802,24,71\n1,0,0,1,1,1\n0,0,1,0\n0,1,0,0\n"
             "802,1,25,70,803,2,7,6,2\n803,2,10,7,801,19,22,6,8\n801,19,22\n153\n").encode()
        out=a.proof(raw,T,cfg)
        self.assertEqual(out["physical_gate_transfers"],4)
        self.assertEqual(out["farfetchd_actions_in_order"],[[1,False],[0,True],[1,True]])
        self.assertEqual(out["native_hm01_quantity_before_after"],[0,1])
        self.assertTrue(out["ilex_denied_with_hive_but_no_rival"])
        self.assertTrue(out["hm01_awarded_once_by_native_bag"])
        self.assertFalse(out["carrying_hm01_alone_unblocks_cut"])
        self.assertFalse(out["left_forest_toward_route34"])
        for one,two in ((b"24,70,4,1",b"24,70,6,1"),
                        (b"1,0,0,1,1,1",b"1,1,0,1,1,1"),
                        (b"0,0,1,0",b"0,0,1,1"),(b"0,1,0,0",b"0,1,1,0"),
                        (b"801,19,22",b"801,19,23"),(b"153\n",b"300\n")):
            with self.assertRaises(source.SourceError):
                a.proof(raw.replace(one,two),T,cfg)

    def test_rocket_teams_and_battle_not_forced(self):
        self.assertEqual(a.rocket.ROSTERS,([("RATTATA",9),("RATTATA",9)],
                                         [("RATTATA",7),("ZUBAT",9),("ZUBAT",9)]))
        pbs=a.rocket.trainers_pbs().decode()
        self.assertIn("[BLUE_JOHTO_ROCKET_GRUNT,Rocket,0]",pbs)
        self.assertIn("[BLUE_JOHTO_ROCKET_GRUNT,Rocket,1]",pbs)
        self.assertNotIn("PROTON",pbs)
        self.assertEqual(pbs.count("AbilityIndex = 1"),3)
        code=(a.ci.ROOT/"qa/unified_campaign/JohtoWellRocket1Check.rb").read_text("utf-8")
        self.assertIn("battle.decision==0",code)
        self.assertIn("scene.extend(Commands)",code)
        self.assertIn("pbSetPokemonCenter",code)
        self.assertIn("SPLASH",code)
        self.assertIn("THUNDERBOLT",code)
        self.assertIn("R0.keep_stock_battle_audio",code)
        self.assertIn("flags.empty?",code)
        self.assertIn('!flags.key?("slowpoke_well_cleared")',code)
        self.assertNotIn("rocket_executive",code)
        self.assertNotIn("TrainerBattle.start",code) # invoked only by pinned JohtoAzalea
        self.assertNotIn("battle.decision =",code)
        self.assertNotIn('flags["slowpoke_grunts"]=',code.replace('==',' eq '))

    def test_ilex_sources_pinned_hm01_and_real_ordered_event_only(self):
        self.assertEqual(a.ilex.ILEX,89)
        self.assertEqual(a.ilex.STOCK[a.ilex.ITEMS],"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c")
        self.assertEqual(a.ilex.GOLDENROD_BLOB,"8c858f85a3d065da480f6f5f3c8b8eba4ac78e45")
        self.assertIn("intro_complete? == true",a.ilex.CONDITION)
        self.assertNotIn("ilex_entrance",a.ilex.CONDITION)
        code=(a.ci.ROOT/"qa/unified_campaign/JohtoIlexCutCheck.rb").read_text("utf-8")
        self.assertIn("v=super",code)
        self.assertIn("[:HM01,1,0,1,true]",code)
        self.assertIn("!!$player.get_pokemon_with_move(:CUT)",code)
        self.assertIn("File::WRONLY|File::CREAT|File::EXCL|File::BINARY",code)
        self.assertNotIn('$bag.add',code)
        self.assertNotIn('flags["ilex_farfetchd"]=',code.replace('==',' eq '))
        self.assertNotIn('flags["ilex_cut_rewarded"]=',code.replace('==',' eq '))
        self.assertNotIn("learn_move",code)

    def test_loss_diagnostics_keep_event_message_and_bounded_original_cause(self):
        vanilla=b"known test Main preimage"
        with patch.object(a,"MAIN_SHA256",a.o.sha(vanilla)):
            native=a.regional_main(vanilla,False,T).decode()
        self.assertIn("current.event_message",native)
        self.assertIn("current = current.cause",native)
        self.assertIn("seen.include?(current.object_id)",native)
        self.assertIn("4.times do",native)
        self.assertIn("title.byteslice(0,265).scrub",native)
        self.assertIn("Array(current.backtrace).first(2)",native)

    def test_only_optional_blue_music_callback_is_unregistered(self):
        code=(a.ci.ROOT/"qa/unified_campaign/JohtoWellRocket0Check.rb").read_text("utf-8")
        self.assertIn("EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)",code)
        self.assertIn('File.basename(callback.source_location[0])=="blue-johto-well-pilot.rb"',code)
        self.assertIn("Object.instance_method(:pbGetTrainerBattleBGM)==@stock_bgm",code)
        self.assertNotIn("EventHandlers.clear",code)
        self.assertNotIn("def pbGetTrainerBattleBGM",code)
        self.assertNotIn("def pbStartOver",code)

    def test_qa_binding_has_separate_existing_story_handlers_and_stock_guard(self):
        w=a.well
        qa=a.story
        self.assertEqual(len(w.ZONE_BLOBS),3)
        self.assertEqual(qa.NATIVE_STEPS,250)
        self.assertEqual(qa.COMMANDS,(111,355,201,0,411,355,0,412,0))
        self.assertEqual(qa.INDENTS,(0,1,1,1,0,1,1,0,0))
        self.assertEqual(qa.KURT_SCRIPT,"BlueJohtoAzalea.kurt")
        self.assertEqual(qa.INITIAL_CALLBACK,"BlueJohtoAzalea.well_entrance")
        self.assertNotIn(qa.INITIAL_CALLBACK,qa.ACCESS)
        self.assertIn("PREVIOUS_BADGE",qa.ACCESS)
        self.assertIn("azalea_kurt_met",qa.ACCESS)
        self.assertIn("== true",qa.ACCESS)
        self.assertEqual(qa.KURT_SPRITE,"NPC_HGSS_Kurt")
        ids=[800,801,802,803]
        plan=w.door_plan(ids)
        self.assertEqual([(p[0],p[3]) for p in plan],[(801,802),(802,803),(803,802),(802,801)])
        self.assertTrue(all((p[3],p[4]) not in {(r[0],r[2]) for r in plan} for p in plan))
        w.exact_edges([ROW])
        with self.assertRaises(source.SourceError):
            w.exact_edges([ROW,{"from_id":82,"to_id":90}])
        harness=(a.ci.ROOT/"qa/unified_campaign/JohtoAzaleaApproachNativeCheck.rb").read_text("utf-8")
        self.assertIn("!defined?(BlueJohtoAzalea)",harness)
        self.assertIn("answer=super",harness)
        self.assertIn('BlueRegions.award(state,"JOHTO","ZEPHYR")',harness)
        self.assertNotIn('flags["azalea_kurt_met"]=',harness)
        self.assertNotIn('flags["azalea_well_entered"]=',harness)
        self.assertNotIn('TrainerBattle.start',harness)

    def test_new_workflow_has_no_installer_or_other_branch_trigger(self):
        raw=(a.ci.ROOT/a.WORKFLOW).read_text("utf-8")
        self.assertIn("branches: [feature/johto-azalea-approach-qa]",raw)
        self.assertIn("contents: read",raw)
        self.assertIn("/"+a.RECEIPT,raw)
        self.assertNotIn("pull_request",raw)
        self.assertNotIn("workflow_dispatch",raw)
        self.assertNotIn("windows/source",raw)
        self.assertNotIn("install_game.py",raw)
        self.assertNotIn("blue-story",raw.lower())

    def test_exact_main_compile_only_calls_two_regional_native_functions(self):
        vanilla=b"known test Main preimage"
        with self.assertRaises(source.SourceError):
            a.regional_main(vanilla,True,T)
        with patch.object(a,"MAIN_SHA256",a.o.sha(vanilla)):
            compile=a.regional_main(vanilla,True,T).decode()
            game=a.regional_main(vanilla,False,T).decode()
        for mode in (compile,game):
            self.assertIn("$DEBUG = false",mode)
            self.assertIn("PLUGINS_LOADING",mode)
            self.assertIn("prepend(JohtoAzaleaNoModalPluginErrors)",mode)
            self.assertNotIn("Compiler.main",mode)
            self.assertIn("rescue Exception => error",mode)
        self.assertEqual(compile.count("Compiler.send("),2)
        self.assertIn(a.LOCAL_PBS_CONNECTIONS,compile)
        self.assertIn(a.LOCAL_PBS_METADATA,compile)
        self.assertNotIn("Game.initialize",compile)
        self.assertIn("original_metadata.merge(local_metadata)",compile)
        self.assertIn("JohtoIlexCutCheck.run",game)
        self.assertNotIn("Compiler.send(",game)

    def test_compilation_must_preserve_every_base_dataset_and_nonregional_row(self):
        pre={"map_connections.dat":"old","map_metadata.dat":"old","species.dat":"old",
             "trainers.dat":"old","trainer_types.dat":"old"}
        post={**pre,"map_connections.dat":"new","map_metadata.dat":"new",
              Path(a.ci.COMPILED).name:"token",Path(a.PHASE).name:"phase"}
        a.compiler_changes(pre,post)
        for changed in ({**post,"species.dat":"unexpected"},{**post,"misc.dat":"other"},
                        {**post,"map_metadata.dat":"old"}):
            with self.assertRaises(source.SourceError):
                a.compiler_changes(pre,changed)
        n=RubyObject("GameData::MapMetadata",{"@real_name":b"Existing"})
        local={i:RubyObject("GameData::MapMetadata",{"@real_name":name.encode(),
                  "@outdoor_map":outdoor}) for i,name,outdoor in zip((800,801,802,803),a.MAP_NAMES,a.OUTDOORS,strict=True)}
        base_rows=[[1,b"W",3,2,b"E",0]]
        qa_rows=base_rows+[[800,b"W",8,801,b"E",0]]
        a.preserve_native_tables(base_rows,qa_rows,{5:n},{5:n,**local},[800,801,802,803])
        with self.assertRaises(source.SourceError):
            a.preserve_native_tables(base_rows,qa_rows,{5:n},local,[800,801,802,803])
        with self.assertRaises(source.SourceError):
            a.preserve_native_tables(base_rows,qa_rows[1:],{5:n},{5:n,**local},[800,801,802,803])
        pbs=a.regional_pbs([800,801,802,803])
        self.assertEqual(pbs[a.LOCAL_PBS_CONNECTIONS],b"800,West,8,801,East,0\n")
        self.assertIn(b"[801]\nName = Azalea Exterior Regional QA\nOutdoor = true",pbs[a.LOCAL_PBS_METADATA])
        self.assertIn(b"[803]\nName = Ilex Gatehouse Regional QA\nOutdoor = false",pbs[a.LOCAL_PBS_METADATA])
        with self.assertRaises(source.SourceError):
            a.compiled_seam(qa_rows+[[803,b"N",0,82,b"S",0]],[800,801,802,803])



if __name__=="__main__":
    unittest.main()
