load ARGV.fetch(0)
Puzzle=UnovaApprovedStriatonPanelsQA
class TableDouble < Hash
  def []=(x,y,z,value)
    super([x,y,z],value)
  end
end
$game_map=Struct.new(:map_id,:tileset_name,:data).new(4067,"UnovaApprovedGeometry4067",TableDouble.new)
$game_player=Struct.new(:x,:y).new(6,26)
def proof(ok,msg); abort(msg) unless ok; end
proof(!Puzzle.touch(0,0) && $game_map.data.empty?,"wrong fire answer changed the map")
$game_player.x=11
$game_map.tileset_name="OtherGym"
proof(!Puzzle.touch(0,2),"wrong tileset accepted")
$game_map.tileset_name=Puzzle::LABEL
proof(!Puzzle.touch(1,0),"skipped first curtain")
proof(Puzzle.touch(0,2) && $game_map.data.size==9,"first correct answer not applied")
proof(!Puzzle.touch(0,2) && !Puzzle.touch(1,0),"replay or remote answer accepted")
$game_player.x,$game_player.y=6,18
proof(Puzzle.touch(1,0) && $game_map.data.size==18,"second correct answer not applied")
$game_player.x,$game_player.y=9,11
proof(Puzzle.touch(2,1) && $game_map.data.size==27,"third correct answer not applied")
proof($game_map.data.values.uniq==[385],"unexpected collision write")
puts "UNOVA_STRIATON_APPROVED_PANELS_DOUBLES_OK"
