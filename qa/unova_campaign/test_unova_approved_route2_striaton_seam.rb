# Exact-seam behavior: loss is not a win, reverse is a safe exit.
load ARGV.fetch(0)
module BlueUnovaFirstN; DONE="n"; end
module BlueUnovaRoute2Bianca; DONE="bianca"; end
module BlueUnovaBiancaScene
  def self.progress; $progress; end
end
Gate=BlueUnovaStriatonAccess
Map=Struct.new(:map_id)
Player=Struct.new(:x,:y,:direction)
def assert(test)
  raise "Unexpected Route 2/Striaton guard result" unless test
end
$game_map=Map.new(4047)
$game_player=Player.new(51,0,8)
[ nil, {}, {"n"=>true}, {"bianca"=>true}, {"n"=>true,"bianca"=>false},
  {"n"=>true,"bianca"=>2} ].each do |f|
  $progress=f
  assert(!Gate.can_enter? && !Gate.can_return?)
end
$progress={"n"=>true,"bianca"=>true}
assert(Gate.can_enter? && !Gate.can_return?)
$game_player.direction=2
assert(!Gate.can_enter?)
$game_player=Player.new(51,1,8)
assert(!Gate.can_enter?)
$game_map.map_id=4066
$game_player=Player.new(53,26,2)
$progress=nil
assert(Gate.can_return? && !Gate.can_enter?)
$game_player.y=25
assert(!Gate.can_return?)
puts "UNOVA_APPROVED_ROUTE2_STRIATON_SEAM_GUARD_OK"
