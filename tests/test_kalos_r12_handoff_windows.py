from collections import Counter
import os
from pathlib import Path
import shutil,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'qa'/name) for name in ('kalos_r12_handoff_windows','kalos_r10_windows','kalos_fossil_windows')]
import r12_handoff_case as c

class WindowsR12Handoff(unittest.TestCase):
    def test_exact_policy_scope_and_door_contract(self):
        policy=ROOT/'scripts/battle_polish/RegionalPolicy.rb'
        self.assertEqual(c.w.git_blob(policy.read_bytes()),'152c52cbe6200b75e36decb7a95f1d810a98897f')
        layout=c.w.opening_layouts(tower_mega_mode=True)
        self.assertEqual(layout[c.TOWN]['links'][c.ROUTE],{'event':5,'trigger':[36,13],'standing':[35,13]})
        ruby=(ROOT/'qa/kalos_r12_handoff_windows/check_r12_handoff.rb').read_bytes()
        self.assertIn(b'module KalosR12HandoffWindowsProof',ruby)
        self.assertNotIn(b'KalosKalosR12HandoffWindows',ruby+c.HOOK.encode())
        self.assertIn(c.PROOF.encode(),ruby)
        self.assertIn(b'BlueRegionalPolicy.field_result(:SURF)==:native',ruby)
        self.assertNotIn(b'BlueRegionalPolicy.install',ruby)
        self.assertNotIn(b'flags[hm_key]=',ruby.replace(b'flags[hm_key]==',b''))

    @unittest.skipUnless(os.getenv('KALOS_EXACT_WINDOWS_AUTHOR') and os.getenv('KALOS_EXACT_WINDOWS_STOCK'),'optional pinned local native asset data')
    def test_full_original_map_composition_keeps_real_water_and_gate(self):
        author=Path(os.environ['KALOS_EXACT_WINDOWS_AUTHOR']); stock=Path(os.environ['KALOS_EXACT_WINDOWS_STOCK'])
        ix=c.loads(c.read(stock,'Data/MapInfos.rxdata'))
        ids=c.aliases(ix,[p.name for p in (stock/'Data').iterdir()],c.compiled_map_refs(stock))
        sheets,graphics,tiles=c.r.outside_palette(author,c.loads(c.read(stock,'Data/Tilesets.rxdata')))
        maps,rows=c.geometry(author,sheets,graphics,tiles,ids)
        self.assertEqual(len(maps),2)
        self.assertEqual(Counter(row[0] for row in rows),{'W':56,'N':1,'D':1,'M':1,'H':1,'R':1,'P':1})
        town=c.loads(maps[f'Map{ids[c.TOWN]:03d}.rxdata']).attrs['@events']
        self.assertEqual(set(town),{5,1701})
        gate=town[5].attrs['@pages'][0].attrs['@list']
        self.assertTrue(any(b'BlueKalosRoute12Surf.route_open?(true)' in e.attrs['@parameters'] for e in gate))
        self.assertEqual({x[1] for x in rows},{ids[c.TOWN]})

    def test_existing_valid_native_HM_is_recorded_without_duplicate(self):
        ruby=os.getenv('KALOS_RUBY_BIN') or shutil.which('ruby')
        if not ruby: self.skipTest('Ruby unavailable')
        policy=(ROOT/'scripts/battle_polish/RegionalPolicy.rb').read_text(encoding='utf-8')
        route=(ROOT/'scripts/regions/KalosRoute12Surf.rb').read_text(encoding='utf-8')
        outcome=subprocess.run([ruby,'--disable-gems','-'],input='\n'.join((policy,route,OWNED)),text=True,encoding='utf-8',capture_output=True,check=False)
        self.assertEqual(outcome.returncode,0,outcome.stdout+outcome.stderr)

OWNED=r'''
def _INTL(text,*); text; end
TownEvent=Struct.new(:id,:name,:map_id,:x,:y)
GameMap=Struct.new(:map_id,:events)
class AdjActor
  def pbFacingEvent(*); $game_map.events[1701]; end
end
class StartingBag
  def has?(id); id==:HM03; end
  def quantity(id); has?(id) ? 1 : 0; end
end
module GameData
  class Item
    Entry=Struct.new(:id,:move) do
      def is_HM?; true; end
    end
    def self.try_get(id); id==:HM03 ? Entry.new(:HM03,:SURF) : nil; end
    def self.exists?(id); !try_get(id).nil?; end
  end
  class Move
    def self.try_get(id); id==:SURF; end
  end
end
module BlueKalosReflection
  def self.flags; @state||={"shalour_korrina_won"=>true}; end
end
module BlueKalosOpening
  def self.regional_state; {}; end
end
module BlueRegions
  def self.known?(r); r=="KALOS"; end
  def self.local_achievements(_state,_r); ["RUMBLE"]; end
end
module BlueKalosTowerMega
  def self.ready?; true; end
  def self.tutorial_complete?; true; end
end
event=TownEvent.new(1701,"KALOS_R12_RIVAL_SURF",54,32,12)
$game_map=GameMap.new(54,{1701=>event})
$game_player=AdjActor.new
$player=Object.new
$PokemonGlobal=Object.new
$bag=StartingBag.new
surf=BlueKalosRoute12Surf
def surf.ready?; true; end
def surf.pbMessage(*); end
def surf.pbReceiveItem(*); raise "attempted duplicate real HM"; end
raise "expected standalone policy" unless BlueRegionalPolicy.state.nil? && BlueRegionalPolicy.field_result(:SURF)==:native
2.times do
  raise "failed to record valid existing HM" unless surf.give_hm(true) &&
    surf.flags[surf::HM_KEY]=="HM03" && $bag.quantity(:HM03)==1
  raise "wrong Route12 opening without integration" if surf.route_open?(true)
end
'''
