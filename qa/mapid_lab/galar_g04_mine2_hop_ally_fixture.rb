require_relative "../../scripts/regions/GalarMine2Story"
require_relative "../../scripts/regions/GalarMine2YellOpponent"
require_relative "../../scripts/regions/GalarMine2HopAlly"
def check(ok,label);raise label unless ok;end
module GameData
  module Trainer
    def self.try_get(*id);$entries[id];end
  end
end
Meta=Struct.new(:episode)
Player=Struct.new(:id,:party)
Mon=Struct.new(:species,:level,:form,:owner) do
  def able?;true;end
  def ability=(value);@override=value;end
  def ability_id;@override;end
end
Holder=Struct.new(:id)
NPCTrainer=Struct.new(:name,:trainer_type,:id,:party)
Row=Struct.new(:items,:type,:team) do
  def to_trainer
    NPCTrainer.new("Hop",type,173,team.map{|s,l|Mon.new(s,l,0,Holder.new(173))})
  end
end
$PokemonGlobal=Meta.new(1)
$player=Player.new(71,[Mon.new(:GROOKEY,20,0,Holder.new(71))])
who=[$PokemonGlobal,$player,71,679].freeze
h=BlueGalarMine2HopAlly
variants=h::VERSIONS
$entries=variants.to_h{|s,v|[[h::TYPE,"Hop",v],Row.new([],h::TYPE,BlueGalarMine2YellOpponent.hop_party(s))]}
species=:GROOKEY
verified=true
fn=h.bind(owner:->{who},starter_species:->(_){species},signed_catalog:->(k,r){verified&&$entries[k].equal?(r)})
variants.each do |starter,v|
  species=starter
  expected=BlueGalarMine2YellOpponent.hop_party(starter)
  a,b=[fn.call(who,expected),fn.call(who,expected)]
  check(a&&b&&a.trainer_type==h::TYPE&&a.party.size==3&&
    (a.party.map(&:object_id)&b.party.map(&:object_id)).empty?&&
    a.party.all?{|m|m.owner.id!=who[2]&&m.ability_id==h::ABILITIES[m.species]},"ally reused party objects or player owner")
  check(!fn.call(who,expected[0,2]),"truncated party accepted")
end
verified=false
check(!fn.call(who,BlueGalarMine2YellOpponent.hop_party(species)),"unsigned stock record accepted")
verified=true
$PokemonGlobal=Meta.new(2)
check(!fn.call(who,BlueGalarMine2YellOpponent.hop_party(species)),"wrong save inherited Hop")
puts "MAPID_GALAR_G04_MINE2_HOP_FACTORY_FIXTURE_OK new_party=true authenticated_variant=true native=false"
