require_relative "galar_b03_bede_field_native"
def pbMapInterpreter
  $game_system.map_interpreter
end
module System
  def self.uptime
    @now=(@now||0)+0.04
  end
end
module Graphics
  def self.update; end
end
class Scene
  def updateMaps; end
  def updateSpritesets; end
end
class BumpFixture
  attr_accessor :x,:y,:real_x,:real_y,:direction,:through
  def initialize(mode)
    @mode=mode
  end
  def moveto(x,y)
    @x,@y=x,y
    @real_x,@real_y=x*128,y*128
  end
  def passable?(*)
    false
  end
  def moving?
    !@move_timer.nil?
  end
  def jumping?
    @mode==:jump && moving?
  end
  def move_generic(dir,_turn)
    @direction=dir
    @move_timer=0.0
    @bumping=true
    $stats.bump_count+=1 unless @mode==:count
    @y-=1 if @mode==:walk
  end
  def update
    @real_y-=1 if @mode==:frame
    return if @mode==:frozen
    @move_timer=nil
    @bumping=false
  end
end

p=BlueGalarBedeFieldProbe
passes=0
{ok:nil,walk:"position or logic",frame:"position or logic",jump:"position or logic",
 count:"position or logic",frozen:"did not settle"}.each do |mode,expected|
  $game_system=Struct.new(:map_interpreter).new(Struct.new(:running?).new(false))
  $game_map=Struct.new(:map_id,:events).new(7026,{1=>Struct.new(:starting).new(false)})
  $game_temp=Struct.new(:player_transferring,:message_window_showing).new(false,false)
  $stats=Struct.new(:bump_count).new(10)
  $game_player=BumpFixture.new(mode)
  $scene=Scene.new
  begin
    p.block(37,7,8,"fixture #{mode}")
    raise "failed to reject #{mode}" if expected
  rescue RuntimeError=>e
    raise unless expected && e.message.include?(expected)
  end
  passes+=1
end
puts "BUMP_PREFLIGHT_OK cases=#{passes}"
