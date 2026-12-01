# Synthetic contract only; the hosted runner tests genuine native collision.
require_relative "../qa/kalos_r04_native/check_r04"
Q=KalosR04WindowsProof
Clock=Struct.new(:uptime)
System=Clock.new(0.0)
MapStub=Struct.new(:map_id,:data,:passages,:events)
Stats=Struct.new(:bump_count)
TileTable=Struct.new(:tile) do
  def [](*); tile; end
end
class PlayerStub
  attr_accessor :x,:y,:direction,:step_at,:stop_at,:frames,:passable
  def initialize(x,y)
    @x,@y=x,y
    @frames=0
    @stop_at=30
    @passable=false
  end
  def moving?; @bumping && @frames<@stop_at; end
  def jumping?; false; end
  def passable?(*); passable; end
  def can_move_in_direction?(*); passable; end
  def move_generic(dir,_turn)
    @direction=dir
    @bumping=true
    $stats.bump_count+=1
  end
  def frame
    @frames+=1
    @x-=1 if @frames==@step_at
  end
end
def Q.frame(_scene)
  $game_player.frame
  System.uptime+=0.025
end
def Q.trace(line); ($proof ||= []) << line; end

def run_probe(tile,x,y,dir)
  $proof=[]
  $stats=Stats.new(0)
  $game_map=MapStub.new(271,TileTable.new(tile),{808=>15,809=>15,385=>0},{})
  $game_player=PlayerStub.new(x,y)
  yield $game_player if block_given?
  Q.test_closed_frontier(nil,[271,x,y,dir])
end

run_probe(808,1,18,4)
raise unless $proof.last.include?("LUMIOSE_R05_SEALED unchanged=1,18 bump=1 settled_frames=30")
run_probe(809,21,7,8) { |p| p.stop_at=5 }
raise unless $proof.last.include?("LUMIOSE_NORTH_SEALED unchanged=21,7 bump=1 settled_frames=5")

def expect_error(text)
  yield
  raise "The guard incorrectly passed"
rescue RuntimeError=>e
  raise unless e.message.include?(text)
end
expect_error("crossed after frame 3") do
  run_probe(808,1,18,4) { |p| p.step_at=3 }
end
expect_error("blocked collision animation did not settle") do
  run_probe(808,1,18,4) { |p| p.stop_at=1000 }
end
expect_error("missing solid donor tile") { run_probe(385,1,18,4) }
expect_error("future boundary walkable") { run_probe(808,1,18,4) { |p| p.passable=true } }
puts "KALOS_R04_FRONTIER_ANIMATION_UNIT_ONLY:position_checked_each_frame"
