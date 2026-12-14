require_relative "../scripts/regions/GalarRoute2Story"
require_relative "../scripts/regions/GalarStadiumBand"
def check(value);raise "Galar stadium band source contract failed" unless value;end
module BlueRegions
  def self.snapshot;{"current"=>$region};end
end
Item=Struct.new(:id,:pocket,:field_use,:move,:flags,:name) do
  def has_flag?(flag);flags.include?(flag);end
end
module GameData
  module Item
    def self.try_get(id);$item if $item && $item.id==id;end
  end
end
class Battle
  attr_reader :battlers,:dynamax_bands
  attr_accessor :blocked,:used
  def initialize
    @battlers=[Object.new,Object.new]
    @dynamax_bands=[:STOCK].freeze
  end
  def pbOwnedByPlayer?(i);i==0;end
  def pbHasDynamaxBand?(i);i==1||$bag.has?(:STOCK);end
  def pbGetDynamaxBandName(_); "stock name";end
  def pbCanDynamax?(i);!@blocked&&!@used&&pbHasDynamaxBand?(i);end
end
r2=BlueGalarRoute2Story
stadium=BlueGalarStadiumBand
$region="GALAR"
$player=Struct.new(:id).new(42)
$game_map=Struct.new(:map_id).new(7501)
$PokemonGlobal=Object.new
meta=$PokemonGlobal
$bag=Class.new(Array) { def has?(i);include?(i);end }.new
$item=Item.new(stadium::BAND,8,0,nil,["KeyItem"],"Pulseira Dynamax")
contacts=r2::SCENE.keys.each_with_index.to_h{|k,i|[k,{id:i+1,xy:[2,2],approach:[2,1],direction:2,sha256:"a"*64}]}
opening=->(m){{owner_id:$player.id,starter_personal_id:86,starter: :GROOKEY,center_complete:true} if m.equal?(meta)}
c=r2.const_get(:Contract).new(contacts:contacts,attest_map:->(*){false},
  read_opening:opening,read_tutorial:->(*){nil},read_hop:->(*){nil},read_award:->(*){nil})
r2.instance_variable_set(:@contract,c)
set_step=->(step,owner=42){meta.instance_variable_set(r2::STORE,
  {schema:1,owner:owner,starter_id:86,starter: :GROOKEY,step:step,leon_balls:false,
   hop_decision:step>=3 ? 1 : nil}.freeze)}
battle=Battle.new
scope={map_id:7501,revision:"4"*64,role: :nessa}
live=battle
attest=->(phase,b,token,map,p,m){[:bind,:check].include?(phase)&&b.equal?(battle)&&token==scope&&
  map.equal?($game_map)&&p.equal?($player)&&m.equal?(meta)}
bind=->(b,s,a=attest){stadium.bind!(b,scope:s,attest:a,active:->(test){live.equal?(test)})}
set_step.call(4)
check(c.band_receipt(meta).nil?&&!bind.call(battle,scope))
set_step.call(5,99)
check(c.band_receipt(meta).nil?&&!bind.call(battle,scope))
set_step.call(5)
check(c.band_receipt(meta).frozen?&&c.band_receipt(Object.new).nil?)
before=meta.instance_variable_get(r2::STORE)
check(!bind.call(battle,scope.merge(role: :piers))&&!bind.call(battle,scope.merge(map_id:276)))
check(!bind.call(battle,scope,->(*){false}))
check(bind.call(battle,scope)&&!bind.call(battle,scope))
$bag.push(:STOCK)
check(!battle.pbHasDynamaxBand?(0)&&battle.pbHasDynamaxBand?(1)&&Battle.new.pbHasDynamaxBand?(0))
$bag.push(stadium::BAND)
check(battle.pbCanDynamax?(0)&&battle.pbGetDynamaxBandName(0)=="Pulseira Dynamax")
check(battle.dynamax_bands==[:STOCK]&&battle.pbGetDynamaxBandName(1)=="stock name")
$item.flags<< "DynamaxBand"
check(!battle.pbHasDynamaxBand?(0))
$item.flags.pop
battle.blocked=true
check(battle.pbHasDynamaxBand?(0)&&!battle.pbCanDynamax?(0))
battle.blocked=false
battle.used=true
check(!battle.pbCanDynamax?(0))
battle.used=false
$region="KANTO"
check(!battle.pbHasDynamaxBand?(0)&&Battle.new.pbHasDynamaxBand?(0))
$region="GALAR"
original_map=$game_map
$game_map=Struct.new(:map_id).new(7501)
check(!battle.pbHasDynamaxBand?(0))
$game_map=original_map
old_player=$player
$player=Struct.new(:id).new(42)
check(!battle.pbHasDynamaxBand?(0))
$player=old_player
live=nil
check(!battle.pbHasDynamaxBand?(0))
check(stadium.close!(battle)&&!stadium.close!(battle)&&battle.pbHasDynamaxBand?(0))
check(!bind.call(battle,scope)&&meta.instance_variable_get(r2::STORE).equal?(before)&&!$item.has_flag?("DynamaxBand"))
puts "MAPID_GALAR_STADIUM_BAND_SOURCE_OK role_scoped=true original_flags=true original_eligibility=true native=false installer=false"
