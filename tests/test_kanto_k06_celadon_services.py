from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/regions"))
from audit_k06_celadon_services import script_groups, typed_services, vending_controls
from build_k06_celadon_services import CANDIDATES, FLOORS, allocate, check_approach_stamp, commands_for, copy_celadon_fixture, ensure_tea_item, SAVE


class CeladonSourceReceiptsTest(unittest.TestCase):
    def test_multiline_stock_has_no_script_or_dialogue_in_receipt(self):
        commands=[{"code":355,"parameters":["pbPokemonMart(["]},
                  {"code":655,"parameters":[":POTION, :REPEL,"]},
                  {"code":655,"parameters":["], 'DONOR DIALOGUE')"]},
                  {"code":101,"parameters":["DONOR TEXT"]}]
        groups=list(script_groups(commands))
        self.assertEqual(len(groups),1)
        self.assertEqual(typed_services(groups[0]),{
            "shops":[{"literal":True,"items":["POTION","REPEL"]}],
            "rewards":[],"item_arguments":[],"interaction_calls":[]})

    def test_dynamic_shop_is_marked_for_review_and_rewards_are_symbols(self):
        row=typed_services("pbPokemonMart([:POTION, eval('unreviewed')]); pbReceiveItem(:COINCASE)")
        self.assertEqual(row["shops"],[{"literal":False,"items":[]}])
        self.assertEqual(row["rewards"],[{"operation":"pbReceiveItem","item_or_species":"COINCASE"}])


    def test_item_operands_are_typed(self):
        typed = typed_services("$bag.remove(:FRESHWATER, 1); pbAddPokemon(:EEVEE, 25)")
        self.assertEqual(typed["item_arguments"], [
            {"operation": "remove", "item_or_species": "FRESHWATER", "quantity": 1},
            {"operation": "pbAddPokemon", "item_or_species": "EEVEE", "quantity": 25},
        ])

    def test_candidate_ids_reject_even_an_orphan_map_file(self):
        before = dict(zip(range(178), range(300, 478), strict=True))
        # Invented donor keys must not overlap the exact four candidate keys.
        before = {sid+300: mid for sid, mid in before.items()}
        registry = dict.fromkeys(before.values())
        after = allocate(registry, registry, before)
        self.assertEqual(after, {**before, **CANDIDATES})
        with self.assertRaises(ValueError):
            allocate(registry, {**registry,276: None}, before)
        with self.assertRaises(ValueError):
            allocate({**registry,277: None}, registry, before)

    def test_elevator_exits_are_native_and_cannot_reach_roof(self):
        mapping = {sid: sid + 250 for sid in FLOORS}
        rows = [{"source": 123, "destination": sid, "xy": [6, 2], "direction": 0}
                for sid in FLOORS]
        commands = [op.attrs for op in commands_for(rows, mapping)]
        self.assertEqual([c["@code"] for c in commands], [111, 201, 412]*5)
        self.assertEqual([c["@parameters"] for c in commands if c["@code"] == 201],
                         [[0,mapping[sid],6,2,0,0] for sid in FLOORS])
        rows[-1]["destination"] = 122
        with self.assertRaises(ValueError):
            commands_for(rows, mapping)

    def test_copies_only_the_exact_synthetic_save(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            baseline, copy = root/"before", root/"copy"
            sentinel = baseline/SAVE
            sentinel.parent.mkdir(parents=True)
            (sentinel.parent/"arbitrary.rxdata").write_bytes(b"never copy this")
            sentinel.write_bytes(b"unexpected marker")
            with self.assertRaises(ValueError):
                copy_celadon_fixture(baseline, copy)
            self.assertFalse(copy.exists())
            sentinel.write_bytes(b"test save marker; not actual game data")
            copy_celadon_fixture(baseline, copy)
            self.assertEqual((copy/SAVE).read_bytes(), sentinel.read_bytes())
            self.assertEqual(list((copy/SAVE).parent.iterdir()), [copy/SAVE])

    def test_windows_overlay_copies_runtime_inputs_without_the_inactive_mod_backup(self):
        with TemporaryDirectory() as folder:
            baseline, target = Path(folder)/"installed", Path(folder)/"overlay"
            expected = {
                "Data/Map604.rxdata": b"unrelated protected map",
                "PBS/map_connections_kanto.txt": b"connections",
                "Graphics/Tilesets/FRLG_Preview_Example.png": b"tileset",
                "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb": b"plugin",
                "Game.ini": b"configuration",
                "mkxp.json": b"{}",
            }
            files = expected | {
                "[0] Mods (Use if you are RetroNC and want Vanilla Gen 9)/Basic Vanilla Gen 9 Patch/"
                "[0] Unmodded PBS Backup/PBS/Gen 9 backup/Gen 9 Content (Standalone)/readme.txt": b"inactive",
                "File A.rxdata": b"synthetic save kept in its source folder",
                "Game.exe": b"not launched by the Windows overlay",
            }
            for relative, raw in files.items():
                path = baseline/relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            copy_celadon_fixture(baseline, target, synthetic=False)
            actual = {path.relative_to(target).as_posix(): path.read_bytes()
                      for path in target.rglob("*") if path.is_file()}
            self.assertEqual(actual, expected)
            self.assertEqual((baseline/"File A.rxdata").read_bytes(), files["File A.rxdata"])

    def test_vending_records_pure_numeric_money_operands(self):
        out = vending_controls({"commands":[
            {"code":111,"parameters":[7,200,0],"indent":2},
            {"code":125,"parameters":[1,0,200],"indent":3},
            {"code":125,"parameters":[1,1,9],"indent":3},
        ]}, ["$player.money -= 300; unrelated()"])
        self.assertEqual(out, [
            {"operation":"native_gold_condition","operand":200,"at_least":True,"indent":2},
            {"operation":"native_gold_change","operand":200,"increase":False,"indent":3},
            {"operation":"typed_money_operand","operator":"-=","amount":300},
        ])

    def test_mansion_tea_authored_only_when_missing_and_proven(self):
        witness = {"services":[{"source":128,"event":1,"page":1,"at":[2,9],"conditions":{},
                                 "trigger":0,"rewards":[{"operation":"pbReceiveItem","item_or_species":"TEA"}]}]}
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"PBS").mkdir()
            base = root/"PBS/items.txt"
            base.write_text("[BICYCLE]\nFlags = KeyItem\nPocket = 8\n", encoding="utf8")
            with self.assertRaises(ValueError):
                ensure_tea_item(root, {"services":[]})
            out = root/"PBS/items_kanto.txt"
            self.assertFalse(out.exists())
            self.assertTrue(ensure_tea_item(root, witness))
            self.assertFalse(ensure_tea_item(root, witness))
            self.assertIn("Pocket = 8", out.read_text("utf8"))
            self.assertEqual(out.read_text("utf8").count("[TEA]"), 1)
            self.assertNotIn("[TEA]", base.read_text("utf8"))

    def test_released_android_approach_stage_is_in_source_receipt(self):
        source = {"source_update":{"stage":"K06_APPROACH"}}
        check_approach_stamp({}, android_base=source)
        check_approach_stamp({"content_stage":"K06_APPROACH"})
        with self.assertRaises(ValueError):
            check_approach_stamp({})
        with self.assertRaises(ValueError):
            check_approach_stamp({}, android_base={"source_update":None})
        with self.assertRaises(ValueError):
            check_approach_stamp({"content_stage":"OTHER"}, android_base=source)

    def test_map_marshal_reencoding_keeps_strict_native_fields(self):
        from k06_windows_services import semantic_map_fields, verify_celadon_map
        from pilot import EVENT_CLASSES, RubyObject, command, write_map
        from hashlib import sha256

        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root/"Map277.rxdata"
            events = {1: RubyObject("RPG::Event", {"@x":4, "@y":10,
                      "@list":[command(201,0,379,49,35,0,0)]})}
            fields = {"@width":20, "@height":15, "@events":events}
            write_map(path,RubyObject("RPG::Map",fields),EVENT_CLASSES)
            old = sha256(path.read_bytes()).hexdigest()
            semantic = semantic_map_fields(path)
            write_map(path,RubyObject("RPG::Map",dict(reversed(list(fields.items())))),EVENT_CLASSES)
            self.assertNotEqual(sha256(path.read_bytes()).hexdigest(),old)
            verify_celadon_map(root,path.name,old,semantic)
            events[1].attrs["@x"] = 5
            write_map(path,RubyObject("RPG::Map",fields),EVENT_CLASSES)
            with self.assertRaisesRegex(ValueError,"event:1"):
                verify_celadon_map(root,path.name,old,semantic)

    def test_compiler_door_wrapper_is_equivalent_only_at_exact_opcode_contract(self):
        import copy
        import struct
        from hashlib import sha256
        from k06_windows_services import semantic_map_fields, verify_celadon_map
        from pilot import EVENT_CLASSES, RubyObject, command, write_map
        from server.ruby_marshal import RubyData

        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root/"Map276.rxdata"
            destination = [0,341,37,35,0]
            page = RubyObject("RPG::Event::Page",{
                "@trigger":1,"@list":[command(201,*destination,0),command(0)]})
            event = RubyObject("RPG::Event",{"@x":3,"@y":4,"@pages":[page]})
            native = RubyObject("RPG::Map",{"@events":{1:event},"@width":12,"@height":8})
            write_map(path,native,EVENT_CLASSES)
            raw = sha256(path.read_bytes()).hexdigest()
            fields = semantic_map_fields(path)
            wrapped = [
                command(250,RubyObject("RPG::AudioFile",
                        {"@name":b"Exit Door","@volume":80,"@pitch":100})),
                command(223,RubyData("Tone",struct.pack("<4d",-255,-255,-255,0)),6),
                command(106,8),command(201,*destination,1),
                command(223,RubyData("Tone",struct.pack("<4d",0,0,0,0)),6),command(0),
            ]
            page.attrs["@list"] = wrapped
            write_map(path,native,EVENT_CLASSES)
            verify_celadon_map(root,path.name,raw,fields)
            for op, operand, bad in ((3,1,340),(3,2,38),(3,4,2),(3,5,0),(2,0,9),
                                     (4,1,66),(1,0,RubyData("Tone",b"\0"*32)),
                                     (0,0,RubyObject("RPG::AudioFile",{"@name":b"Other"}))):
                with self.subTest(op=op,operand=operand):
                    page.attrs["@list"] = copy.deepcopy(wrapped)
                    page.attrs["@list"][op].attrs["@parameters"][operand] = bad
                    write_map(path,native,EVENT_CLASSES)
                    with self.assertRaisesRegex(ValueError,"event:1"):
                        verify_celadon_map(root,path.name,raw,fields)
            page.attrs["@list"] = wrapped[:4]+[command(355,b"changed_script")]+wrapped[4:]
            write_map(path,native,EVENT_CLASSES)
            with self.assertRaisesRegex(ValueError,"event:1"):
                verify_celadon_map(root,path.name,raw,fields)

    def test_preexisting_celadon_doors_accept_compiler_fade_only_for_explicit_event(self):
        from k06_windows_services import semantic_map_fields
        from pilot import EVENT_CLASSES, RubyObject, command, write_map

        with TemporaryDirectory() as directory:
            path = Path(directory).resolve()/"Map341.rxdata"
            page = RubyObject("RPG::Event::Page",{"@list":[command(201,0,349,6,18,8,1),command(0)]})
            event = RubyObject("RPG::Event",{"@x":11,"@y":35,"@pages":[page]})
            write_map(path,RubyObject("RPG::Map",{"@events":{3:event,4:event}}),EVENT_CLASSES)
            original = semantic_map_fields(path,legacy_fade_events=(3,20))["@events"]
            page.attrs["@list"][0].attrs["@parameters"][-1] = 0
            write_map(path,RubyObject("RPG::Map",{"@events":{3:event,4:event}}),EVENT_CLASSES)
            updated = semantic_map_fields(path,legacy_fade_events=(3,20))["@events"]
            self.assertEqual(original["3"],updated["3"])
            self.assertNotEqual(original["4"],updated["4"])
            page.attrs["@list"][0].attrs["@parameters"][2] = 8
            write_map(path,RubyObject("RPG::Map",{"@events":{3:event,4:event}}),EVENT_CLASSES)
            self.assertNotEqual(original["3"],semantic_map_fields(path,legacy_fade_events=(3,20))["@events"]["3"])


class ExistingRuntimeUpgradeTest(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch
        from hashlib import sha256
        import json
        import k06_windows_services as svc
        self.svc = svc
        self.old_module = b"# old pilot\nmodule BlueKantoPilot\nend\n"
        self.new_module = b"# current pilot\nmodule BlueKantoPilot\n  def self.require_ticket; true; end\nend\n"
        self.field = b"# addon\nmodule BlueKantoPilot\nend\n"
        self.addons = b"\n" + self.field.replace(b"\n", b"\r\n") + b"\nmodule BlueKantoCeladonServices\nend"
        self.old = self.old_module + self.addons
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.game = self.project/"game"
        for name, body in {
            "scripts/regions/KantoPilot.rb": self.new_module,
            "scripts/regions/KantoK04Field.rb": self.field,
            "game/"+svc.RUNTIME: self.old,
            "game/"+svc.PLUGIN_CACHE: b"old compiled plugin",
            "game/Data/Map064.rxdata": b"opaque map",
            "game/Save Data/Game.rxdata": b"synthetic save",
            "game/"+svc.RECEIPT: b"celadon map receipt",
            "game/"+svc.INSTALL: json.dumps({"content_stage":svc.STAGE,
                 "installed_sha256":{svc.RUNTIME:sha256(self.old).hexdigest()}}).encode(),
        }.items():
            path = self.project/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        self.before = (self.game/svc.INSTALL).read_bytes()

        def verify(path, proof):
            if sha256((path/svc.RUNTIME).read_bytes()).hexdigest() != proof["installed_sha256"][svc.RUNTIME]:
                raise ValueError("runtime checksum mismatch")
        self.verify = self.enterContext(patch.object(svc, "verify_services", side_effect=verify))
        self.enterContext(patch.object(svc, "ROOT", self.project))
        self.enterContext(patch.object(svc, "activation_enabled", return_value=True))
        self.enterContext(patch.object(svc, "managed_world_assembly", return_value=True))
        self.enterContext(patch.object(svc, "recorded_hashes", side_effect=lambda proof: proof["installed_sha256"]))

    def test_existing_install_changes_only_base_and_requests_real_recompile(self):
        svc = self.svc
        self.assertTrue(svc.install(self.game))
        self.assertEqual((self.game/svc.RUNTIME).read_bytes(), self.new_module+self.addons)
        self.assertFalse((self.game/svc.PLUGIN_CACHE).exists())
        self.assertEqual((self.game/svc.COMPILE).read_bytes(), b"compile")
        after = (self.game/svc.INSTALL).read_bytes()
        self.assertNotEqual(after, self.before)
        self.assertEqual((self.game/svc.RECEIPT).read_bytes(), b"celadon map receipt")
        self.assertEqual((self.game/"Data/Map064.rxdata").read_bytes(), b"opaque map")
        self.assertEqual((self.game/"Save Data/Game.rxdata").read_bytes(), b"synthetic save")
        self.assertFalse(svc.install(self.game))
        self.assertEqual((self.game/svc.INSTALL).read_bytes(), after)

    def test_verification_failure_rolls_back_runtime_cache_and_receipt(self):
        svc = self.svc
        original = self.verify.side_effect

        def fail_after_write(path, proof):
            original(path, proof)
            if (path/svc.RUNTIME).read_bytes() != self.old:
                raise OSError("injected verification failure")

        self.verify.side_effect = fail_after_write
        with self.assertRaisesRegex(OSError, "injected"):
            svc.install(self.game)
        self.assertEqual((self.game/svc.RUNTIME).read_bytes(), self.old)
        self.assertEqual((self.game/svc.INSTALL).read_bytes(), self.before)
        self.assertEqual((self.game/svc.PLUGIN_CACHE).read_bytes(), b"old compiled plugin")
        self.assertFalse((self.game/svc.COMPILE).exists())
        self.assertFalse((self.game/svc.journal.RECOVERY_FILE).exists())

    def test_edited_runtime_is_not_overwritten(self):
        svc = self.svc
        (self.game/svc.RUNTIME).write_bytes(self.old + b"local edit")
        with self.assertRaisesRegex(ValueError, "checksum"):
            svc.install(self.game)
        self.assertEqual((self.game/svc.INSTALL).read_bytes(), self.before)
        self.assertEqual((self.game/svc.RUNTIME).read_bytes(), self.old + b"local edit")
