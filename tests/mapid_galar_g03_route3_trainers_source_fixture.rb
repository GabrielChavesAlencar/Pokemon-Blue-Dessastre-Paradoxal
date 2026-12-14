require_relative "../scripts/regions/GalarRoute3Trainers"
m=BlueGalarRoute3Trainers
begin
  types=File.read("qa/mapid_lab/galar_gym_pbs/trainer_types_galar_route03.txt")
  trainers=File.read("qa/mapid_lab/galar_gym_pbs/trainers_galar_route03.txt")
  BlueGalarRoute3Trainers::ROWS.each_value do |type,name,row,cash|
    src=types.split(/(?=^\[)/).find{|r|r.start_with?("[#{type}]")}
    info=trainers.split(/(?=^\[)/).find{|r|r.start_with?("[#{type},#{name},0]")}
    raise "PBS section missing" unless src&&src.match?(/^BaseMoney\s*=\s*#{cash}$/)&&info
    decoded=info.scan(/^Pokemon\s*=\s*([A-Z]+),(\d+)\s*\n\s+Gender\s*=\s*([MF])$/).
      map{|s,l,g|[s.to_sym,l.to_i,g=="M" ? 0 : 1]}
    raise "PBS species/level/gender mismatch" unless decoded==row
  end
end
module EventHandlers
  @handlers={}
  def self.add(key,id,fn); @handlers[key]=fn; end
  def self.fire(key,*args); @handlers.fetch(key).call(*args); end
end
module GameData
  class Trainer
    def self.try_get(type,name,version)
      row=BlueGalarRoute3Trainers::ROWS.values.find{|q|q.first(2)==[type,name]}
      return nil unless row && version==0
      raw=row[2].map{|s,l,g|{species:s,level:l,gender:g}}
      profile=Struct.new(:pokemon).new(raw)
      foe=Struct.new(:trainer_type,:party,:items).new(type,row[2].map{|s,l,g|Struct.new(:species,:level,:gender).new(s,l,g)},[])
      profile.define_singleton_method(:to_trainer){foe}
      profile
    end
  end
  class TrainerType
    def self.get(type)
      value=BlueGalarRoute3Trainers::ROWS.values.find{|q|q.first==type}[3]
      Struct.new(:base_money).new(value)
    end
  end
end
module TrainerBattle
  def self.start(p)
    raise "not the live authored single opponent" unless p.trainer_type==:BLUE_GALAR_R03_LASS&&
      BlueGalarRoute3Trainers.authored_opponents?([p])&&!BlueGalarRoute3Trainers.authored_opponents?([p.dup])
    EventHandlers.fire(:on_start_battle)
    EventHandlers.fire(:on_end_battle,$decision,false)
    $trials+=1
    $decision==1
  end
end
def ck(v);raise "Route 3 trainer leaked repeat/owner/battle scope" unless v;end
$game_map=Struct.new(:map_id).new(7013)
$game_temp=Struct.new(:in_battle,:waiting_trainer,:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end.new(false,nil,{})
class TestRoute3Interpreter
  def running?; true; end
end
i=TestRoute3Interpreter.new
$game_system=Struct.new(:map_interpreter).new(i)
$player=Struct.new(:id).new(7)
Route3FixtureGlobal=Struct.new(:partner)
$PokemonGlobal=Route3FixtureGlobal.new(nil)
o=->{[$PokemonGlobal,$player,$player.id,8]}
$trials=0
check=->(key,interpreter){key==:rei && interpreter.equal?(i) && $game_map.map_id==7013}
ck(m.bind!(owner:o,verify_contact:check,verify_party:->(type,name,team,own){
  own==o.call&&[type,name,team]==[:BLUE_GALAR_R03_LASS,"Rei",[[:VULPIX,12,1]]]
}))
$decision=2
ck(!m.offer(:rei,i)&&!m.won?(:rei)&&$trials==1)
$decision=1
ck(m.offer(:rei,i)&&m.won?(:rei)&&$trials==2)
ck(!m.offer(:rei,i)&&$trials==2)
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(m.won?(:rei)&&!m.offer(:rei,i))
$player.id=2
ck(!m.won?(:rei)&&!m.offer(:rei,i))
puts "MAPID_GALAR_G03_ROUTE3_TRAINER_SOURCE_OK trainers=6 native=false installer=false"
