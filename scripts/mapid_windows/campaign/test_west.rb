module PaldeaTreasureHunt
  module F
    def self.owner?(map,event,id,name); map.events[id].equal?(event) && event.name==name; end
  end
  def self.briefed?(global); global==:briefed; end
end
# INSERT Data/MapIDWestOne.rb
Actor=Struct.new(:x,:y,:name)
Hero=Struct.new(:x,:y,:direction)
Map=Struct.new(:map_id,:events)
count=0
[PaldeaWestOneFromCortondo,PaldeaWestOneCascarrafa].each do |gate|
  gate::LINKS.each do |mid,(x,y,face,ex,ey,name)|
    ev=Actor.new(ex,ey,name)
    id={8003=>11,8006=>7,8018=>ex==101 ? 1 : 2}.fetch(mid)
    $game_map=Map.new(mid,{id=>ev})
    $game_player=Hero.new(x,y,face)
    $PokemonGlobal=nil
    raise "early road" if gate.guard?(id,ev)
    $PokemonGlobal=:briefed
    raise "locked road" unless gate.guard?(id,ev)
    raise "wrong owner" if gate.guard?(id,ev.dup)
    $game_player.direction=10-face
    raise "direction" if gate.guard?(id,ev)
    $game_player.direction=face
    $game_player.x+=1
    raise "wrong position" if gate.guard?(id,ev)
    $game_player.x=x
    ev.y+=1
    raise "moved event" if gate.guard?(id,ev)
    count+=6
  end
end
puts "WEST_GATES_OK #{count}"
