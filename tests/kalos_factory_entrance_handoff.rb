# Source-only campaign seam: native outcomes are explicit fixture inputs, not game proofs.
require "json"
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :partner,:bicycle,:surfing,:diving
end
module BlueRegionData
  REGISTRY=JSON.parse(File.read(File.join(ROOT,"site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosPowerGenerator
  def self.flags; BlueKalosOpening.flags; end
  def self.power_online?; $grid; end # K08 upstream source proof boundary.
end
%w[KalosPrismTower KalosLaverreTrail KalosLaverreServices KalosLaverreGym KalosBallFactory KalosAutumnRoutes].each do |name|
  require_relative "../scripts/regions/#{name}"
end
F=BlueKalosBallFactory
A=BlueKalosAutumnRoutes
G=BlueKalosLaverreGym
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) { def pbFacingEvent(_); event; end }
Player=Struct.new(:female) { def female?; female; end }
Pokemon=Struct.new(:species,:level,:form,:gender)
Temp=Struct.new(:battle_rules) { def clear_battle_rules; battle_rules.clear; end }
module GameData
  class Trainer
    def self.exists?(*); true; end
    def self.get(type,name,version)
      raise "unexpected partner" unless [type,name,version]==[:BLUE_KALOS_FACTORY_ALLY_F,"Serena",0]
      Struct.new(:pokemon).new([{species: :MEOWSTIC, level:37, form:1, gender:1},
                                 {species: :ABSOL, level:37}, {species: :DELPHOX, level:39}])
    end
  end
  class TrainerType
    def self.back_sprite_filename(type)
      "Graphics/Trainers/#{type}_back" if $model_art_ready # No actual PNG or fallback mounted.
    end
  end
  class Item
    def self.try_get(id)
      Struct.new(:id,:portion_name).new(id,id.to_s) if F::REWARDS.key?(id)
    end
  end
end
Bag=Struct.new(:owned,:room) do
  def quantity(item); owned.fetch(item,0); end
  def add_all(item,count)
    return false unless room
    owned[item]=quantity(item)+count
    true
  end
end
module TrainerBattle
  def self.start_core(*teams)
    $native_calls << teams
    $game_temp.clear_battle_rules
    $native_result # Record the outcome boundary; no game process.
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
def pbRegisterPartner(type,name,version)
  rows=GameData::Trainer.get(type,name,version).pokemon
  $PokemonGlobal.partner=[type,name,1327,rows.map { |p| Pokemon.new(p[:species],p[:level],p[:form]||0,p[:gender]) },[]]
end
def pbDeregisterPartner; $PokemonGlobal.partner=nil; end
def pbConfirmMessage(*); $consent; end
def pbMessage(*); end
def _INTL(s,*); s; end
def setBattleRule(*args); $game_temp.battle_rules[:fixture]=args; end
def ck(ok,message); raise message unless ok; end

Dir.mktmpdir("kalos-factory-entrance-handoff") do |root|
  Dir.chdir(root) do
    FileUtils.mkdir_p("Data")
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Player.new(false)
    $game_temp=Temp.new({})
    $bag=Bag.new({},false)
    $native_calls=[]
    $consent=true; $model_art_ready=false; $native_result=2; $grid=true
    [BlueKalosLaverreTrail,G,F,A].each { |m| File.write(m::READY_FILE,m::READY_VALUE) }
    ck(BlueRegions.award(state,"KALOS","VOLTAGE"),"old local Voltage missing")
    local["prism_clemont_won"]=true
    ck(G.gym_open? && !F.factory_open? && !A.open?,"Factory admitted prior gym progress alone")
    local["laverre_valerie_won"]=true
    ck(!F.factory_open?,"Valerie marker alone admitted Factory")
    ck(BlueRegions.award(state,"KALOS","FAIRY") && F.factory_open? && !F.office_open?,
       "owned Fairy evidence not required, or office opened early")

    (F::GRUNTS + [:admin]).each { |k| local[F::PREFIX+k.to_s+"_won"]=true }
    local["starter"]="CHESPIN"
    office=5049 # Exact authored reservation; no files created in runtime.
    celosia=Event.new(3402,"KALOS_FACTORY_FLARE_CELOSIA",office,7,6)
    president=Event.new(3404,"KALOS_FACTORY_PRESIDENCIA",office,12,4)
    $game_map=Map.new(office,{3402=>celosia,3404=>president})
    $game_player=Actor.new(president)
    ck(F.office_open? && !F.president && !A.open? && $bag.owned.empty?,"early presidency or east gate")
    before=Marshal.dump(local)
    $game_player.event=celosia
    ck(!F.battle(:celosia) && $native_calls.empty? && Marshal.dump(local)==before,
       "missing correct-type back art admitted battle")
    $model_art_ready=true
    $consent=false
    ck(!F.battle(:celosia) && $native_calls.empty? && Marshal.dump(local)==before,
       "decline touched campaign receipt")
    $consent=true
    ck(!F.battle(:celosia) && $native_calls.size==1 && Marshal.dump(local)==before &&
       $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"defeat touched receipt or leaked partner")
    $game_player.event=president
    ck(!F.president && !F.factory_safe? && !A.open? && $bag.owned.empty?,
       "defeat opened east/left rewards")
    $game_player.event=celosia
    $native_result=1
    expected=[[[:BLUE_KALOS_FACTORY_SCIENTIST,"Celosia",0],[:BLUE_KALOS_FACTORY_SCIENTIST,"Bryony",0]]]*2
    ck(F.battle(:celosia) && F.combat_complete? && $native_calls==expected &&
       local[F::PAIR_RECEIPT]=="Serena:0" && !F.factory_safe? && !A.open?,
       "paired win must still require physical president")
    after_win=Marshal.dump(local)
    ck(!F.battle(:celosia) && $native_calls==expected && Marshal.dump(local)==after_win &&
       !F.president && !A.open?,"re-entry replayed payout or remote president")
    $game_player.event=president
    ck(!F.president && F.factory_safe? && A.open? && $bag.owned.empty?,
       "restoration should open R15 independently of a full gift pocket")
    $bag.room=true
    ck(F.president && !F.president && $bag.owned=={MASTERBALL:1,BIGNUGGET:1} && A.open?,
       "authentic president did not backfill two gifts exactly once")
    $grid=false
    ck(!F.factory_open? && !A.open?,"suspended upstream gate reopened R15")
    $grid=true
    File.delete(F::READY_FILE)
    ck(!F.factory_open? && !A.open?,"unmounted Factory still opened R15")
  end
end
puts "KALOS_FACTORY_HANDOFF_SOURCE_OK loss=0 early_presidency=0 paired_victory_receipt=1 remote_president=0 gifts_once=2 east_only_after_restore=1 native=0"
