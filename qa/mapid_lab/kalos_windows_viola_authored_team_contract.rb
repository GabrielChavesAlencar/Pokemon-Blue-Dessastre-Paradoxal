# Unit-level gate fixture; no real game and no native result.
load ARGV.fetch(0)
Pokemon=Struct.new(:species,:level)
Trainer=Struct.new(:trainer_type,:name,:party)
Map=Struct.new(:map_id,:events)
NPC=Struct.new(:name)
class Interpreter
  def initialize(id,running=true)
    @event_id=id
    @running=running
  end
  def running? = @running
end
def pbMapInterpreter = $interpreter
def need(value,name)
  raise name unless value
end
module BlueKalosOpening
  def self.regional_state = $kalos_state
end
module BlueCampaign
  def self.boss?(trainer) = trainer.trainer_type==:OTHER_BOSS
end
module BlueKalosOpeningBattle
  def self.viola
    $battle_calls+=1
    yield if block_given?
    $authentic_result
  end
end
$battle_calls=0
$kalos_state={"version"=>1,"current"=>"KALOS"}
$game_map=Map.new(5010,{211=>NPC.new("KALOS_VIOLA")})
$interpreter=Interpreter.new(211)
$authentic_result=false
roster=[Pokemon.new(:SURSKIT,10),Pokemon.new(:VIVILLON,12)]
viola=Trainer.new(:BLUE_KALOS_VIOLA,"Viola",roster)
bad_name=Trainer.new(:BLUE_KALOS_VIOLA,"Not Viola",roster)
bad_type=Trainer.new(:REGIONAL_STANDARD,"Viola",roster)
bad_party=Trainer.new(:BLUE_KALOS_VIOLA,"Viola",[Pokemon.new(:SPEWPA,3)])
other_boss=Trainer.new(:OTHER_BOSS,"Unrelated",roster)
starting_party=Marshal.dump(roster)
need(BlueKalosViolaAuthoredTeam.install!,"Fixture hook didn't install")
need(!BlueCampaign.boss?(viola),"Closed outside event")
# Enter exact event scope and inspect predicates, without forcing a victory.
BlueKalosViolaAuthoredTeam.during_owned_event do
  need(BlueCampaign.boss?(viola),"Exact Viola was not recognized")
  need(!BlueCampaign.boss?(bad_name),"Wrong trainer name")
  need(!BlueCampaign.boss?(bad_type),"Wrong trainer type")
  need(!BlueCampaign.boss?(bad_party),"Wrong original roster")
  need(BlueCampaign.boss?(other_boss),"Existing boss behavior changed")
end
[
  [Map.new(5008,{211=>NPC.new("KALOS_VIOLA")}),Interpreter.new(211),$kalos_state],
  [Map.new(5010,{211=>NPC.new("UNKNOWN")}),Interpreter.new(211),$kalos_state],
  [$game_map,Interpreter.new(212),$kalos_state],
  [$game_map,Interpreter.new(211,false),$kalos_state],
  [$game_map,$interpreter,nil]
].each do |map,interp,state|
  prior=[$game_map,$interpreter,$kalos_state]
  $game_map,$interpreter,$kalos_state=map,interp,state
  BlueKalosViolaAuthoredTeam.during_owned_event { need(!BlueCampaign.boss?(viola),"Wrong event/region owned Viola") }
  $game_map,$interpreter,$kalos_state=prior
end
begin
  BlueKalosViolaAuthoredTeam.during_owned_event { raise "expected fixture exception" }
rescue RuntimeError => e
  raise unless e.message=="expected fixture exception"
end
need(!BlueCampaign.boss?(viola),"Exception leaked scope")
need(!BlueKalosOpeningBattle.viola && $battle_calls==1 &&
     Marshal.dump(roster)==starting_party,"Party/level or genuine false return changed")
puts "MAPID_WINDOWS_KALOS_VIOLA_AUTHORED_TEAM_CONTRACT_OK exact_type=true exact_name=true wrong_name_rejected=true wrong_type_rejected=true changed_levels=0 false_result_unchanged=true native=false"
