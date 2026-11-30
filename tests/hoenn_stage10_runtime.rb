# Stage09 Ruby scenario simulation. No Game.exe, donor ZIP or real saves.
class H9Global;attr_accessor :blue_regions;end
H9Pokemon = Struct.new(:species) do
  def able?; true; end
end
class H9Player
  attr_accessor :party,:gender
  attr_reader :heals
  def initialize;@party=[H9Pokemon.new(:TREECKO),H9Pokemon.new(:RALTS)];@gender=0;@heals=0;end
  def heal_party;@heals+=1;end
end
class H9Bag
  attr_accessor :can_add
  attr_reader :items
  def initialize;@items=Hash.new(0);@can_add=true;end
  def has?(key);@items[key]>0;end
  def add(key,n=1);return false unless @can_add;@items[key]+=n;true;end
  def remove(key,n=1);return false if @items[key]<n;@items[key]-=n;true;end
end
module GameData
  module Item
    Row=Struct.new(:move)
    @data={MAGMAEMBLEM:nil,TM04: :CALMMIND,HM08: :DIVE,SUPERROD:nil,
           TM028: :BULLDOZE, TM055: :DIG}
    def self.exists?(id);@data.key?(id);end
    def self.get(id);Row.new(@data.fetch(id));end
  end
end
module BlueRegions
  def self.local_achievements(state,area)
    state.fetch("achievements",{}).fetch(area,[])
  end
  def self.neighbors(region)
    return ["JOHTO","SINNOH"] if region=="HOENN"
    []
  end
  def self.unlocked(state)
    ([state["initial"]] + state.fetch("leagues",[]).flat_map{|region| neighbors(region)}).uniq
  end
  def self.complete_league(state,region)
    return false unless region=="HOENN" && state["current"]==region &&
                        state["leagues"].is_a?(Array) &&
                        unlocked(state).include?(region) &&
                        !state["leagues"].include?(region)
    state["leagues"] << region
    true
  end
  def self.award(state,area,badge)
    return false unless area=="HOENN"&&%w[MIND RAIN].include?(badge)&&
                        state["initial"]=="HOENN"&&state["current"]=="HOENN"
    list=(state["achievements"]["HOENN"]||=[])
    return false if list.include?(badge)
    list<<badge
    true
  end
end
module BlueRegionStart;def self.select_and_prepare;false;end;end
module EventHandlers;def self.add(*args);true;end;end
module TrainerBattle
  @calls=[]
  class << self
    attr_accessor :result
    attr_reader :calls
    def start(*args);@calls<<args;@result!=false;end
  end
end
class H9Map
  attr_accessor :map_id,:need_refresh
  attr_reader :events
  def initialize;@map_id=780;@events={};end
end
class H9Avatar
  attr_accessor :x,:y,:direction
  def initialize;@x,@y,@direction=16,19,2;end
  def moveto(x,y);@x,@y=x,y;end
end
module BlueRegionTravel
  @calls=[]
  class << self
    attr_accessor :failure
    attr_reader :calls
    def move_to(point)
      raise "transferencia simulada falhou" if @failure
      @calls<<point
      $game_map.map_id=point[0]
      $game_player.moveto(point[1],point[2])
      $game_player.direction=point[3]
      true
    end
  end
end
$messages=[]
$rules=[]
$allow_double=true
def _INTL(s,*args)
  args.each_with_index{|a,i|s=s.gsub("{#{i+1}}",a.to_s)}
  s
end
def pbMessage(s,*args);$messages<<s;0;end
def pbConfirmMessage(s);$messages<<s;true;end
def pbFadeOutIn;yield;end
def setBattleRule(s);$rules<<s;end
def pbCanDoubleBattle?;$allow_double;end
def assert9(ok,msg);raise "[HOENN_STAGE9] #{msg}" unless ok;end

require File.expand_path(ARGV.fetch(0))
BlueHoennPilot.define_singleton_method(:metadata) do
  [[708,25,6],Hash[(1..322).map{|src|[src,src+600]}]]
end
$PokemonGlobal=H9Global.new
$PokemonGlobal.blue_regions={"current"=>"DECADES"}
$player=H9Player.new
$bag=H9Bag.new
$game_map=H9Map.new
$game_player=H9Avatar.new
$game_self_switches={}
$scene=Object.new

# The native Windows probe covers the presentation. This fixture checks story states.
%i[show_kyogre_awakening show_sootopolis_crisis show_rayquaza_departure show_sootopolis_resolution].each do |scene|
  BlueHoennPilot.define_singleton_method(scene) { $messages << scene }
end


# Stage10 story acceptance is simulated only; no Game.exe or source assets.
$PokemonGlobal.blue_regions={
  "version"=>1,"initial"=>"HOENN","current"=>"HOENN",
  "leagues"=>[],
  "achievements"=>{"HOENN"=>%w[STONE KNUCKLE DYNAMO HEAT BALANCE FEATHER MIND]},
  "hoenn_pilot"=>{
    "starter"=>"TREECKO","hm_dive_received"=>true,
    "submarine_escaped"=>true,"groudon_awakened"=>true,
    "slateport_submarine_stolen"=>true,"space_center_saved"=>true
  }
}
flags=BlueHoennPilot.state
$game_map.map_id=726
$bag.can_add=false
assert9(!BlueHoennPilot.fossil_house,"Dig granted without bag space")
assert9(!flags["fossil_house_dig_given"],"failed item delivery consumed reward")
$bag.can_add=true
assert9(BlueHoennPilot.fossil_house,"Dig reward missing")
assert9(BlueHoennPilot.fossil_house,"Dig reward follow-up missing")
assert9($bag.items[:TM055]==1 && $bag.items[:TM028]==0,"Dig duplicated or wrong catalog")
$game_map.map_id=687
$game_map.events[55]=Object.new
$game_player.moveto(9,10)
assert9(!BlueHoennPilot.crack_ice(55,10,10),"ice cracked from adjacent tile")
$game_player.moveto(10,10)
assert9(!BlueHoennPilot.fall_through_ice(55,10,10,34),"fell through uncracked ice")
assert9(BlueHoennPilot.crack_ice(55,10,10),"ice did not crack on step")
assert9(!BlueHoennPilot.fall_through_ice(55,10,10,35),"fell at an altered landing")
assert9(BlueHoennPilot.fall_through_ice(55,10,10,34),"cracked floor did not transfer")
assert9([$game_player.x,$game_player.y]==[34,25] &&
        $game_self_switches[[687,55,"B"]],"fall landing or local self-switch wrong")
$game_player.moveto(16,19)
$game_map.map_id=836  # isolated original Seafloor Map236 mapped to 836 in fixture
assert9(!BlueHoennPilot.sootopolis_crisis,"crisis before Kyogre")
assert9(!BlueHoennPilot.juan,"Juan before Rayquaza")
assert9(!BlueHoennPilot.wally_victory_road,"Wally before RAIN")
assert9(!BlueHoennPilot.elite_four(1),"Phoebe before RAIN")
assert9(!BlueHoennPilot.champion_wallace,"Wallace early")
assert9(!BlueHoennPilot.hall_of_fame_stage10,"Hall without champion")
TrainerBattle.result=false
assert9(!BlueHoennPilot.seafloor_archie,"Archie loss counted as win")
assert9(!flags["seafloor_archie_defeated"],"Archie loss flagged")
TrainerBattle.result=true
assert9(BlueHoennPilot.seafloor_archie,"Archie battle")
assert9(flags["seafloor_archie_defeated"],"Archie flag")
$game_player.moveto(*BlueHoennPilot::SEAFLOOR_KYOGRE_APPROACH)
assert9(BlueHoennPilot.seafloor_awakening,"Kyogre awakening")
assert9(flags["kyogre_awakened"],"Kyogre missing")
assert9(!BlueHoennPilot.seafloor_awakening,"Kyogre repeated")
assert9(!BlueHoennPilot.sootopolis_crisis,"Sootopolis crisis outside its city")
$game_map.map_id=683
assert9(BlueHoennPilot.sootopolis_crisis,"Sootopolis crisis")
assert9(BlueHoennPilot.crisis_storm_visible?,"Sootopolis crisis render did not activate")
assert9(!BlueHoennPilot.rayquaza_stage10,"Rayquaza without Wallace")
assert9(!BlueHoennPilot.origin_wallace_stage10,"Wallace cannot speak outside Cave of Origin")
$game_map.map_id=840
assert9(BlueHoennPilot.origin_wallace_stage10,"Wallace origin")
assert9(!BlueHoennPilot.rayquaza_stage10,"Rayquaza without tower opening")
$game_map.map_id=842
assert9(!BlueHoennPilot.stage10_transfer(242,243,10,10),"Sky Pillar floors before Wallace opens")
# A migrated save inside the tower may always retreat.
$game_map.map_id=843
assert9(BlueHoennPilot.stage10_transfer(243,242,10,10),"Sky Pillar retreat softlocked")
$game_map.map_id=841
assert9(BlueHoennPilot.sky_pillar_wallace,"Wallace Sky Pillar")
$game_map.map_id=842
assert9(BlueHoennPilot.stage10_transfer(242,243,10,10),"Sky Pillar entrance remained locked")
assert9(!BlueHoennPilot.rayquaza_stage10,"Rayquaza outside summit")
$game_map.map_id=848
assert9(BlueHoennPilot.rayquaza_stage10,"Rayquaza departure")
assert9(flags["rayquaza_summoned"] && !flags["crisis_resolved"],"climate ended at the summit")
assert9(!BlueHoennPilot.rayquaza_stage10,"Rayquaza repeated")
assert9(!BlueHoennPilot.sootopolis_crisis,"crisis resolved outside Sootopolis")
$game_map.map_id=683
assert9(BlueHoennPilot.crisis_storm_visible?,"storm cleared before returning to Sootopolis")
assert9(BlueHoennPilot.sootopolis_crisis,"Rayquaza did not resolve the crisis in Sootopolis")
assert9(flags["crisis_resolved"] && !BlueHoennPilot.crisis_storm_visible?,"climate still active")
assert9(!BlueHoennPilot.sootopolis_crisis,"Sootopolis resolution repeated")
assert9($messages.count(:show_rayquaza_departure)==1 && $messages.count(:show_sootopolis_resolution)==1,
        "Rayquaza scenes did not each run exactly once")
assert9(!BlueHoennPilot.rain_badge?,"RAIN too early")
TrainerBattle.result=false
assert9(!BlueHoennPilot.juan,"Juan loss counted")
assert9(!BlueHoennPilot.rain_badge?,"RAIN granted on loss")
TrainerBattle.result=true
assert9(BlueHoennPilot.juan,"Juan victory")
assert9(BlueHoennPilot.rain_badge?,"RAIN not granted")
assert9(!flags["juan_tm_given"],"TM granted while mock TM unavailable")
assert9(!BlueHoennPilot.elite_four(0),"Elite before Wally")
$game_map.map_id=850 # source Victory Road 1F (250) remapped in this fixture
TrainerBattle.result=false
assert9(!BlueHoennPilot.wally_victory_road,"Wally loss counted")
TrainerBattle.result=true
assert9(BlueHoennPilot.wally_victory_road,"Wally win")
$game_map.map_id=695 # Phoebe cannot fight before Sidney
assert9(!BlueHoennPilot.elite_four(1),"Elite skipped Sidney")
$game_map.map_id=694 # Sidney correct room
TrainerBattle.result=false
assert9(!BlueHoennPilot.elite_four(0),"Sidney loss counted")
assert9(!flags["elite_sidney_defeated"],"Sidney flag on loss")
TrainerBattle.result=true
for index in 0..3
  $game_map.map_id=694+index
  assert9(BlueHoennPilot.elite_four(index),"Elite index #{index} failed")
  assert9(BlueHoennPilot.elite_four(index),"Elite index #{index} replay not idempotent")
end
$game_map.map_id=698 # Wallace is only interactable inside the champion room
TrainerBattle.result=false
assert9(!BlueHoennPilot.champion_wallace,"Champion loss counted")
assert9(!flags["champion_wallace_defeated"],"Champion flag on loss")
TrainerBattle.result=true
assert9(BlueHoennPilot.champion_wallace,"Champion victory")
winning_team=$player.party.map(&:species)
$player.party.first.species=:MUDKIP
assert9(!BlueHoennPilot.hall_of_fame_stage10,"Hall cannot trigger in champion room")
assert9($PokemonGlobal.blue_regions["leagues"].empty?,"League completed before Hall")
$game_map.map_id=699 # Hoenn source Hall Map99
assert9(BlueHoennPilot.hall_of_fame_stage10,"Hoenn Hall")
assert9(flags["hoenn_hall_of_fame"],"Hoenn Hall flag")
assert9(flags["hoenn_hall_team"].map(&:species)==winning_team,"Hall must retain Wallace winning team")
assert9($PokemonGlobal.blue_regions["leagues"]==["HOENN"],"Circuit completion missing")
assert9(BlueRegions.unlocked($PokemonGlobal.blue_regions).sort==%w[HOENN JOHTO SINNOH],"Neighbors not unlocked")
assert9(BlueHoennPilot.hall_of_fame_stage10,"Hall reentry")
assert9($PokemonGlobal.blue_regions["leagues"]==["HOENN"],"Hall duplicated League")
$PokemonGlobal.blue_regions=Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
assert9(BlueHoennPilot.state["hoenn_hall_team"].map(&:species)==winning_team,"Winning team lost after save")
assert9(BlueHoennPilot.rain_badge?,"RAIN lost after save/reload")
assert9(BlueHoennPilot.hall_of_fame_stage10,"Hall flag lost after save")
$PokemonGlobal.blue_regions["current"]="JOHTO"
before=Marshal.dump($PokemonGlobal.blue_regions)
assert9(!BlueHoennPilot.rain_badge?,"RAIN leaked into Johto")
assert9(!BlueHoennPilot.champion_wallace,"Champion leaked into Johto")
assert9(!BlueHoennPilot.seafloor_archie,"Archie leaked into Johto")
assert9(Marshal.dump($PokemonGlobal.blue_regions)==before,"Johto flags mutated")
puts "HOENN_STAGE10_RUNTIME_OK"
