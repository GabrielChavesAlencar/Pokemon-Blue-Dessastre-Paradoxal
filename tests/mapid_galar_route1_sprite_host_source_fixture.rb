require_relative "../scripts/regions/GalarRoute1SpriteHost"
module Graphics
  def self.width; 512; end
  def self.height; 384; end
end
def pbResolveBitmap(name)
  name=="Graphics/Characters/GalarSkwovet" ? name : nil
end
class Spriteset_Map
  attr_reader :map,:character_sprites
  def self.viewport; :native; end
  def initialize(map)
    @map=map
    @character_sprites=[Object.new]
  end
end
class Game_Character
  attr_accessor :character_name,:direction,:through
  attr_reader :x,:y
  def initialize(map); @map=map; end
  def moveto(x,y); @x=x; @y=y; end
end
class Sprite_Character
  class BitmapDouble
    def disposed?; false; end
  end
  attr_reader :character
  attr_accessor :x
  def initialize(viewport,char)
    raise "wrong viewport" unless viewport==:native
    @character=char
    @x=30
    @bitmap=BitmapDouble.new
  end
  attr_reader :bitmap
  def src_rect; Struct.new(:width,:height).new(32,32); end
  def visible; true; end
  def ox; 16; end
  def oy; 32; end
  def y; 64; end
  def zoom_x; 1; end
  def zoom_y; 1; end
  def disposed?; !!@disposed; end
  def dispose; raise "double disposal" if @disposed; @disposed=true; end
end
def check(x); raise "scene adapter contract failed" unless x; end
$scene=Object.new
$game_player=Object.new
$game_map=Struct.new(:map_id,:width,:height,:events).new(7011,60,60,{12=>Object.new}.freeze)
set=Spriteset_Map.new($game_map)
source=BlueGalarRoute1SpriteHost.bind(scene_for:->(m){set if m.equal?(set.map)},
  sheet_for:->(r){r[:species]==:SKWOVET ? "GalarSkwovet" : nil})
scope=[Object.new,Object.new,4,:save,$game_map,$game_player].freeze
before=$game_map.events.dup
ticket={at:[3,3],species: :SKWOVET}
check(!source.publish(ticket.merge(at:[-1,0]),scope))
check(!source.publish(ticket.merge(species: :WOOLOO),scope))
row=source.publish(ticket,scope)
check(row && source.visible?(row) && $game_map.events==before && set.character_sprites.size==2)
check(!source.publish(ticket,scope))
row[:sprite].x=640
check(!source.visible?(row))
row[:sprite].x=20
$scene=Object.new
check(!source.visible?(row) && !source.erase(row,[]))
check(source.erase(row,scope) && row[:sprite].disposed? && set.character_sprites.size==1 && $game_map.events==before)
puts "MAPID_GALAR_G01B_ROUTE1_SPRITE_HOST_SOURCE_OK native=false installer=false"
