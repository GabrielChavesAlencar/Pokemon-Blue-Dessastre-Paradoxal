import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from qa.unified_campaign import johto_azalea_approach_ci as a
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_r34_goldenrod as gold
from qa.unified_campaign import johto_r34_daycare as day
from qa.unified_campaign import johto_goldenrod_center as center
from qa.unified_campaign import johto_goldenrod_blackout as blackout
from qa.unified_campaign import johto_goldenrod_radio as radio
from qa.unified_campaign import johto_goldenrod_gym as gym
from qa.unified_campaign import johto_goldenrod_whitney as whit
from qa.unified_campaign import johto_goldenrod_flower as flower
from qa.unified_campaign import johto_goldenrod_r35 as r35
from qa.unified_campaign import johto_national_park_south as park
from qa.unified_campaign import johto_national_park_east as east
from qa.unified_campaign import johto_r36_sudowoodo_preflight as sudo
from qa.unified_campaign import johto_r36_sudowoodo_native as sd_native
from qa.unified_campaign import johto_r36_r37_native as gate37
from qa.unified_campaign import johto_r37_ecruteak_native as ecr
from qa.unified_campaign import johto_ecruteak_burned_vestibule as burned
from qa.unified_campaign import johto_burned_rival_native as silver
from server.ruby_marshal import RubyObject

T="c"*24
REF="refs/heads/feature/johto-azalea-approach-qa"
ROW=dict(from_id=109,from_edge="West",from_offset=8,to_id=82,to_edge="East",to_offset=0)


def windows_source_bytes(data):
    """Project source to CRLF without double-expanding a Windows checkout."""
    return data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")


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

    def test_cuttree_wire_executes_real_ruby_parser(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby standalone ausente; Game.exe ainda verifica o mesmo parser")
        files=[a.ci.ROOT/"qa/unified_campaign"/name for name in (
             "JohtoOpeningNativeCheck.rb","JohtoAzaleaApproachNativeCheck.rb","JohtoWellRocket0Check.rb",
             "JohtoIlexCutCheck.rb","JohtoIlexRoute34Check.rb","JohtoIlexCutTreeCheck.rb")]
        driver=("ARGV.each { |file| load file }; STDIN.binmode; STDOUT.binmode; "
                "token, ids = JohtoIlexCutTreeCheck.decode_config(STDIN.read); puts token, ids.join(',')")
        def native(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        ids=[800,812,903,981,982,999]
        token="0123456789abcdef0123456f"
        positive=a.config(token,ids)
        result=native(positive)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[token.encode(),b"800,812,903,981,982,999"])
        for broken in (positive.replace(token.encode(),token.upper().encode()),
                       positive.replace(b"ILEX_TREE_CONFIG_V1",b"ILEX_ROUTE34_CONFIG_V1"),
                       positive.replace(bytes([10]),bytes([13,10])),
                       positive[:-1],a.config(token,[800,812,903,903,981,982])):
            self.assertNotEqual(native(broken).returncode,0)

    def test_evidence_requires_denial_native_cut_effect_and_both_physical_directions(self):
        cfg={"ids":[800,801,802,803,804,805],"spawn":[803,9,7]}
        raw=("JOHTO_ILEX_TREE_RESULT_V1\n"+T+
             "\n803,9,7\n0,1\n802,27,57,0,0,0\n802,27,57,1,1,1\n"
             "802,27,55\n802,27,57\n126,1,161,0\n").encode()
        out=a.proof(raw,T,cfg)
        self.assertEqual(out["hm01_quantity_before_after"],[0,1])
        self.assertTrue(out["tree_rejected_before_move_learned"])
        self.assertTrue(out["cut_tree_event_erased_via_stock_hidden_move"])
        self.assertTrue(out["stock_native_badges_unchanged"])
        self.assertEqual(out["physical_steps_over_former_tree_both_directions"],4)
        self.assertEqual(out["synthetic_autosaves"],0)
        for one,two in ((b"27,57,0,0,0",b"27,57,0,1,0"),(b"27,57,1,1,1",b"27,57,1,1,0"),
                        (b"27,55",b"27,56"),(b"126,1,161,0",b"126,0,161,0"),
                        (b"126,1,161,0",b"126,1,161,1")):
            with self.assertRaises(source.SourceError):
                a.proof(raw.replace(one,two),T,cfg)

    def test_cuttree_scope_and_authentic_effect_not_preerased(self):
        self.assertEqual(a.cut_tree.TREE,(27,56))
        self.assertEqual(a.cut_tree.ASSET_BLOB,"d2ecd0aca07c38a66393ea5c86fe8dc3e4b64d57")
        code=(a.ci.ROOT/"qa/unified_campaign/JohtoIlexCutTreeCheck.rb").read_text("utf-8")
        self.assertIn("HiddenMoveHandlers.triggerUseMove(:CUT,holder)",code)
        self.assertIn("pbMapInterpreter.get_self.equal?(ev)",code)
        self.assertIn("pbMapInterpreter.running?",code)
        self.assertIn("BlueJohtoAzalea.cut_allowed?(!!holder)",code)
        self.assertIn("HM.teach(learner,scene)",code)
        self.assertIn("$stats.cut_count==origin+1",code)
        self.assertIn("Object.instance_method(:pbCheckHiddenMoveBadge)==stock_badge",code)
        self.assertNotIn("ev.erase",code)
        self.assertNotIn("def pbCheckHiddenMoveBadge",code)
        self.assertNotIn("$player.badges[",code)
        self.assertNotIn("@erasedEvents).merge",code)
        self.assertNotIn("$stats.cut_count +=",code)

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

    def test_teaching_and_gates_keep_real_prerequisites_and_stock_item(self):
        self.assertEqual(a.route34.R34,113)
        self.assertEqual(a.ilex.STOCK[a.ilex.ITEMS],"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c")
        self.assertIn("pkmn.hasMove?(:CUT)",a.route34.COND)
        self.assertNotIn("get_pokemon_with_move",a.route34.COND)
        self.assertNotIn("get_pokemon_with_move",a.route34.CALL)
        self.assertNotIn("forest_exit",a.route34.COND)
        code=(a.ci.ROOT/"qa/unified_campaign/JohtoIlexRoute34Check.rb").read_text("utf-8")
        self.assertIn("pbUseItemOnPokemon(:HM01,pokemon,scene)",code)
        self.assertIn("[:HM01,1,0,1,true]",code)
        self.assertIn("File::WRONLY|File::CREAT|File::EXCL|File::BINARY",code)
        self.assertNotIn("$bag.add",code)
        self.assertNotIn("learn_move",code)
        self.assertNotIn("pbCut",code)
        self.assertNotIn("pbSmashEvent",code)
        self.assertNotIn('flags["ilex_passed"]=',code.replace('==',' eq '))

    def test_native_ruby_gate_considers_learned_move_not_broader_stock_skill(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby standalone ausente; prova do Game.exe chama o mesmo vínculo")
        names=("JohtoOpeningNativeCheck.rb","JohtoAzaleaApproachNativeCheck.rb",
               "JohtoWellRocket0Check.rb","JohtoIlexCutCheck.rb","JohtoIlexRoute34Check.rb")
        files=[a.ci.ROOT/"qa/unified_campaign"/name for name in names]
        driver=(
            "cond, call = ARGV.shift(2); ARGV.each { |file| load file }; "
            "m=JohtoIlexRoute34Check; raise 'wire differs' unless m::CONDITION==cond && m::EXIT_CALL==call; "
            "module BlueJohtoGoldenrod; def self.progress; {'ilex_cut_rewarded'=>true}; end; "
            "def self.forest_exit(ready); ready; end; end; "
            "module BlueJohtoAzalea; def self.cut_allowed?(ready); ready; end; end; "
            "class Learner; attr_accessor :known; def hasMove?(_); @known==true; end; end; "
            "class Probe; attr_reader :pokemon_party; "
            "def initialize(learner); @pokemon_party=[learner]; end; "
            "def get_pokemon_with_move(_); @pokemon_party.first; end; end; "
            "learner=Learner.new; $player=Probe.new(learner); "
            "raise 'innate accepted' unless $player.get_pokemon_with_move(:CUT) && !eval(cond) && !eval(call); "
            "learner.known=true; raise 'learned blocked' unless eval(cond) && eval(call); puts 'ok'"
        )
        result=subprocess.run([ruby,"--disable-gems","-e",driver,a.route34.COND,a.route34.CALL,
                               *map(str,files)],capture_output=True,check=False,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.strip(),b"ok")

    def test_native_machine_allows_full_party_moves_without_a_fake_writer(self):
        code=(a.ci.ROOT/"qa/unified_campaign/JohtoIlexRoute34Check.rb").read_text("utf-8")
        self.assertIn("pbCheckUseOnPokemon(:HM01,pokemon,scene)",code)
        self.assertIn("pbUseItemOnPokemon(:HM01,pokemon,scene)",code)
        self.assertIn("before.length==Pokemon::MAX_MOVES",code)
        self.assertIn("PokemonSummary_Scene.prepend(ForgetChoiceInput)",code)
        self.assertIn("return super unless JohtoIlexRoute34Check.teaching?",code)
        self.assertIn("pbChooseMoveToForget(move_to_learn)",code)
        self.assertIn("[:pbUseItemOnPokemon,:pbLearnMove,:pbForgetMove]",code)
        self.assertNotIn("pokemon.numMoves<4",code)
        self.assertNotIn("def pbLearnMove",code)
        self.assertNotIn("def pbForgetMove",code)
        self.assertNotIn("def pbUseItemOnPokemon",code)
        self.assertNotIn("pokemon.moves.clear",code)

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
        self.assertIn("JohtoIlexCutTreeCheck.run",game)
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
                  "@outdoor_map":outdoor}) for i,name,outdoor in zip((800,801,802,803,804,805),a.MAP_NAMES,a.OUTDOORS,strict=True)}
        base_rows=[[1,b"W",3,2,b"E",0]]
        qa_rows=base_rows+[[800,b"W",8,801,b"E",0]]
        a.preserve_native_tables(base_rows,qa_rows,{5:n},{5:n,**local},[800,801,802,803,804,805])
        with self.assertRaises(source.SourceError):
            a.preserve_native_tables(base_rows,qa_rows,{5:n},local,[800,801,802,803,804,805])
        with self.assertRaises(source.SourceError):
            a.preserve_native_tables(base_rows,qa_rows[1:],{5:n},{5:n,**local},[800,801,802,803,804,805])
        pbs=a.regional_pbs([800,801,802,803,804,805])
        self.assertEqual(pbs[a.LOCAL_PBS_CONNECTIONS],b"800,West,8,801,East,0\n")
        self.assertIn(b"[801]\nName = Azalea Exterior Regional QA\nOutdoor = true",pbs[a.LOCAL_PBS_METADATA])
        self.assertIn(b"[803]\nName = Ilex Gatehouse Regional QA\nOutdoor = false",pbs[a.LOCAL_PBS_METADATA])
        with self.assertRaises(source.SourceError):
            a.compiled_seam(qa_rows+[[803,b"N",0,82,b"S",0]],[800,801,802,803])



class GoldenrodCorridorContract(unittest.TestCase):
    def test_new_dry_walk_wire_uses_real_ruby_parser(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O motor ainda consome o wire real quando não há Ruby standalone")
        files=[a.ci.ROOT/"qa/unified_campaign"/"JohtoOpeningNativeCheck.rb",a.ci.ROOT/gold.RUBY]
        driver=("ARGV.each { |file| load file }; STDIN.binmode; STDOUT.binmode; "
                "token, ids = JohtoR34GoldenrodCheck.decode_config(STDIN.read); puts token, ids.join(',')")
        def native(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        positive=gold.config(T,[800,999])
        result=native(positive)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[T.encode(),b"800,999"])
        for broken in (positive.replace(T.encode(),T.upper().encode()),positive[:-1],
                       positive.replace(bytes([10]),bytes([13,10])),gold.config(T,[800,800]),
                       gold.config(T,[799,800]),gold.config(T,[801,1000])):
            self.assertNotEqual(native(broken).returncode,0)

    def test_native_receipt_requires_both_original_border_direction_and_real_counters(self):
        raw=("JOHTO_R34_GOLDENROD_RESULT_V1\n"+T+
             "\n800,34,28\n35,7,7,35\n800,31,0,8,801,31,46\n801,31,39\n"
             "801,31,46,2,800,31,0\n800,34,28\n86,86,0,0\n").encode()
        proof=gold.proof(raw,T,[800,801])
        self.assertEqual(proof["native_map_factory_border_crossings"],2)
        self.assertEqual(proof["physical_walk_legs"],[35,7,7,35])
        self.assertEqual(proof["native_walk_callbacks"],86)
        self.assertEqual(proof["new_warps"],0)
        for bad in (raw[:-1],raw.replace(b",8,801",b",2,801"),raw.replace(b"801,31,39",b"801,31,40"),
                    raw.replace(b"86,86,0,0",b"86,85,0,0"),raw.replace(b"86,86,0,0",b"86,86,0,1")):
            with self.assertRaises(source.SourceError):
                gold.proof(bad,T,[800,801])

    def test_compiler_only_extends_native_pbs_tables(self):
        ids=[800,801]
        old_conn=[[60,b"N",0,61,b"S",0]]
        old_meta={60:object()}
        new_meta={**old_meta,**{id:RubyObject("GameData::MapMetadata",
                   {"@real_name":spec[2],"@outdoor_map":True}) for id,spec in zip(ids,gold.SPEC)}}
        last=[800,b"N",0,801,b"S",0]
        gold.preserve_tables(old_conn,old_conn+[last],old_meta,new_meta,ids)
        self.assertIn("800,North,0,801,South,0",gold.regional_pbs(ids)[a.LOCAL_PBS_CONNECTIONS].decode())
        for broken in ([],old_conn,old_conn+[last,last],old_conn+[[800,b"N",0,801,b"S",1]]):
            with self.assertRaises(source.SourceError):
                gold.preserve_tables(old_conn,broken,old_meta,new_meta,ids)
        with self.assertRaises(source.SourceError):
            gold.preserve_tables(old_conn,old_conn+[last],old_meta,
                                 {**new_meta,60:object()},ids)

    def test_target_is_standalone_no_previous_gameplay_replay_or_warp_override(self):
        raw=b"known test Main preimage"
        with patch.object(a,"MAIN_SHA256",a.o.sha(raw)):
            native=a.regional_main(raw,False,T,native_script=(
                 f'  load "{gold.HARNESS}"\n',"JohtoR34GoldenrodCheck")).decode()
            compiler=a.regional_main(raw,True,T,metadata_count=2).decode()
        self.assertIn("JohtoR34GoldenrodCheck.run",native)
        self.assertNotIn("JohtoIlexCutTreeCheck.run",native)
        self.assertNotIn(a.CUTTREE_HARNESS,native)
        self.assertIn("local_metadata.length == 2",compiler)
        src=(a.ci.ROOT/gold.RUBY).read_text("utf-8")
        self.assertIn("O.cross_pbs(scene,r_edge,c_edge,8)",src)
        self.assertIn("O.cross_pbs(scene,c_edge,r_edge,2)",src)
        for bypass in ("moveto(","reserve_transfer","transfer_player","pbWarp", "award("):
            self.assertNotIn(bypass,src)


class DayCareIntroContract(unittest.TestCase):
    def test_daycare_receipt_requires_rejection_real_intro_repeat_and_back(self):
        positive=("JOHTO_R34_DAYCARE_RESULT_V2\n"+T+"\n800,34,28\n26,5,6,1,5,6,25\n"
                  "800,35,9,802,3,11\n802,3,6\n0,0,0,1,1,1,1,0,1\n"
                  "802,3,12,800,35,10\n802,3,6\n800,34,28\n74,74,0,0\n0,74,0,0,0,0\n").encode()
        result=day.proof(positive,T,[800,801,802])
        self.assertTrue(result["native_daycare_intro_denied_without_ilex"])
        self.assertTrue(result["native_daycare_repeat_intro_after_reentry"])
        self.assertEqual(result["daycare_native_player_touch_transfers"],4)
        self.assertEqual(result["native_empty_daycare_step_counter_before_after"],[0,74])
        for bad in (positive[:-1],positive.replace(b"0,0,0,1,1,1,1,0,1",b"1,0,0,1,1,1,1,1,1"),
                    positive.replace(b"802,3,12,800,35,10",b"802,3,12,800,35,9"),
                    positive.replace(b"74,74,0,0",b"75,74,0,0"),
                    positive.replace(b"0,74,0,0,0,0",b"0,73,0,0,0,0"),
                    positive.replace(b"0,74,0,0,0,0",b"0,74,0,1,0,0")):
            with self.assertRaises(source.SourceError):
                day.proof(bad,T,[800,801,802])

    def test_anchor_evidence_and_no_breeding_only_action(self):
        self.assertEqual(day.ENTRY,(35,9))
        self.assertEqual((day.LADY,day.EXIT),((3,5),(3,12)))
        self.assertEqual(day.ORIGINS["files/fielddata/eventdata/zone_event/302_R34R0101.json"],
                         "da228d85ea1b2610d201a47b276486e8402d0d13")
        self.assertEqual(day.PRIOR["ilex_passed"]["run"],46653668757)
        self.assertIn("Outdoor = false",day.regional_pbs([800,801,802])[a.LOCAL_PBS_METADATA].decode())
        self.assertFalse(day.SCOPE["daycare_services_or_breeding_tested"])
        script=(a.ci.ROOT/day.RUBY).read_text("utf-8")
        self.assertIn("super_method==original",script)
        self.assertIn("check_event_trigger_there([0])",script)
        self.assertIn("first_stance=talk(scene,room)",script)
        self.assertIn('flags["ilex_passed"]=true',script)
        self.assertNotIn('flags["route34_daycare_met"]=',script)
        self.assertNotIn("DayCare.deposit",script)
        self.assertNotIn("DayCare.withdraw",script)

    def test_service_fingerprint_excludes_only_walking_clock_and_never_writes_fields(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe usa a mesma função com o DayCare nativo")
        files=[a.ci.ROOT/"qa/unified_campaign"/"JohtoOpeningNativeCheck.rb",a.ci.ROOT/day.RUBY]
        driver="""
ARGV.each { |f| load f }
probe=JohtoR34DayCareCheck
class CareFixture
  def initialize
    @slots=[nil,nil]
    @step_counter=0
    @egg_generated=false
  end
  attr_accessor :step_counter,:egg_generated
  attr_reader :slots
end
care=CareFixture.new
original=probe.daycare_service_snapshot(care)
care.step_counter=74
raise 'timer not allowed' unless probe.daycare_service_snapshot(care)==original
care.egg_generated=true
raise 'egg not detected' unless probe.daycare_service_snapshot(care)!=original
care.egg_generated=false
care.slots[0]=true
raise 'mutated slot not detected' unless probe.daycare_service_snapshot(care)!=original
puts 'fingerprint ok'
"""
        result=subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                              capture_output=True,check=False,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.strip(),b"fingerprint ok")

    def test_daycare_wire_and_actual_pinned_intro_ruby_with_synthetic_state(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe usa o mesmo wire e a função original com o botão físico")
        assets=(a.ci.ROOT/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",a.ci.ROOT/day.RUBY,
                a.ci.ROOT/a.ilex.GOLDENROD)
        driver="""
ARGV.each { |f| load f }
module BlueJohtoPilot
  def self.regional_state; @state ||= {}; end
  def self.progress; regional_state; end
end
def _INTL(message); message; end
probe=JohtoR34DayCareCheck
probe.decode_config(STDIN.read)
original=BlueJohtoGoldenrod.method(:day_care)
BlueJohtoGoldenrod.singleton_class.prepend(probe::StoryWitness)
raise unless BlueJohtoGoldenrod.method(:day_care).super_method==original
probe.instance_variable_set(:@active,true)
probe.instance_variable_set(:@messages,[])
probe.instance_variable_set(:@intros,[])
raise unless BlueJohtoGoldenrod.day_care==false && BlueJohtoPilot.progress.empty?
BlueJohtoPilot.progress['ilex_passed']=true
raise unless BlueJohtoGoldenrod.day_care==true && BlueJohtoGoldenrod.day_care==false
raise unless probe.intros==[[false,false,false],[true,true,true],[true,false,true]]
raise unless probe.messages.length==2
puts "native intro contract ok"
"""
        wire=day.config(T,[800,801,802])
        def invoke(msg):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,assets)],
                                  input=msg,capture_output=True,check=False,timeout=20)
        actual=invoke(wire)
        self.assertEqual(actual.returncode,0,actual.stderr.decode(errors="replace"))
        self.assertEqual(actual.stdout.strip(),b"native intro contract ok")
        for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),day.config(T,[800,801,801])):
            self.assertNotEqual(invoke(bad).returncode,0)


class GoldenrodCenterContract(unittest.TestCase):
    def test_recovery_receipt_binds_real_checkpoint_health_and_both_transfers(self):
        raw=("JOHTO_GOLDENROD_CENTER_RESULT_V1\n"+T+"\n801,31,39\n14,6,7,13\n"
             "801,26,30,802,8,18\n802,8,12\n2,1,1,2,2,0,0,0\n802,8,12,8\n"
             "802,8,19,801,26,31\n801,31,39\n40,40,0,0\n").encode()
        proof=center.proof(raw,T,[800,801,802])
        self.assertEqual(proof["native_healed_party_members"],2)
        self.assertEqual(proof["native_restored_depleted_pp_members"],2)
        self.assertTrue(proof["checkpoint_same_after_outdoor_return"])
        for bad in (raw[:-1],raw.replace(b"2,1,1,2,2,0,0,0",b"2,1,1,2,2,0,0,1"),
                    raw.replace(b"802,8,12,8",b"802,8,12,2"),
                    raw.replace(b"801,26,31",b"801,26,30"),raw.replace(b"40,40,0,0",b"40,40,0,1")):
            with self.assertRaises(source.SourceError):
                center.proof(bad,T,[800,801,802])

    def test_runtime_uses_stock_heal_and_real_action_button_not_manual_write(self):
        src=(a.ci.ROOT/center.RUBY).read_text("utf-8")
        self.assertIn(center.EVENT_SCRIPT,src)
        self.assertIn("check_event_trigger_there([0])",src)
        self.assertIn("before=recovery_counts($player.party)",src)
        self.assertIn("healed=recovery_counts($player.party)",src)
        self.assertIn("checkpoint==healed_checkpoint",src)
        for bypass in ("def heal", "pokecenterMapId=", "reserve_transfer", "pbStartOver"):
            self.assertNotIn(bypass,src)
        self.assertEqual((center.NURSE,center.EXIT),((8,11),(8,19)))
        self.assertFalse(center.SCOPE["daily_or_network_services_tested"])

    def test_config_runs_real_ruby_decoder_and_harness_native_effect_wire(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe ainda usa o mesmo parser")
        files=[a.ci.ROOT/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",a.ci.ROOT/center.RUBY]
        driver=("script=ARGV.shift; ARGV.each { |f| load f }; STDIN.binmode; "
                "c=JohtoGoldenrodCenterCheck; raise 'efeitowire' unless c::SCRIPT==script; "
                "token,ids=c.decode_config(STDIN.read); puts token, ids.join(',')")
        def run(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,center.EVENT_SCRIPT,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        valid=center.config(T,[800,801,999])
        result=run(valid)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[T.encode(),b"800,801,999"])
        for bad in (valid[:-1],valid.replace(T.encode(),T.upper().encode()),center.config(T,[800,800,999])):
            self.assertNotEqual(run(bad).returncode,0)


class GoldenrodBlackoutContract(unittest.TestCase):
    def test_actual_blackout_wire_rejects_fake_loss_cleared_team_and_wrong_position(self):
        raw=("JOHTO_GOLDENROD_BLACKOUT_RESULT_V3\n"+T+"\n801,26,31\n1,6,7\n802,8,12,8\n"
             "801,26,31\n801,26,31,1,0,0\n2,2,0,0,2,2,2,8,8,2\n2,0,802,8,12,8,1\n802,8,12,8\n"
             "2,0,0,0,1,1,8\n15,14,0,0\n").encode()
        proof=blackout.proof(raw,T,[800,801,802])
        self.assertEqual(proof["engine_player_party_hp_at_faint"],[0,0])
        self.assertEqual(proof["stock_blackout_count_delta"],1)
        self.assertEqual(proof["native_step_callbacks_including_doorway_frame"],15)
        self.assertEqual(proof["native_walk_callbacks"],14)
        self.assertEqual(proof["native_ui_self_target_confirmations"],2)
        self.assertTrue(proof["real_post_battle_callback_returned_to_nurse_checkpoint"])
        for bad in (raw[:-1],raw.replace(b"2,2,0,0,2,2",b"2,2,1,0,2,2"),
                    raw.replace(b"2,0,802,8,12,8,1",b"2,1,802,8,12,8,1"),
                    raw.replace(b"2,0,802,8,12,8,1",b"2,0,801,26,31,8,1"),
                    raw.replace(b"2,0,0,0,1,1,8",b"2,0,0,0,1,1,0"),
                    raw.replace(b",2,8,8",b",2,0,8"),
                    raw.replace(b",2,8,8,2",b",2,8,8,1"),raw.replace(b"15,14,0,0",b"15,14,0,1"),
                    raw.replace(b"801,26,31,1,0,0",b"801,26,31,1,1,0"),
                    raw.replace(b"801,26,31,1,0,0",b"802,8,12,1,0,0"),
                    raw.replace(b"15,14,0,0",b"14,14,0,0")):
            with self.assertRaises(source.SourceError):
                blackout.proof(bad,T,[800,801,802])

    def test_scope_preserves_battle_rules_engine_and_checkpoint_handlers(self):
        src=(a.ci.ROOT/blackout.RUBY).read_text("utf-8")
        self.assertIn("lost=WildBattle.start(*foes)",src)
        self.assertIn("C.talk(room)",src)
        self.assertIn("EventHandlers.add(:on_end_battle,OBSERVER",src)
        self.assertIn("status[0,6]==[2,2,0,0,2,2]",src)
        self.assertIn("selected=pbFirstTarget(idx,target_data)",src)
        self.assertIn("targets=pbCreateTargetTexts(idx,target_data)",src)
        self.assertIn("target_data.id==:User",src)
        self.assertIn("target_data.num_targets==0",src)
        self.assertIn("@qa_target_count==targets+1",src)
        self.assertNotIn("pbRegisterTarget(",src)
        self.assertNotIn("def pbDisplayConfirmMessage(*); false",src)
        self.assertIn("door_frame=settle_center_exit(scene,outdoors)",src)
        self.assertIn("player.instance_variable_get(:@delta_t)>0.25",src)
        self.assertIn("O.position==sidewalk",src)
        self.assertIn("[:steps],a[:walk]]==[15,14]",src)
        self.assertNotIn("player.instance_variable_set",src)
        self.assertNotIn("$player.autosave_steps=",src.replace("=="," eq "))
        self.assertIn("$stats.blacked_out_count-@blackouts",src)
        self.assertTrue(blackout.SCOPE["checkpoint_re_registered_by_physical_nurse_inside_same_run"])
        self.assertFalse(blackout.SCOPE["city_encounter_added_to_map"])
        for bypass in (".hp=", "pokecenterMapId=", "setBattleRule(", ".decision=", ".transfer_player(", "pbStartOver("):
            self.assertNotIn(bypass,src.replace("=="," eq "))

    def test_only_blackout_harness_has_larger_bounded_regular_file_reader(self):
        real=(a.ci.ROOT/blackout.RUBY).read_bytes()
        self.assertEqual(gold.read_runtime_harness(blackout),real)
        self.assertLessEqual(len(windows_source_bytes(real)),16_000)
        with tempfile.TemporaryDirectory() as temp, patch.object(a.ci,"ROOT",Path(temp).resolve()):
            specific=a.ci.ROOT/blackout.RUBY
            other=a.ci.ROOT/center.RUBY
            specific.parent.mkdir(parents=True)
            specific.write_bytes(b"x"*16_000)
            other.write_bytes(b"x"*12_000)
            self.assertEqual(len(gold.read_runtime_harness(blackout)),16_000)
            self.assertEqual(len(gold.read_runtime_harness(center)),12_000)
            specific.write_bytes(b"x"*16_001)
            other.write_bytes(b"x"*12_001)
            for variant in (blackout,center,SimpleNamespace(RUBY="qa/unified_campaign/../not-canonical.rb")):
                with self.assertRaises(source.SourceError):
                    gold.read_runtime_harness(variant)

    def test_blackout_wire_uses_real_ruby_parser(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe ainda verifica o Ruby original")
        root=a.ci.ROOT
        args=[root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/blackout.RUBY]
        driver=("ARGV.each { |f| load f }; STDIN.binmode; "
                "token, ids = JohtoGoldenrodBlackoutCheck.decode_config(STDIN.read); puts token, ids.join(',')")
        wire=blackout.config(T,[800,801,802])
        with tempfile.TemporaryDirectory() as cwd:
            target=Path(cwd)/blackout.CENTER_HARNESS
            target.parent.mkdir()
            shutil.copyfile(root/center.RUBY,target)
            def native(raw):
                return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,args)],cwd=cwd,
                                      input=raw,capture_output=True,check=False,timeout=20)
            ok=native(wire)
            self.assertEqual(ok.returncode,0,ok.stderr.decode(errors="replace"))
            self.assertEqual(ok.stdout.splitlines(),[T.encode(),b"800,801,802"])
            for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),
                        blackout.config(T,[800,800,801])):
                self.assertNotEqual(native(bad).returncode,0)


class GoldenrodRadioContract(unittest.TestCase):
    def test_radio_receipt_requires_native_menu_failure_success_and_reentry(self):
        raw=("JOHTO_GOLDENROD_RADIO_RESULT_V1\n"+T+"\n801,26,31\n28,11,12,1,11,12,27\n"
             "801,21,16,802,2,13\n802,13,13\n0,0,0,0,1,0,0,1,1,1,1,3,1,0,1,0\n"
             "0,1,1,0\n802,2,14,801,21,17\n802,13,13\n801,26,31\n102,102,0,0\n").encode()
        out=radio.proof(raw,T,[800,801,802])
        self.assertEqual(out["native_radio_clerk_actions"],4)
        self.assertEqual(out["native_radio_correct_choices"],[1,1,0])
        self.assertTrue(out["native_radio_wrong_choice_no_progress"])
        self.assertTrue(out["native_radio_revisit_did_not_reaward"])
        for broken in (raw[:-1],raw.replace(b"1,0,0,1,1,1,1,3",b"1,1,1,1,1,1,1,3"),
                       raw.replace(b"0,1,1,0",b"0,0,1,0"),
                       raw.replace(b"801,21,17",b"801,25,17"),
                       raw.replace(b"102,102,0,0",b"102,102,0,1")):
            with self.assertRaises(source.SourceError):
                radio.proof(broken,T,[800,801,802])

    def test_binding_counts_doors_and_callbacks_but_no_false_radio_card(self):
        self.assertEqual((radio.ENTRY,radio.CLERK,radio.EXIT),((21,16),(13,12),(2,14)))
        self.assertFalse(radio.SCOPE["radio_card_or_pokegear_reward_tested_or_claimed"])
        self.assertFalse(radio.SCOPE["radio_tower_upper_floors_tested"])
        self.assertLess(len(windows_source_bytes(gold.read_runtime_harness(radio))),12_000)
        native=(a.ci.ROOT/radio.RUBY).read_text("utf-8")
        self.assertIn("check_event_trigger_there([0])",native)
        self.assertIn('["BlueJohtoGoldenrod.radio_quiz"]',native)
        self.assertIn("super_method==original",native)
        self.assertIn("Marshal.dump($bag)==bag",native)
        self.assertNotIn('flags["goldenrod_radio_quiz"]=',native)
        self.assertNotIn("pbReceiveItem(",native)

    def test_config_and_quiz_run_exact_project_ruby_logic(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Game.exe usa o mesmo fluxo e valida a sala real")
        root=a.ci.ROOT
        files=[root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/radio.RUBY,root/a.ilex.GOLDENROD]
        driver="""
ARGV.each { |f| load f }
module BlueJohtoPilot
  def self.regional_state; @state ||= {}; end
  def self.progress; regional_state; end
end
def _INTL(message); message; end
m=JohtoGoldenrodRadioCheck
b=BlueJohtoGoldenrod
m.decode_config(STDIN.read)
original=b.method(:radio_quiz)
b.singleton_class.prepend(m::StoryWitness)
raise unless b.method(:radio_quiz).super_method==original
m.instance_variable_set(:@record,[])
m.instance_variable_set(:@active,true)
def attempt(m,b,answers)
  m.instance_variable_set(:@answers,answers.dup)
  m.instance_variable_set(:@messages,[])
  m.instance_variable_set(:@menu,[])
  answer=b.radio_quiz
  raise unless m.answers.empty? && m.menu==answers
  answer
end
raise unless attempt(m,b,[])==false && b.progress.empty?
b.progress["ilex_passed"]=true
raise unless attempt(m,b,[0])==false && !b.progress.key?("goldenrod_radio_quiz")
raise unless attempt(m,b,[1,1,0])==true && b.progress["goldenrod_radio_quiz"]==true
raise unless attempt(m,b,[])==false && b.progress["goldenrod_radio_quiz"]==true
raise unless m.record==[[false,false,false,0],[true,false,false,1],[true,true,true,3],[true,false,true,0]]
puts "exact Radio Ruby quiz result"
"""
        def invoke(wire):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=wire,capture_output=True,check=False,timeout=20)
        real=radio.config(T,[800,801,802])
        out=invoke(real)
        self.assertEqual(out.returncode,0,out.stderr.decode(errors="replace"))
        self.assertEqual(out.stdout.strip(),b"exact Radio Ruby quiz result")
        for malformed in (real[:-1],real.replace(T.encode(),T.upper().encode()),radio.config(T,[800,801,801])):
            self.assertNotEqual(invoke(malformed).returncode,0)


class GoldenrodGymGateContract(unittest.TestCase):
    def test_gym_receipt_requires_each_prerequisite_and_never_a_false_plain(self):
        raw=("JOHTO_GOLDENROD_GYM_RESULT_V1\n"+T+"\n801,21,17\n27,26,27,26\n"
             "801,38,9,802,6,24\n802,13,5\n0,0,0,6,0,0,5,0,0,3,0,0,7,1,0\n0,0,0\n"
             "802,6,25,801,38,10\n801,21,17\n106,106,0,0\n").encode()
        result=gym.proof(raw,T,[800,801,802])
        self.assertTrue(result["hive_ilex_quiz_required_independently"])
        self.assertTrue(result["plain_before_actual_battle_rejected"])
        self.assertEqual(result["native_battle_invocations"],0)
        for bad in (raw[:-1],raw.replace(b"6,0,0,5,0,0",b"6,1,0,5,0,0"),
                    raw.replace(b"7,1,0",b"7,1,1"),
                    raw.replace(b"\n0,0,0\n",b"\n0,1,0\n"),
                    raw.replace(b"802,6,25,801,38,10",b"802,6,25,801,38,9"),
                    raw.replace(b"106,106,0,0",b"106,106,0,1")):
            with self.assertRaises(source.SourceError):
                gym.proof(bad,T,[800,801,802])

    def test_gym_binding_uses_pinned_original_guards_not_battle_or_badge_award(self):
        self.assertEqual((gym.WHITNEY,gym.EXIT),((13,4),(6,25)))
        self.assertFalse(gym.SCOPE["whitney_roster_compiled_or_battled"])
        self.assertFalse(gym.SCOPE["plain_badge_granted_or_claimed"])
        self.assertLess(len(windows_source_bytes(gold.read_runtime_harness(gym))),12_000)
        code=(a.ci.ROOT/gym.RUBY).read_text()
        self.assertIn('event.list.first.parameters==[SCRIPT]',code)
        self.assertIn('check_event_trigger_there([0])',code)
        self.assertIn('claim=BlueJohtoGoldenrod.whitney_badge',code)
        self.assertIn('method(:whitney).super_method==authored',code)
        self.assertIn('[0,6,5,3,7].each',code)
        self.assertNotIn('award(state,"JOHTO","PLAIN")',code)
        self.assertNotIn('flags["goldenrod_whitney_won"]=',code)

    def test_same_ruby_handler_requires_hive_ilex_quiz_and_roster(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Game.exe ainda executa o mesmo Ruby original")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/gym.RUBY,root/a.ilex.GOLDENROD)
        driver="""
event=ARGV.shift
ARGV.each { |f| load f }
class Profile
  attr_accessor :blue_regions
end
$PokemonGlobal=Profile.new
module BlueRegions
  def self.new_state(region); {"current"=>region,"badges"=>[]}; end
  def self.local_achievements(state,_); state.fetch("badges"); end
  def self.award(state,_,badge); state.fetch("badges") << badge; true; end
end
module BlueJohtoPilot
  def self.regional_state; $PokemonGlobal.blue_regions; end
  def self.progress; regional_state["flags"] ||= {}; end
end
class TrainerBattle
  def self.start(*); abort "test cannot fake battle"; end
end
def _INTL(text); text; end
q=JohtoGoldenrodGymCheck
b=BlueJohtoGoldenrod
q.decode_config(STDIN.read)
raise unless event==q::SCRIPT
b.singleton_class.prepend(q::Witness)
q.instance_variable_set(:@active,true)
q.instance_variable_set(:@results,[])
[0,6,5,3,7].each do |mask|
  _,prior=q.fixture(mask)
  q.instance_variable_set(:@messages,[])
  q.instance_variable_set(:@readiness,[])
  raise unless eval(event)==false && b.progress==prior
  raise unless q.messages==[mask==7 ? q::NO_TEAM : q::BLOCK]
  raise unless q.readiness==(mask==7 ? [false] : [])
end
q.instance_variable_set(:@messages,[])
raise unless b.whitney_badge==false && !b.plain_earned? && q.messages==[q::NO_PLAIN]
raise unless q.results==[false]*5
puts "original Whitney conditions verified"
"""
        wire=gym.config(T,[800,801,802])
        with tempfile.TemporaryDirectory() as temp:
            def run(raw):
                return subprocess.run([ruby,"--disable-gems","-e",driver,gym.EVENT_SCRIPT,*map(str,files)],
                                      cwd=temp,input=raw,capture_output=True,check=False,timeout=20)
            result=run(wire)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
            self.assertEqual(result.stdout.strip(),b"original Whitney conditions verified")
            for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),gym.config(T,[800,800,802])):
                self.assertNotEqual(run(bad).returncode,0)


class GoldenrodWhitneyContract(unittest.TestCase):
    def test_whitney_receipt_requires_both_ko_a_later_claim_and_no_duplicate(self):
        wire=("JOHTO_GOLDENROD_WHITNEY_RESULT_V1\n"+T+"\n802,6,24\n26,27\n802,13,5\n0,0,0\n"
              "1,1,0,0,2,0,0\n1,0,1,1,0,1\n0,1\n802,6,25,801,38,10\n53,53,0,0\n").encode()
        result=whit.proof(wire,T,[800,801,802])
        self.assertEqual(result["whitney_opponent_hp_after_victory"],[0,0])
        self.assertTrue(result["plain_absent_within_scene_and_immediately_after_win"])
        self.assertTrue(result["duplicate_plain_claim_refused"])
        self.assertTrue(result["native_decades_badges_unchanged"])
        for broken in (wire[:-1],wire.replace(b"1,1,0,0,2,0,0",b"1,1,0,1,2,0,0"),
                       wire.replace(b"1,1,0,0,2,0,0",b"1,1,0,0,2,1,0"),
                       wire.replace(b"1,0,1,1,0,1",b"1,1,1,1,0,1"),
                       wire.replace(b"1,0,1,1,0,1",b"1,0,1,1,1,1"),
                       wire.replace(b"53,53,0,0",b"53,53,0,1")):
            with self.assertRaises(source.SourceError):
                whit.proof(broken,T,[800,801,802])

    def test_selective_compiler_pins_hgss_moves_and_readback_before_marker(self):
        pbs=whit.team_pbs().decode()
        self.assertIn("Items = SUPERPOTION,SUPERPOTION",pbs)
        self.assertIn("Pokemon = CLEFAIRY,17\n    Moves = DOUBLESLAP,MIMIC,ENCORE,METRONOME",pbs)
        self.assertIn("Pokemon = MILTANK,19\n    Item = LUMBERRY\n    AbilityIndex = 1",pbs)
        compiler=whit.compile_stage()
        self.assertIn("old_types.merge(types)",compiler)
        self.assertIn("Marshal.dump(row)==Marshal.dump(compiled.fetch(key))",compiler)
        self.assertLess(compiler.index("old_trainers.merge"),compiler.index(whit.READY))
        good={**{k:"changed" for k in a.DATASETS|set(whit.EXTRA_DATASETS)},
              Path(a.ci.COMPILED).name:"ok",Path(a.PHASE).name:"ok",whit.EXTRA_MARKERS[0]:"ok"}
        a.compiler_changes({},good,(*whit.EXTRA_DATASETS,*whit.EXTRA_MARKERS))
        for bad in ({k:v for k,v in good.items() if k!=whit.EXTRA_MARKERS[0]}, {**good,"pokemon.dat":"bad"}):
            with self.assertRaises(source.SourceError):
                a.compiler_changes({},bad,(*whit.EXTRA_DATASETS,*whit.EXTRA_MARKERS))

    def test_bounded_ruby_read_is_valid_for_both_checkout_styles(self):
        actual=gold.read_runtime_harness(whit)
        lf=actual.replace(b"\r\n",b"\n")
        windows=windows_source_bytes(lf)
        self.assertEqual(windows_source_bytes(windows),windows)
        self.assertEqual(windows.count(b"\r\n"),lf.count(b"\n"))
        with tempfile.TemporaryDirectory() as temp, patch.object(a.ci,"ROOT",Path(temp).resolve()):
            path=a.ci.ROOT/whit.RUBY
            path.parent.mkdir(parents=True)
            for mode in (lf,windows):
                path.write_bytes(mode)
                self.assertEqual(gold.read_runtime_harness(whit),mode)
            path.write_bytes(windows+b"a"*(12_001-len(windows)))
            with self.assertRaises(source.SourceError):
                gold.read_runtime_harness(whit)

    def test_config_and_actor_wire_use_real_ruby(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Game.exe ainda verifica o mesmo Ruby")
        root=a.ci.ROOT
        asset=gold.read_runtime_harness(whit)
        self.assertLessEqual(len(windows_source_bytes(asset)),12_000)
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/whit.RUBY)
        driver=("event=ARGV.shift; ARGV.each { |f| load f }; STDIN.binmode; "
                "q=JohtoGoldenrodWhitneyCheck; raise unless event==q::SCRIPT; "
                "token,ids=q.decode_config(STDIN.read); puts token, ids.join(',')")
        def native(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,gym.EVENT_SCRIPT,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        wire=whit.config(T,[800,801,802])
        good=native(wire)
        self.assertEqual(good.returncode,0,good.stderr.decode(errors="replace"))
        self.assertEqual(good.stdout.splitlines(),[T.encode(),b"800,801,802"])
        for broken in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),whit.config(T,[800,800,802])):
            self.assertNotEqual(native(broken).returncode,0)
        txt=asset.decode()
        self.assertIn("fight[0,4]==[1,1,0,0]",txt)
        self.assertIn("native_badges=$player.badges.dup",txt)
        self.assertIn("check_event_trigger_there([0])",txt)
        for bypass in ('award(state,"JOHTO","PLAIN")','flags["goldenrod_whitney_won"]=',
                       'flags["goldenrod_plain_claimed"]=','.hp=','.decision='):
            self.assertNotIn(bypass,txt.replace("=="," eq "))


class GoldenrodFlowerContract(unittest.TestCase):
    def test_flower_receipt_requires_no_bypass_and_exact_single_bag_transition(self):
        raw=("JOHTO_GOLDENROD_FLOWER_RESULT_V1\n"+T+"\n801,38,10\n8,4,5,1,4,5,7\n"
             "801,43,7,802,5,8\n802,3,6\n0,1,0,0,0,1,0,0,0,0,1,1,1,1,1,1,1,0,1,1\n"
             "1,0,1,1\n802,5,9,801,43,8\n802,3,6\n801,38,10\n34,34,0,0\n").encode()
        out=flower.proof(raw,T,[800,801,802])
        self.assertEqual(out["squirtbottle_quantity_after"],[0,0,1,1])
        self.assertTrue(out["native_squirtbottle_denied_without_plain_even_if_ready"])
        self.assertTrue(out["native_squirtbottle_revisit_no_duplicate"])
        for bad in (raw[:-1],raw.replace(b"0,1,0,0,0",b"0,1,1,0,1"),
                    raw.replace(b"\n1,0,1,1\n",b"\n1,0,2,1\n"),
                    raw.replace(b"802,5,9,801,43,8",b"802,5,9,801,43,7"),
                    raw.replace(b"34,34,0,0",b"34,34,0,1")):
            with self.assertRaises(source.SourceError):
                flower.proof(bad,T,[800,801,802])

    def test_uses_only_native_verified_key_item_and_canonical_flower_offsets(self):
        self.assertEqual((flower.ENTRY,flower.FLORIST,flower.EXIT),((43,7),(3,5),(5,9)))
        self.assertFalse(flower.SCOPE["sudowoodo_watering_battle_or_capture_tested"])
        self.assertLessEqual(len(windows_source_bytes(gold.read_runtime_harness(flower))),12_000)
        good={"@id":"SQUIRTBOTTLE","@pocket":8,"@price":0,"@field_use":0,"@battle_use":0,
              "@flags":[b"KeyItem"],"@consumable":False}
        for edits in ({},{"@pocket":1},{"@flags":[]},{"@field_use":1},{"@consumable":True}):
            row=RubyObject("GameData::Item",{**good,**edits})
            with patch.object(flower,"loads",return_value={"SQUIRTBOTTLE":row}):
                if edits:
                    with self.assertRaises(source.SourceError):
                        flower.verify_item(b"native")
                else:
                    self.assertEqual(flower.verify_item(b"native"),row)
        src=(a.ci.ROOT/flower.RUBY).read_text()
        self.assertIn("value=super(item,quantity)",src)
        self.assertIn("check_event_trigger_there([0])",src)
        self.assertNotIn("$bag.add",src)
        self.assertNotIn('flags["goldenrod_squirtbottle_received"]=',src)

    def test_ruby_wire_and_pinned_flower_handler_fail_closed_then_grant_once(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Game.exe usa o mesmo wire e callbacks")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/flower.RUBY,root/a.ilex.GOLDENROD)
        driver="""
ARGV.each { |f| load f }
class BlueFixtureBag
  attr_reader :qty
  def initialize; @qty=0; end
  def quantity(_); @qty; end
  def give(n); @qty+=n; true; end
end
$bag=BlueFixtureBag.new
module BlueRegions
  def self.local_achievements(state,_); state.fetch("badges"); end
end
module BlueJohtoPilot
  def self.regional_state; @state ||= {"badges"=>[],"progress"=>{}}; end
  def self.progress; regional_state.fetch("progress"); end
end
module GameData
  class Item
    def self.exists?(item); item==:SQUIRTBOTTLE; end
  end
end
def pbReceiveItem(item,n=1)
  raise unless item==:SQUIRTBOTTLE
  $bag.give(n)
end
def _INTL(x); x; end
q=JohtoGoldenrodFlowerCheck
q.decode_config(STDIN.read)
b=BlueJohtoGoldenrod
orig=b.method(:flower_shop)
b.singleton_class.prepend(q::StoryWitness)
raise unless b.method(:flower_shop).super_method==orig
q.instance_variable_set(:@active,true)
[:records,:receives,:messages].each { |key| q.instance_variable_set("@"+key.to_s,[]) }
Dir.mkdir("Data")
File.binwrite(b::FLOWER_READY,b::FLOWER_READY_VALUE)
raise unless b.flower_shop==false && b.progress.empty?
File.unlink(b::FLOWER_READY)
BlueJohtoPilot.regional_state["badges"] << "PLAIN"
raise unless b.flower_shop==false && b.progress.empty?
File.binwrite(b::FLOWER_READY,b::FLOWER_READY_VALUE)
raise unless b.flower_shop==true && b.flower_shop==false && $bag.qty==1 && q.receives==[[1,0,1,1]]
raise unless q.records==[[false,true,false,false,0],[true,false,false,false,0],
                         [true,true,true,true,1],[true,true,false,true,1]]
puts 'actual regional flower gating'
"""
        wire=flower.config(T,[800,801,802])
        def run(raw):
            with tempfile.TemporaryDirectory() as temp:
                return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],cwd=temp,
                                      input=raw,capture_output=True,check=False,timeout=20)
        result=run(wire)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.strip(),b"actual regional flower gating")
        for broken in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),flower.config(T,[800,801,801])):
            self.assertNotEqual(run(broken).returncode,0)


class GoldenrodR35Contract(unittest.TestCase):
    def test_r35_receipt_requires_native_shifted_roundtrip_and_exact_park_apron(self):
        raw=("JOHTO_GOLDENROD_R35_RESULT_V1\n"+T+"\n800,43,8\n23,43,43,23\n"
             "800,32,0,8,801,22,50\n801,16,19\n801,22,50,2,800,32,0\n800,43,8\n134,134,0,0\n").encode()
        out=r35.proof(raw,T,[800,801])
        self.assertEqual(out["native_map_factory_border_crossings"],2)
        self.assertTrue(out["national_park_gate_apron_reached_on_route35"])
        self.assertFalse(out["national_park_entered"])
        self.assertFalse(out["route36_direct_shortcut_compiled"])
        for bad in (raw[:-1],raw.replace(b"801,22,50",b"801,32,50"),
                    raw.replace(b"801,16,19",b"801,16,18"),
                    raw.replace(b"2,800,32,0",b"8,800,32,0"),
                    raw.replace(b"134,134,0,0",b"134,134,0,1")):
            with self.assertRaises(source.SourceError):
                r35.proof(bad,T,[800,801])

    def test_compiler_adds_only_original_35_connection_not_36(self):
        ids=[800,801]
        pbs=r35.regional_pbs(ids)
        self.assertEqual(pbs[a.LOCAL_PBS_CONNECTIONS],b"801,South,0,800,North,10\n")
        old=[[10,b"W",0,11,b"E",1]]
        exact=[801,b"S",0,800,b"N",10]
        om={10:object()}
        nm={**om, **{k:RubyObject("GameData::MapMetadata",
                      {"@real_name":s[2],"@outdoor_map":True}) for k,s in zip(ids,r35.SPEC)}}
        r35.preserve_tables(old,old+[exact],om,nm,ids)
        for bad in (old+[[801,b"S",0,800,b"N",0]],old+[exact,[801,b"N",26,802,b"S",0]],old+[[800,b"N",0,801,b"S",10]]):
            with self.assertRaises(source.SourceError):
                r35.preserve_tables(old,bad,om,nm,ids)

    def test_r35_config_and_exact_map_factory_only(self):
        src=(a.ci.ROOT/r35.RUBY).read_text()
        self.assertIn("O.cross_pbs(scene,city_edge,route_edge,8)",src)
        self.assertIn("O.cross_pbs(scene,route_edge,city_edge,2)",src)
        self.assertIn("$game_map.events.empty?",src)
        for bypass in ("reserve_transfer","transfer_player","pbWarp","moveto(","pbReceiveItem("):
            self.assertNotIn(bypass,src)
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe usa o mesmo wire")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/r35.RUBY)
        driver=("ARGV.each { |f| load f }; STDIN.binmode; "
                "token,ids=JohtoGoldenrodR35Check.decode_config(STDIN.read); puts token, ids.join(',')")
        def run(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        wire=r35.config(T,[800,801])
        result=run(wire)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[T.encode(),b"800,801"])
        for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),r35.config(T,[800,800])):
            self.assertNotEqual(run(bad).returncode,0)


class NationalParkSouthContract(unittest.TestCase):
    def test_exact_native_portaria_roundtrip_with_no_state(self):
        raw=("JOHTO_PARK_SOUTH_RESULT_V1\n"+T+"\n800,16,19\n1,8,13,14,8\n"
             "800,1,16,18,802,25,10,8\n802,2,25,2,801,32,80,8\n801,43,78\n"
             "801,1,32,81,802,25,3,2\n802,1,25,11,800,16,19,2\n800,16,19,44,44,0,0\n").encode()
        result=park.proof(raw,T,[800,801,802])
        self.assertEqual(result["native_player_touch_transfers"],4)
        self.assertTrue(result["national_park_fountain_path_reached"])
        self.assertFalse(result["route36_direct_shortcut_compiled"])
        for bad in (raw[:-1],raw.replace(b"802,25,10,8",b"802,25,11,8"),
                    raw.replace(b"801,43,78",b"801,67,36"),raw.replace(b"44,44,0,0",b"44,44,0,1")):
            with self.assertRaises(source.SourceError):
                park.proof(bad,T,[800,801,802])

    def test_no_connection_compilation_or_escape(self):
        ids=[800,801,802]
        self.assertEqual(set(park.regional_pbs(ids)),{a.LOCAL_PBS_METADATA})
        old=[[10,b"W",0,11,b"E",1]]
        meta={10:object()}
        added={n:RubyObject("GameData::MapMetadata",{"@real_name":name,"@outdoor_map":outside})
               for n,name,outside in zip(ids,(park.SPEC[0][2],park.SPEC[1][2],park.ROOM),(True,True,False))}
        park.preserve_tables(old,old,meta,{**meta,**added},ids)
        for changed in (old+[[800,b"N",26,803,b"S",0]],old+[[801,b"E",0,803,b"W",0]]):
            with self.assertRaises(source.SourceError):
                park.preserve_tables(old,changed,meta,{**meta,**added},ids)
        before={"map_connections.dat":"original"}
        after={**before,"map_metadata.dat":"new",Path(a.PHASE).name:"added",Path(a.ci.COMPILED).name:"added"}
        a.compiler_changes(before,after,connection_count=0)
        with self.assertRaises(source.SourceError):
            a.compiler_changes(before,{**after,"map_connections.dat":"changed"},connection_count=0)
        from unittest.mock import patch
        with patch.object(a.o,"sha",return_value=a.MAIN_SHA256):
            code=a.regional_main(b"original",True,T,metadata_count=3,connection_count=0)
        self.assertNotIn(b"compile_connections",code)
        self.assertNotIn(b"map_connections.dat",code)
        self.assertIn(b"compile_map_metadata",code)

    def test_authentic_paired_gate_thresholds_and_ruby_config(self):
        self.assertEqual([x[2] for x in park.doors([800,801,802])],[(16,18),(25,2),(32,81),(25,11)])
        src=(a.ci.ROOT/park.RUBY).read_text()
        self.assertIn("O.cross(scene,",src)
        self.assertIn("O.dry_walk([park,43,78])",src)
        for forbidden in ("reserve_transfer","transfer_player","pbWarp","moveto(","pbReceiveItem(","O.cross_pbs("):
            self.assertNotIn(forbidden,src)
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe usa o mesmo wire")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/park.RUBY)
        driver=("ARGV.each { |f| load f }; STDIN.binmode; "
                "token,ids=JohtoNationalParkSouthCheck.decode_config(STDIN.read); puts token, ids.join(',')")
        def run(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        wire=park.config(T,[800,801,802])
        result=run(wire)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[T.encode(),b"800,801,802"])
        for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),park.config(T,[800,801,801])):
            self.assertNotEqual(run(bad).returncode,0)


class NationalParkEastContract(unittest.TestCase):
    def test_east_receipt_requires_gate_west_route_two_blocks_and_return(self):
        raw=("JOHTO_PARK_EAST_RESULT_V1\n"+T+"\n800,43,78\n66,8,25,1,27,8,65\n"
             "800,1,67,36,802,2,7,6\n802,2,10,7,801,18,9,6\n"
             "801,35,9,6,36,9,0\n801,35,8,6,36,8,0\n"
             "801,1,17,9,802,9,7,4\n802,1,1,7,800,66,36,4\n800,43,78,202,200,2,0\n").encode()
        receipt=east.proof(raw,T,[800,801,802])
        self.assertEqual(receipt["native_player_touch_transfers"],4)
        self.assertTrue(receipt["route36_west_entered"])
        self.assertEqual(receipt["native_route36_east_hold_bumps"],2)
        self.assertFalse(receipt["route36_far_side_reachable_under_test"])
        for bad in (raw[:-1],raw.replace(b"801,18,9,6",b"801,61,8,6"),
                    raw.replace(b"36,8,0",b"36,8,1"),raw.replace(b"202,200",b"202,202")):
            with self.assertRaises(source.SourceError):
                east.proof(bad,T,[800,801,802])

    def test_east_gate_compiles_no_r35_r37_or_far_shortcut(self):
        ids=[800,801,802]
        self.assertEqual(east.CONNECTION_COUNT,0)
        self.assertEqual(set(east.regional_pbs(ids)),{a.LOCAL_PBS_METADATA})
        self.assertEqual([x[2] for x in east.doors(ids)],[(67,36),(10,7),(17,9),(1,7)])
        self.assertEqual([x["from_id"] for x in east.SOURCE_EXCLUDED],[114,117])
        old=[[10,b"W",0,11,b"E",1]]
        meta={10:object()}
        added={n:RubyObject("GameData::MapMetadata",{"@real_name":name,"@outdoor_map":outside})
               for n,name,outside in zip(ids,(east.SPEC[0][2],east.SPEC[1][2],east.ROOM),(True,True,False))}
        east.preserve_tables(old,old,meta,{**meta,**added},ids)
        for bad in (old+[[114,b"N",26,801,b"S",0]],old+[[117,b"S",0,801,b"N",0]]):
            with self.assertRaises(source.SourceError):
                east.preserve_tables(old,bad,meta,{**meta,**added},ids)

    def test_east_runner_uses_stock_walk_and_passability_and_real_wire(self):
        src=(a.ci.ROOT/east.RUBY).read_text()
        self.assertIn("$game_player.passable?(x,y,direction)",src)
        self.assertIn("O.measure_foot_action(:bump,spot)",src)
        self.assertIn("$game_player.move_generic(6,true)",src)
        self.assertIn("!seen[[61,8]]",src)
        for forbidden in ("reserve_transfer","transfer_player","pbWarp","moveto(","pbWildBattle","O.cross_pbs("):
            self.assertNotIn(forbidden,src)
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe usa o mesmo wire")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/east.RUBY)
        driver=("ARGV.each { |f| load f }; STDIN.binmode; "
                "token,ids=JohtoNationalParkEastCheck.decode_config(STDIN.read); puts token, ids.join(',')")
        def run(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        wire=east.config(T,[800,801,802])
        result=run(wire)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[T.encode(),b"800,801,802"])
        for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),east.config(T,[800,801,801])):
            self.assertNotEqual(run(bad).returncode,0)


class SudowoodoPreflightContract(unittest.TestCase):
    def test_original_r36_sudowoodo_report_refusals_and_native_api_gap(self):
        raw=("JOHTO_R36_SUDOWOODO_RESULT_V1\n"+T+"\n800,18,9\n25,1,26\n800,35,9\n"
             "0,0,0,0,0,1,0,0,0,0,1,1,1,0,0,1,1,1,1,0\n0,1,1,1\n"
             "800,35,9,6,36,9,800,35,8,6,36,8\n800,18,9,54,52,2,0\n0,0,1\n").encode()
        receipt=sudo.proof(raw,T,[800])
        self.assertEqual(receipt["original_sudowoodo_callback_refusals"],4)
        self.assertFalse(receipt["legacy_pbWildBattle_available"])
        self.assertTrue(receipt["native_WildBattle_start_core_available"])
        self.assertEqual(receipt["native_sudowoodo_battles"],0)
        self.assertFalse(receipt["route36_east_opened"])
        for bad in (raw[:-1],raw.replace(b"1,1,1,1,0",b"1,1,1,1,1"),
                    raw.replace(b"0,1,1,1\n800",b"1,1,1,1\n800"),
                    raw.replace(b"2,0\n0,0,1",b"2,0\n0,1,1")):
            with self.assertRaises(source.SourceError):
                sudo.proof(bad,T,[800])

    def test_sudowoodo_exact_native_compatibility_gap_stays_no_shim_and_no_new_seams(self):
        ids=[800]
        self.assertEqual(sudo.CONNECTION_COUNT,0)
        self.assertEqual(set(sudo.regional_pbs(ids)),{a.LOCAL_PBS_METADATA})
        base=[[10,b"W",0,11,b"E",1]]
        meta={10:object()}
        added={800:RubyObject("GameData::MapMetadata",{"@real_name":sudo.SPEC[0][2],"@outdoor_map":True})}
        sudo.preserve_tables(base,base,meta,{**meta,**added},ids)
        with self.assertRaises(source.SourceError):
            sudo.preserve_tables(base,base+[[114,b"N",0,800,b"S",0]],meta,{**meta,**added},ids)
        original=(a.ci.ROOT/"scripts/regions/JohtoGoldenrod.rb").read_text()
        self.assertIn("return false unless pbWildBattle(:SUDOWOODO, 20) == true",original)
        src=(a.ci.ROOT/sudo.RUBY).read_text()
        for expected in ("$game_player.check_event_trigger_there([0])",
                         "return super unless q.active?", "WildBattle.respond_to?(:start_core)",
                         "story.flower_shop==true", "$player.able_pokemon_count==1", "O.measure_foot_action(:bump,"):
            self.assertIn(expected,src)
        for forbidden in ("def pbWildBattle", "WildBattle.start(", "WildBattle.start_core(",
                          "flags[CLEARED]=", "reserve_transfer","transfer_player","pbWarp","moveto("):
            self.assertNotIn(forbidden,src)

    def test_sudowoodo_original_source_path_accepts_absolute_but_not_same_basename_elsewhere(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ensaio de source_location requer Ruby")
        root=a.ci.ROOT
        original=(root/"scripts/regions/JohtoGoldenrod.rb").read_bytes().replace(b"\r\n",b"\n")
        git_blob=b"blob "+str(len(original)).encode("ascii")+b"\x00"+original
        self.assertEqual(hashlib.sha1(git_blob).hexdigest(),a.ilex.GOLDENROD_BLOB)
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/sudo.RUBY)
        driver=("ARGV.each { |f| load f }; "
                "cb=BlueJohtoGoldenrod.method(:sudowoodo); puts cb.source_location.first; "
                "JohtoR36SudowoodoPreflightCheck.original_callback!(cb)")
        with tempfile.TemporaryDirectory() as temp:
            cwd=Path(temp)
            rel=Path(sudo.a.ilex.GOLDENROD_TARGET)
            alternate=Path("Other")/rel.name
            for p in (cwd/rel,cwd/alternate):
                p.parent.mkdir(parents=True)
                p.write_bytes(original)
            def run(r):
                return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files),r.as_posix()],
                                      cwd=cwd,capture_output=True,check=False,timeout=20)
            for r in (rel,cwd/rel):
                result=run(r)
                self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
            absolute=run(cwd/rel).stdout.decode().strip()
            self.assertEqual(Path(absolute).resolve(),(cwd/rel).resolve())
            rejected=run(cwd/alternate)
            self.assertNotEqual(rejected.returncode,0)
            self.assertIn(b"Callback",rejected.stderr)

    def test_sudowoodo_real_ruby_witness_executes_pinned_guard_all_four_cases(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Gating preflight da R36 requer Ruby")
        root=a.ci.ROOT
        source_bytes=(root/a.ilex.GOLDENROD).read_bytes().replace(b"\r\n",b"\n")
        git_blob=b"blob "+str(len(source_bytes)).encode("ascii")+b"\x00"+source_bytes
        self.assertEqual(hashlib.sha1(git_blob).hexdigest(),a.ilex.GOLDENROD_BLOB)
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/sudo.RUBY)
        driver="""
ARGV.each { |f| load f }
q=JohtoR36SudowoodoPreflightCheck
b=BlueJohtoGoldenrod
original=b.method(:sudowoodo)
q.original_callback!(original)
b.singleton_class.prepend(q::StoryWitness)
raise unless b.method(:sudowoodo).super_method==original

# Fixture supplies only host storage/inventory and catalogs; calls below
# execute the pinned original flower and tree handlers via real Ruby.
module BlueRegions
  def self.local_achievements(state,_); state.fetch("badges"); end
end
module BlueJohtoPilot
  def self.regional_state; @state ||= {"badges"=>[],"progress"=>{}}; end
  def self.progress; regional_state.fetch("progress"); end
end
class FixtureBag
  attr_reader :qty
  def initialize; @qty=0; end
  def has?(item); item==:SQUIRTBOTTLE && @qty>0; end
  def receive(item,n); raise unless item==:SQUIRTBOTTLE && n==1; @qty+=n; true; end
end
$bag=FixtureBag.new
module GameData
  class Species
    def self.exists?(s); s==:SUDOWOODO; end
  end
  class Item
    def self.exists?(x); x==:SQUIRTBOTTLE; end
  end
end
class WildBattle
  def self.start_core(*); raise "battle must not start"; end
end
def pbReceiveItem(item,n=1); $bag.receive(item,n); end
def _INTL(string); string; end
q.instance_variable_set(:@active,true)
q.instance_variable_set(:@trials,[])
q.instance_variable_set(:@messages,[])
raise unless b.sudowoodo==false && b.progress.empty? && q.messages.empty?
BlueJohtoPilot.regional_state["badges"] << "PLAIN"
raise unless b.sudowoodo==false && b.progress.empty? && q.messages.empty?
File.binwrite(b::FLOWER_READY,b::FLOWER_READY_VALUE)
raise unless b.flower_shop && $bag.qty==1 && b.progress=={"goldenrod_squirtbottle_received"=>true}
File.unlink(b::FLOWER_READY)
q.messages.clear
raise unless b.sudowoodo==false && q.messages==[q::REFUSAL]
File.binwrite(b::SUDOWOODO_READY,b::SUDOWOODO_READY_VALUE)
q.messages.clear
raise unless b.sudowoodo==false && q.messages==[q::REFUSAL]
raise unless q.trials==[[false,false,false,false,false],[true,false,false,false,false],
                       [true,true,true,false,false],[true,true,true,true,false]]
raise unless b.progress=={"goldenrod_squirtbottle_received"=>true} && $bag.qty==1
puts "actual pinned Sudowoodo and story witness gating"
"""
        with tempfile.TemporaryDirectory() as temp:
            cwd=Path(temp)
            rel=Path(a.ilex.GOLDENROD_TARGET)
            scripted=cwd/rel
            scripted.parent.mkdir(parents=True)
            scripted.write_bytes(source_bytes)
            test_script=cwd/"run-witness-contract.rb"
            test_script.write_text(driver,encoding="utf-8")
            result=subprocess.run([ruby,"--disable-gems",str(test_script),*map(str,files),rel.as_posix()],
                                  cwd=cwd,capture_output=True,check=False,timeout=45)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.strip(),b"actual pinned Sudowoodo and story witness gating")

    def test_sudowoodo_preflight_real_ruby_config(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("O Game.exe usa o mesmo wire")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/sudo.RUBY)
        driver=("ARGV.each { |f| load f }; STDIN.binmode; "
                "token,id=JohtoR36SudowoodoPreflightCheck.decode_config(STDIN.read); puts token, id")
        def run(raw):
            return subprocess.run([ruby,"--disable-gems","-e",driver,*map(str,files)],
                                  input=raw,capture_output=True,check=False,timeout=20)
        wire=sudo.config(T,[800])
        result=run(wire)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout.splitlines(),[T.encode(),b"800"])
        for bad in (wire[:-1],wire.replace(T.encode(),T.upper().encode()),sudo.config(T,[799])):
            self.assertNotEqual(run(bad).returncode,0)


class SudowoodoNativeContract(unittest.TestCase):
    def test_sudowoodo_native_receipt_rejects_flee_loss_as_win_or_false_capture(self):
        raw=(chr(10).join(["JOHTO_R36_SUDOWOODO_NATIVE_RESULT_V1",T,"800,18,9","25,2,2,25",
                           "0,0,0,0","0,0,0,0","3,3,0,0","2,2,0,1","1,1,1,0","0,0,0,0,1",
                           "800,37,9,1,1","800,18,9,54,54,0,1",""])).encode()
        receipt=sd_native.proof(raw,T,[800])
        self.assertEqual(receipt["native_sudowoodo_battle_decisions"],[3,2,1])
        self.assertFalse(receipt["native_capture"])
        self.assertEqual(receipt["native_steps_through_unblocked_lane"],4)
        for bad in (raw[:-1],raw.replace(b"3,3,0,0",b"1,1,1,0"),raw.replace(b"2,2,0,1",b"1,1,1,0"),
                    raw.replace(b"1,1,1,0",b"4,4,1,0"),raw.replace(b"0,0,0,0,1",b"0,0,1,0,1")):
            with self.assertRaises(source.SourceError):
                sd_native.proof(bad,T,[800])

    def test_sudowoodo_candidate_adapter_guard_and_stock_numeric_semantics_are_local_only(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Semântica do adaptador é Ruby")
        root=a.ci.ROOT
        files=(root/a.ilex.GOLDENROD,root/sd_native.ADAPTER)
        for path,sha in zip(files,(a.ilex.GOLDENROD_BLOB,sd_native.ADAPTER_BLOB)):
            raw=path.read_bytes().replace(b"\r\n",b"\n")
            self.assertEqual(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest(),sha)
        driver="""
ARGV.each { |f| load f }
b=BlueJohtoGoldenrod
module BlueRegions
  def self.local_achievements(state,_); state.fetch("badges"); end
end
module BlueJohtoPilot
  def self.regional_state; @state ||= {"badges"=>[],"progress"=>{}}; end
  def self.progress; regional_state.fetch("progress"); end
end
module GameData
  class Species
    def self.exists?(id); id==:SUDOWOODO; end
  end
end
class FixtureBag
  attr_accessor :has
  def has?(item); has && item==:SQUIRTBOTTLE; end
end
class FixturePlayer
  attr_accessor :able_pokemon_count
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
class WildBattle
  def self.start(*); raise "Boolean API is forbidden"; end
  def self.start_core(*args); $calls << args; $decision; end
end
def pbMessage(*); nil; end
def _INTL(x); x; end

$bag=FixtureBag.new
$player=FixturePlayer.new
$player.able_pokemon_count=1
$skip=false
$calls=[]
stock=WildBattle.method(:start_core)
callback=b.method(:sudowoodo)
bridge=BlueJohtoR36SudowoodoNative
raise unless bridge.install!(Module.new)==false && bridge.install!(b)==true && bridge.install!(b)==false
raise if (Object.private_method_defined?(:pbWildBattle) || Object.method_defined?(:pbWildBattle))
raise unless b.singleton_class.private_method_defined?(:pbWildBattle) && b.method(:sudowoodo)==callback
raise if b.send(:pbWildBattle,:PIKACHU,20) || b.send(:pbWildBattle,:SUDOWOODO,21) ||
         b.send(:pbWildBattle,:SUDOWOODO,20.0)
flag="goldenrod_squirtbottle_received"
clear="route36_sudowoodo_cleared"
state=BlueJohtoPilot.regional_state
flags=b.progress
$decision=1
raise unless b.sudowoodo==false
state["badges"] << "PLAIN"
raise unless b.sudowoodo==false
flags[flag]=true
$bag.has=true
raise unless b.sudowoodo==false
File.binwrite(b::SUDOWOODO_READY,b::SUDOWOODO_READY_VALUE)
$bag.has=false
raise unless b.sudowoodo==false
$bag.has=true
$player.able_pokemon_count=0
raise unless b.sudowoodo==false
$player.able_pokemon_count=1
$skip=true
raise unless b.sudowoodo==false && $calls.empty? && !flags.key?(clear)
$skip=false
[0,2,3,5,6,nil,true,1.0,4.0].each do |decision|
  $decision=decision
  raise unless b.sudowoodo==false && !flags.key?(clear)
end
[1,4].each do |decision|
  $decision=decision
  raise unless b.sudowoodo==true && flags.delete(clear)==true
end
raise unless $calls==Array.new(11,[:SUDOWOODO,20]) && WildBattle.method(:start_core)==stock
puts "regional-only adapter; rejected false wins, recognized numeric KO/capture"
"""
        with tempfile.TemporaryDirectory() as temp:
            cwd=Path(temp)
            (cwd/"Data").mkdir()
            script=cwd/"outcome-contract.rb"
            script.write_text(driver,encoding="utf-8")
            result=subprocess.run([ruby,"--disable-gems",str(script),*map(str,files)],cwd=cwd,
                                  capture_output=True,check=False,timeout=45)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors="replace"))
        self.assertIn(b"regional-only adapter",result.stdout)

    def test_sudowoodo_native_lane_uses_stock_step_not_event_avoidance(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Caminhada da faixa sul requer Ruby")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/sd_native.RUBY)
        script="""
ARGV.each { |f| load f }
module Graphics
  def self.update; end
end
module System
  def self.uptime; 0; end
end
class Terrain
  def can_surf; false; end
  alias ledge can_surf
  alias ice can_surf
  alias waterfall can_surf
  alias waterfall_crest can_surf
end
class Corridor
  def map_id; 800; end
  def valid?(x,y); (35..37).cover?(x) && y==9; end
  def terrain_tag(*); Terrain.new; end
  def events; {1=>Struct.new(:x,:y,:through).new(36,9,true)}; end
end
$game_map=Corridor.new
$PokemonGlobal=Struct.new(:surfing,:diving,:bicycle).new(false,false,false)
class Walker
  attr_reader :x,:walks
  attr_accessor :sealed
  def initialize; @x=35; @walks=[]; end
  def y; 9; end
  def through; false; end
  def moving?; false; end
  def update; end
  def passable?(x,y,direction)
    dx={6=>1,4=>-1}[direction]
    dx && !@sealed && $game_map.valid?(x+dx,y)
  end
  def move_generic(d,active)
    raise unless active && passable?(@x,9,d)
    @x+={6=>1,4=>-1}.fetch(d)
    @walks << [@x,9]
  end
end
$game_player=Walker.new
core=JohtoOpeningNativeCheck
qa=JohtoR36SudowoodoNativeCheck
begin
  core.path_to([37,9],dry:true)
  raise "planner unexpectedly ignored through event"
rescue RuntimeError => err
  raise unless err.message.include?("porta sem percurso no motor")
end
$game_player.sealed=true
begin
  qa.walk_open_lane(800,6)
  raise "closed lane incorrectly traversed"
rescue RuntimeError => err
  raise unless err.message.include?("Faixa sul bloqueada") && $game_player.walks.empty?
end
$game_player.sealed=false
raise unless qa.walk_open_lane(800,6)==2 && qa.walk_open_lane(800,4)==2
raise unless $game_player.walks==[[36,9],[37,9],[36,9],[35,9]] && core.position==[800,35,9]
puts "native step contract uses both stock permission and actual coordinates"
"""
        with tempfile.TemporaryDirectory() as temp:
            driver=Path(temp)/"lane-open.rb"
            driver.write_text(script,encoding="utf-8")
            checked=subprocess.run([ruby,"--disable-gems",str(driver),*map(str,files)],
                                   capture_output=True,check=False,timeout=45)
        self.assertEqual(checked.returncode,0,checked.stderr.decode(errors="replace"))
        self.assertIn(b"both stock permission and actual coordinates",checked.stdout)

    def test_sudowoodo_native_harness_uses_stock_controls_in_bounded_exact_file(self):
        raw=(a.ci.ROOT/sd_native.RUBY).read_bytes()
        self.assertLessEqual(len(raw.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")),15_000)
        for term in (b"def pbStartBattle",b"def pbEndBattle",b"battle.wildBattle?",b"q.mode==:run ? 3 : 0",
                     b"@battle.decision",b'open?(map)==expected',b'$game_switches[97]=original_skip',
                     b'$game_temp.battle_rules.merge!(original_rules)',b"walk_open_lane(r36,6)"):
            self.assertIn(term,raw)
        for term in (b"@battle.decision=",b"moveto(",b'$game_self_switches[[r36,1,"A"]]=true',
                     b"def pbWildBattle",b"transfer_player",b"def pbRegisterMove"):
            self.assertNotIn(term,raw)


class R36R37NativeContract(unittest.TestCase):
    def test_r36_r37_receipt_demands_eight_blocked_directions_before_and_one_pair_after(self):
        raw=(chr(10).join(["JOHTO_R36_R37_NATIVE_RESULT_V1",T,"800,18,9","40,1,1,1,12,12,1,38",
                           "0,0,0,0,0,0,0,0","0,0,0,1,1,1","0,0,1,0,0,0,1,0",
                           "800,28,0,8,801,28,22","801,28,12","801,28,22,2,800,28,0",
                           "800,18,9,108,108,0",""])).encode()
        result=gate37.proof(raw,T,[800,801])
        self.assertEqual(result["native_map_factory_border_crossings"],2)
        self.assertEqual(result["outbound_and_inbound_blocked_lane_count_before_clear"],4)
        self.assertEqual(result["stock_pbs_only_tested_open_pair_x"],28)
        self.assertEqual(result["additional_battles"],0)
        for bad in (raw[:-1],raw.replace(b"0,0,0,0,0,0,0,0",b"0,0,1,0,0,0,0,0"),
                    raw.replace(b"0,0,1,0,0,0,1,0",b"0,1,1,0,0,1,1,0"),
                    raw.replace(b"800,28,0,8,801,28,22",b"800,29,0,8,801,29,22")):
            with self.assertRaises(source.SourceError):
                gate37.proof(bad,T,[800,801])

    def test_r36_r37_only_native_original_seam_and_no_ecruteak_load(self):
        ids=[800,801]
        self.assertEqual(gate37.regional_pbs(ids)[a.LOCAL_PBS_CONNECTIONS],b"801,South,0,800,North,0"+bytes([10]))
        old=[[40,b"W",0,41,b"E",1]]
        row=[801,b"S",0,800,b"N",0]
        meta={10:object()}
        added={n:RubyObject("GameData::MapMetadata",{"@real_name":spec[2],"@outdoor_map":True})
               for n,spec in zip(ids,gate37.SPEC)}
        gate37.preserve_tables(old,old+[row],meta,{**meta,**added},ids)
        for bad in (old+[[801,b"S",0,800,b"N",2]],old+[row,[84,b"S",10,801,b"N",0]],old+[row,[114,b"N",26,800,b"S",0]]):
            with self.assertRaises(source.SourceError):
                gate37.preserve_tables(old,bad,meta,{**meta,**added},ids)

    def test_pinned_original_r36_callback_rejects_all_missing_inputs_without_fabricated_open(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Ação original da R36 requer Ruby")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/gate37.RUBY,root/gate37.ECR_REL)
        for rel,blob in ((gate37.ECR_REL,gate37.ECR_BLOB),(sd_native.RUBY,gate37.V23_BLOB)):
            raw=(root/rel).read_bytes().replace(bytes([13,10]),bytes([10]))
            self.assertEqual(hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest(),blob)
        src=(root/gate37.RUBY).read_text()
        for k in ("factory.isPassableFromEdge?(x,-1)","factory.isPassable?(r36,x,0)",
                  "$game_player.check_event_trigger_there([0])","O.cross_pbs(scene,a,b,8)","O.cross_pbs(scene,b,a,2)"):
            self.assertIn(k,src)
        for k in ("reserve_transfer","transfer_player","moveto(","through=","WildBattle.","flags[FLAG]="):
            self.assertNotIn(k,src)
        driver="""
ARGV.each { |f| load f }
q=JohtoR36R37NativeCheck
b=BlueJohtoEcruteak
orig=b.method(:route36)
b.singleton_class.prepend(q::StoryWitness)
raise unless b.method(:route36).super_method==orig
module BlueRegions
  def self.local_achievements(state,_); state.fetch("badges"); end
end
module BlueJohtoPilot
  def self.regional_state; @state ||= {"badges"=>[],"progress"=>{}}; end
  def self.progress; regional_state.fetch("progress"); end
end
def _INTL(x); x; end
q.instance_variable_set(:@active,true)
q.instance_variable_set(:@answers,[])
q.instance_variable_set(:@messages,[])
state=BlueJohtoPilot.regional_state
flags=b.progress
requirements=["route35_visited","goldenrod_squirtbottle_received","route36_sudowoodo_cleared"]
4.times do |missing|
  state["badges"].replace(missing==0 ? [] : ["PLAIN"])
  flags.clear
  requirements.each_with_index { |key,index| flags[key]=true unless missing==index+1 }
  prior=flags.dup
  raise unless b.route36==false && flags==prior
end
state["badges"].replace(["PLAIN"])
flags.replace(requirements.to_h { |key| [key,true] })
raise unless b.route36==true && b.route36==false && flags["route36_opened"]==true
raise unless q.answers==[[false,false,true],[false,false,true],[false,false,true],
                        [false,false,false],[true,true,true],[false,true,true]]
puts "original route36 guard all four requirements and one-shot intact"
"""
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"r36-guard-contract.rb"
            p.write_text(driver,encoding="utf-8")
            run=subprocess.run([ruby,"--disable-gems",str(p),*map(str,files)],cwd=temp,
                               capture_output=True,check=False,timeout=45)
        self.assertEqual(run.returncode,0,run.stderr.decode(errors="replace"))
        self.assertIn(b"one-shot intact",run.stdout)


class R37EcruteakNativeContract(unittest.TestCase):
    def test_r37_ecruteak_requires_shifted_roundtrip_and_one_shot_native_welcome(self):
        raw=(chr(10).join(["JOHTO_R37_ECRUTEAK_NATIVE_RESULT_V1",T,"800,28,12","13,1,1,1,2,1,1,1,1,1,1,12",
                           "0,0,0,0,0,0,0,0","0,0,0,1,1,1","0,1,0,0,0,1,0,0",
                           "800,27,0,8,801,37,63","801,37,61","1,1,0,1","801,37,63,2,800,27,0",
                           "800,28,12,38,38,0",""])).encode()
        result=ecr.proof(raw,T,[800,801])
        self.assertEqual(result["native_map_factory_border_crossings"],2)
        self.assertEqual(result["native_pbs_offset"],10)
        self.assertEqual(result["ecruteak_arrival_touch_events"],2)
        self.assertTrue(result["ecruteak_through_original_arrival_once"])
        for bad in (raw[:-1],raw.replace(b"0,0,0,0,0,0,0,0",b"0,1,0,0,0,0,0,0"),
                    raw.replace(b"801,37,61",b"801,27,61"),raw.replace(b"1,1,0,1",b"1,1,1,1"),
                    raw.replace(b"800,28,12,38,38,0",b"800,28,12,38,38,1")):
            with self.assertRaises(source.SourceError):
                ecr.proof(bad,T,[800,801])

    def test_r37_ecruteak_only_authored_offset_no_seams_r36_r94_or_seapath(self):
        ids=[800,801]
        self.assertEqual(ecr.regional_pbs(ids)[a.LOCAL_PBS_CONNECTIONS],b"801,South,10,800,North,0"+bytes([10]))
        old=[[40,b"W",0,41,b"E",1]]
        row=[801,b"S",10,800,b"N",0]
        meta={10:object()}
        added={n:RubyObject("GameData::MapMetadata",{"@real_name":spec[2],"@outdoor_map":True})
               for n,spec in zip(ids,ecr.SPEC)}
        ecr.preserve_tables(old,old+[row],meta,{**meta,**added},ids)
        for bad in (old+[[801,b"S",0,800,b"N",10]],old+[row,[801,b"S",0,94,b"N",278]],
                    old+[row,[145,b"N",222,801,b"S",0]],old+[row,[800,b"S",0,116,b"N",0]]):
            with self.assertRaises(source.SourceError):
                ecr.preserve_tables(old,bad,meta,{**meta,**added},ids)

    def test_ecruteak_original_route37_and_town_callbacks_have_true_preconditions_and_one_shot(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Chegada original de Ecruteak requer Ruby")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/ecr.RUBY,root/gate37.ECR_REL)
        for rel,blob in ((gate37.ECR_REL,gate37.ECR_BLOB),(gate37.RUBY,ecr.V24_BLOB)):
            raw=(root/rel).read_bytes().replace(bytes([13,10]),bytes([10]))
            self.assertEqual(hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest(),blob)
        src=(root/ecr.RUBY).read_text()
        for k in ("factory.isPassableFromEdge?(x,-1)","factory.isPassable?(route,x,0)",
                  "$game_player.check_event_trigger_there([0])","O.cross_pbs(scene,a,b,8)",
                  "O.cross_pbs(scene,b,a,2)","interpret(ev)","step_arrival(city,8,true)","step_arrival(city,2,false)"):
            self.assertIn(k,src)
        for k in ("reserve_transfer","transfer_player","moveto(","through=","WildBattle.","flags[TOWN]=","flags[R37]="):
            self.assertNotIn(k,src)
        driver="""
ARGV.each { |f| load f }
q=JohtoR37EcruteakNativeCheck
b=BlueJohtoEcruteak
methods=[:route37,:ecruteak_arrive]
orig=methods.map { |m| b.method(m) }
b.singleton_class.prepend(q::StoryWitness)
raise unless methods.map { |m| b.method(m).super_method }==orig
module BlueJohtoPilot
  def self.regional_state; @state ||= {"progress"=>{}}; end
  def self.progress; regional_state.fetch("progress"); end
end
def _INTL(x); x; end
q.instance_variable_set(:@active,true)
[:gates,:arrivals,:messages].each { |x| q.instance_variable_set("@"+x.to_s,[]) }
flags=b.progress
raise unless b.ecruteak_arrive==false && b.route37==false && flags.empty? && q.messages.empty?
flags["route36_opened"]=true
raise unless b.ecruteak_arrive==false && !flags.key?("ecruteak_visited")
raise unless b.route37==true && b.route37==false && !flags.key?("ecruteak_visited")
raise unless b.ecruteak_arrive==true && b.ecruteak_arrive==false && flags["ecruteak_visited"]
raise unless q.gates==[[false,false,false],[true,true,true],[false,true,true]] &&
             q.arrivals==[[false,false],[false,false],[true,true],[false,true]] && q.messages.size==2
puts "original guarded R37 and one-shot Ecruteak arrival intact"
"""
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"r37-arrival-contract.rb"
            p.write_text(driver,encoding="utf-8")
            run=subprocess.run([ruby,"--disable-gems",str(p),*map(str,files)],cwd=temp,
                               capture_output=True,check=False,timeout=45)
        self.assertEqual(run.returncode,0,run.stderr.decode(errors="replace"))
        self.assertIn(b"one-shot Ecruteak arrival intact",run.stdout)


class BurnedTowerVestibuleContract(unittest.TestCase):
    def test_burned_vestibule_receipt_requires_block_before_city_intro_once_and_no_rival(self):
        raw=chr(10).join(["JOHTO_ECR_BURNED_VESTIBULE_RESULT_V1",T,"800,37,61","40,1,1,1,1,1,1,2,40",
                         "800,25,32,0","800,25,32,801,15,25","801,15,23","1,1,0,1","0,0,0,0",
                         "801,15,26,800,25,33","800,37,61,88,88,0",""]).encode()
        result=burned.proof(raw,T,[800,801])
        self.assertEqual(result["native_player_touch_transfers"],2)
        self.assertTrue(result["native_burned_tower_intro_on_first_touch_only"])
        self.assertFalse(result["rival_or_beasts_triggered"])
        for bad in (raw[:-1],raw.replace(b"800,25,32,0",b"800,25,32,1"),
                    raw.replace(b"1,1,0,1",b"1,1,1,1"),raw.replace(b"0,0,0,0",b"1,0,0,0"),
                    raw.replace(b"801,15,26,800,25,33",b"801,15,25,800,25,32")):
            with self.assertRaises(source.SourceError):
                burned.proof(bad,T,[800,801])

    def test_burned_vestibule_no_regional_pbs_connection_or_b1f_metadata(self):
        ids=[800,801]
        self.assertEqual(set(burned.regional_pbs(ids)),{a.LOCAL_PBS_METADATA})
        old=[[40,b"W",0,41,b"E",1]]
        meta={10:object()}
        new={k:RubyObject("GameData::MapMetadata",{"@real_name":name,"@outdoor_map":out})
             for k,name,out in ((800,burned.SPEC[0][2],True),(801,burned.ROOM,False))}
        burned.preserve_tables(old,old,meta,{**meta,**new},ids)
        for extra in (old+[[800,b"S",10,117,b"N",0]],old+[[801,b"N",0,802,b"S",0]]):
            with self.assertRaises(source.SourceError):
                burned.preserve_tables(old,extra,meta,{**meta,**new},ids)
        with self.assertRaises(source.SourceError):
            burned.preserve_tables(old,old,meta,{**meta,**new,802:new[801]},ids)

    def test_burned_vestibule_original_guard_and_intro_and_absent_backend_in_ruby(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Burned Tower original requer Ruby")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/burned.RUBY,root/gate37.ECR_REL)
        for rel,blob in ((gate37.ECR_REL,gate37.ECR_BLOB),(ecr.RUBY,burned.V25_BLOB)):
            raw=(root/rel).read_bytes().replace(bytes([13,10]),bytes([10]))
            self.assertEqual(hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest(),blob)
        src=(root/burned.RUBY).read_text()
        for k in ("intro_touch(8,room,true)","intro_touch(2,room,false)","interpret_without_transfer(ev)",
                  "O.cross(scene,", "rival=story.tower_rival", "need(!ready && rival==false && beasts==false"):
            self.assertIn(k,src)
        for k in ("reserve_transfer","transfer_player","moveto(","through=","flags[TOWER]=","fog_earned?==true"):
            self.assertNotIn(k,src)
        driver="""
ARGV.each { |f| load f }
q=JohtoEcruteakBurnedVestibuleCheck
b=BlueJohtoEcruteak
intro=b.method(:burned_tower)
rival=b.method(:tower_rival)
b.singleton_class.prepend(q::StoryWitness)
raise unless b.method(:burned_tower).super_method==intro && b.method(:tower_rival)==rival
module BlueJohtoPilot
  def self.regional_state; @state ||= {"progress"=>{}}; end
  def self.progress; regional_state.fetch("progress"); end
end
module BlueRegions
  def self.local_achievements(*); ["PLAIN"]; end
end
class TrainerBattle
  def self.start(*); raise "unreviewed battle must not start"; end
end
def _INTL(x); x; end
q.instance_variable_set(:@active,true)
[:intros,:messages].each { |x| q.instance_variable_set("@"+x.to_s,[]) }
f=b.progress
raise unless eval(q::GUARD)==false && b.burned_tower==false && f.empty?
f["ecruteak_visited"]=true
raise unless eval(q::GUARD)==true && b.burned_tower==true && b.burned_tower==false
raise unless b.trainers_ready? == false && b.tower_rival==false && b.legendary_awakening==false
raise unless q.intros==[[false,false],[true,true],[false,true]] &&
             f=={"ecruteak_visited"=>true,"burned_tower_entered"=>true} &&
             q.messages==["Burned Tower: ha sinais de antigos Pokemon lendarios por aqui.",
                          "O combate do rival ainda nao esta instalado no piloto."]
puts "original tower intro once and absent rival backend safely refused"
"""
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"burned-vestibule-contract.rb"
            p.write_text(driver,encoding="utf-8")
            run=subprocess.run([ruby,"--disable-gems",str(p),*map(str,files)],cwd=temp,
                               capture_output=True,check=False,timeout=45)
        self.assertEqual(run.returncode,0,run.stderr.decode(errors="replace"))
        self.assertIn(b"absent rival backend safely refused",run.stdout)


class BurnedTowerSilverContract(unittest.TestCase):
    def test_burned_rival_receipt_requires_v0_real_ko_all_four_and_no_duplicate(self):
        raw=chr(10).join(["JOHTO_BURNED_RIVAL_RESULT_V1",T,"801,15,23","16,19","801,23,15","0,1,2",
                         "0,0,0,0,1,1,0,1","1,1,0,0,0,0,4",
                         "801,15,26,800,25,33","35,35,1,0,0",""]).encode()
        proof=silver.proof(raw,T,[800,801])
        self.assertEqual(proof["physical_native_battle_version"],0)
        self.assertEqual(proof["native_rival_team_final_hp"],[0,0,0,0])
        self.assertFalse(proof["beasts_awakened"])
        for bad in (raw[:-1],raw.replace(b"0,1,2",b"0,1,1"),
                    raw.replace(b"1,1,0,0,0,0,4",b"1,1,0,0,1,0,4"),
                    raw.replace(b"35,35,1,0,0",b"35,35,2,0,1")):
            with self.assertRaises(source.SourceError):
                silver.proof(bad,T,[800,801])

    def test_burned_rival_compiler_prepares_three_exact_version_keys_before_readiness(self):
        self.assertEqual(silver.TEAM_INDEXES,(267,270,263))
        self.assertEqual([t[-1][0] for t in silver.TEAMS],["QUILAVA","CROCONAW","BAYLEEF"])
        pbs=silver.pbs().decode()
        for i,end in enumerate(("QUILAVA","CROCONAW","BAYLEEF")):
            lines=pbs.split(f"[{silver.TYPE},Rival,{i}]"+chr(10),1)[1].split("[",1)[0]
            self.assertIn(f"Pokemon = {end},22",lines)
            self.assertEqual(lines.count("Pokemon = "),4)
            self.assertEqual(lines.count("Moves = "),4)
            self.assertNotIn("AbilityIndex",lines)
        plan=silver.compile_stage()
        self.assertLess(plan.index('local_types.keys'),plan.index('trainers.keys'))
        self.assertLess(plan.index('tr.pokemon.map'),plan.index('File.binwrite("'+silver.READY+'"'))
        self.assertIn("Marshal.dump(val)==Marshal.dump(compiled.fetch(key))",plan)

    def test_burned_rival_same_original_callback_no_forged_battle_or_beasts(self):
        ruby=os.environ.get("BLUE_QA_RUBY") or shutil.which("ruby")
        if not ruby:
            self.skipTest("Rival de Burned Tower requer Ruby")
        root=a.ci.ROOT
        files=(root/"qa/unified_campaign/JohtoOpeningNativeCheck.rb",root/silver.RUBY,root/gate37.ECR_REL)
        raw=(root/silver.RUBY).read_bytes().replace(bytes([13,10]),bytes([10]))
        self.assertLessEqual(len(raw.replace(bytes([10]),bytes([13,10]))),12_000)
        for k in (b".check_event_trigger_there([0])",b"O.cross(scene,",b"tr.version",b"p.hp==p.totalhp",
                  b"@battle.decision",b"$stats.trainer_battles_won==wins+1"):
            self.assertIn(k,raw)
        for k in (b"transfer_player",b"moveto(",b"@battle.decision=",b"flags[WIN]=",b"story.legendary_awakening"):
            self.assertNotIn(k,raw)
        driver="""
ARGV.each { |f| load f }
q=JohtoBurnedRivalNativeCheck
b=BlueJohtoEcruteak
original=b.method(:tower_rival)
b.singleton_class.prepend(q::StoryWitness)
raise unless b.method(:tower_rival).super_method==original
module BlueJohtoPilot
  def self.regional_state; @state ||= {"progress"=>{},"badges"=>[]}; end
  def self.progress; regional_state.fetch("progress"); end
  def self.starter; progress["starter"]; end
  def self.rival_version; 0; end
end
module BlueRegions
  def self.local_achievements(state,_); state.fetch("badges"); end
end
class TrainerBattle
  def self.start(*); raise "backend must refuse before actual battle"; end
end
def _INTL(x); x; end
q.instance_variable_set(:@active,true)
[:results,:messages].each { |x| q.instance_variable_set("@"+x.to_s,[]) }
f=b.progress
raise unless b.tower_rival==false && f.empty?
f["burned_tower_entered"]=true
f["starter"]="CHIKORITA"
File.binwrite(b::READY_FILE,b::READY_VALUE)
raise unless b.tower_rival==false && q.messages.empty?
BlueJohtoPilot.regional_state["badges"] << "PLAIN"
f.delete("starter")
raise unless b.tower_rival==false && q.messages==["O combate do rival ainda nao esta instalado no piloto."]
raise unless q.results==[[false,false]]*3 && !f.key?("burned_tower_rival_defeated") &&
             !f.key?("burned_tower_beasts_awakened")
puts "actual rival guard refuses before native prerequisites"
"""
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"burned-rival-contract.rb"
            (p.parent/"Data").mkdir()
            p.write_text(driver,encoding="utf-8")
            run=subprocess.run([ruby,"--disable-gems",str(p),*map(str,files)],cwd=temp,
                               capture_output=True,check=False,timeout=45)
        self.assertEqual(run.returncode,0,run.stderr.decode(errors="replace"))
        self.assertIn(b"actual rival guard refuses",run.stdout)


if __name__=="__main__":
    unittest.main()
