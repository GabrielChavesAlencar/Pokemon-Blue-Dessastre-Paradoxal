require_relative "../scripts/regions/GalarFirstMineStory"
module GameData
  module Item
    def self.try_get(id)
      id==:BLUE_GALAR_ESCAPE_ROPE
    end
  end
end
class Friend
  attr_reader :medic
  def initialize
    @medic=0
  end
  def heal
    @medic+=1
  end
end
class PackForFixture
  attr_accessor :full
  attr_reader :given
  def initialize
    @full=true
    @given=0
  end
  def has?(_item)
    @given>0
  end
  def add(_item)
    return false if @full
    @given+=1
    true
  end
  def remove(_item)
    @given-=1
  end
end
def pbMessage(_text)
  $fixture_dialogues+=1
end
def check(value)
  raise "Galar Sonia healed or awarded outside the authored contact" unless value
end
mon=Friend.new
$player=Struct.new(:id,:party).new(123,[mon])
$PokemonGlobal=Object.new
$bag=PackForFixture.new
$fixture_dialogues=0
identity={owner_id:123,personal_id:456}
token=Object.new
callback=lambda{|k,r,_,_|k==:route3_sonia && r[:key].equal?(token)}
prohibited=proc{raise "Roadside Sonia must not transfer or set a Pokémon Center"}
s=BlueGalarFirstMineStory.configure!(pins:{route3:"a"*64,mine:"b"*64,route4:"c"*64},
   rope_item: :BLUE_GALAR_ESCAPE_ROPE,verify:callback,starter:lambda{|_|identity},
   hop_won:lambda{|_|true},travel:prohibited)
proof={owner:123,starter:456,key:token}
check(!s.sonia({owner:123,starter:000,key:token}))
check(s.sonia(proof) && mon.medic==1 && $bag.given==0 && $fixture_dialogues==1)
check(s.sonia(proof) && mon.medic==1 && $bag.given==0)
$bag.full=false
check(s.sonia(proof) && mon.medic==1 && $bag.given==1)
check(s.sonia(proof) && mon.medic==1 && $bag.given==1 && $fixture_dialogues==1)
puts "MAPID_GALAR_G03_SONIA_HEAL_ROPE_RETRY_FIXTURE_OK native=false installer=false"
