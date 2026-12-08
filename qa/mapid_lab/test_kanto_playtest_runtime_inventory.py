"""Hosted-only fixture coverage for the inactive Windows cache/readiness gate."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import subprocess
import json
import zlib

from qa.mapid_lab import kanto_playtest_runtime_inventory as gate
from scripts.regions.stage import serialize

ROOT = Path(__file__).resolve().parents[2]


class KantoRuntimeReadiness(unittest.TestCase):
    def setUp(self):
        space = TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.game = Path(space.name)
        self.plugin = {}
        for name in gate.PRESENTATION_FILES:
            rel = "scripts/battle_polish/" + name
            self.install(gate.PRESENTATION, gate.PRESENTATION_DIR, name, (ROOT/rel).read_bytes())
        self.install(gate.PRESENTATION, gate.PRESENTATION_DIR, gate.START, gate.rendered_start(ROOT))
        self.install(gate.MUSIC, gate.MUSIC_DIR, "BlueMusic.rb",
                     (ROOT/"scripts/music/BlueMusic.rb").read_bytes())
        base = (ROOT/"scripts/regions/KantoPilot.rb").read_bytes()
        field = (ROOT/"scripts/regions/KantoK04Field.rb").read_bytes()
        self.install(gate.PILOT, gate.PILOT_DIR, "KantoPilot.rb", base+b"\n"+field.strip()+b"\n")
        self.items = {name:dict(pocket=9,field_use=kind,move=move,consumable=consumable)
                      for name,kind,move,consumable in (("HMFLASH",4,"FLASH",False),
                          ("HM05",4,"WATERFALL",False),("TM70",5,"FLASH",True))}
        self.write_items()
        self.put("Data/species.dat",self.ruby_marshal("Species",{
            "VOLTORB":{"moves":[],"tutor_moves":["FLASH"],"egg_moves":[]},
        }))
        # The in-scope proof must never enumerate or open a save directory.
        self.save = self.put("saves/Game.rxdata",b"sealed disposable save sentinel")
        self.cache()

    def put(self,relative,raw):
        path = self.game/relative
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
        return path

    def install(self,owner,directory,name,raw):
        self.put(f"Plugins/{directory}/{name}", raw)
        self.plugin.setdefault(owner,{})[name] = raw

    def ruby_marshal(self, kind, rows):
        # Ruby emits real symbol keys and values, as the compiler does.
        script = r"""
module GameData
  class Item; end
  class Species; end
end
klass = GameData.const_get(ARGV.fetch(0))
rows = JSON.parse(STDIN.read).to_h do |id, fields|
  obj = klass.new
  fields.each do |field, value|
    value = value.to_sym if field == "move"
    value = value.map(&:to_sym) if ["tutor_moves", "egg_moves"].include?(field)
    obj.instance_variable_set("@" + field, value)
  end
  [id.to_sym, obj]
end
STDOUT.binmode
STDOUT.write(Marshal.dump(rows))
"""
        return subprocess.run(["ruby","-rjson","-e",script,kind],
                              input=json.dumps(rows).encode("ascii"),capture_output=True,
                              timeout=10,check=True).stdout

    def write_items(self):
        self.put("Data/items.dat",self.ruby_marshal("Item",self.items))

    def cache(self, *, changed=None, tail=False, duplicate=False):
        rows = []
        for owner,sources in self.plugin.items():
            pairs = []
            for name,source in sources.items():
                value = gate.eol(source)
                if name==changed:
                    value += b"\n# stale fixture\n"
                payload = zlib.compress(value)
                if tail and name=="BlueMusic.rb":
                    payload += zlib.compress(b"different Ruby after stream")
                pairs.append([name.encode("ascii"),payload])
                if duplicate and name=="Economy.rb":
                    pairs.append(pairs[-1])
            rows.append([owner.encode("ascii"),{},pairs])
        self.put("Data/PluginScripts.rxdata",serialize(rows))

    def test_sources_and_cache_match_without_playability_claim(self):
        proof = gate.verify(self.game,ROOT)
        self.assertEqual((proof["count"],proof["flash_pocket"]),(6,9))
        self.assertFalse(proof["native_gameplay_tested"] or proof["timing_measured"] or proof["release"])
        self.assertEqual(self.save.read_bytes(),b"sealed disposable save sentinel")

    def test_a_stale_addition_in_each_of_the_three_fix_families_is_rejected(self):
        for name in ("Economy.rb","RegionTravel.rb","RegionalPolicy.rb","KantoPilot.rb","BlueMusic.rb"):
            with self.subTest(name=name):
                self.cache(changed=name)
                with self.assertRaisesRegex(ValueError,"stale compiled Kanto plugin"):
                    gate.verify(self.game,ROOT)

    def test_source_can_not_be_replaced_even_if_cache_agrees(self):
        n = "Economy.rb"
        old = self.plugin[gate.PRESENTATION][n]
        self.install(gate.PRESENTATION,gate.PRESENTATION_DIR,n,old+b"\n# not pinned\n")
        self.cache()
        with self.assertRaisesRegex(ValueError,"wrong staged Kanto plugin"):
            gate.verify(self.game,ROOT)

    def test_missing_final_regional_start_append_is_refused(self):
        script = self.plugin[gate.PRESENTATION][gate.START]
        # The final recipe appends the full regional starter runtime after
        # the rendered 182-map gate. Removing only its activation may also
        # leave a syntactically sound but wrong older copy.
        self.assertIn(b"BlueMapIDLabRegionalStart.enable!", script)
        older = script.rsplit(b"BlueMapIDLabRegionalStart.enable!",1)[0]
        self.assertNotEqual(older,script)
        self.install(gate.PRESENTATION,gate.PRESENTATION_DIR,gate.START,older)
        self.cache()
        with self.assertRaisesRegex(ValueError,"wrong staged Kanto plugin: RegionStart"):
            gate.verify(self.game,ROOT)

    def test_compiled_flash_must_not_steal_waterfall_and_remains_reusable(self):
        for key,attr,value in (("HMFLASH","consumable",True),("HMFLASH","pocket",1),
                                ("HM05","move","FLASH")):
            with self.subTest(key=key,attr=attr):
                old = self.items[key][attr]
                self.items[key][attr] = value
                self.write_items()
                with self.assertRaisesRegex(ValueError,"compiled"):
                    gate.verify(self.game,ROOT)
                self.items[key][attr] = old
        self.write_items()
        self.assertEqual(gate.verify(self.game,ROOT)["flash_pocket"],9)

    def test_duplicate_and_zlib_trailing_stream_fail_closed(self):
        for opts,pattern in (({"duplicate":True},"duplicate compiled script"),
                             ({"tail":True},"invalid compressed Kanto plugin boundary")):
            self.cache(**opts)
            with self.assertRaisesRegex(ValueError,pattern):
                gate.verify(self.game,ROOT)
