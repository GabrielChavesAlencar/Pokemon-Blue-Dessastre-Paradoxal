load ARGV.fetch(0)
def verify(ok, message)
  abort(message) unless ok
end
def pbMessage(message)
  $lines << message
end
module BlueRegions
  def self.local_achievements(state, region)
    state["achievements"].fetch(region,[])
  end
end
module GameData
  module TrainerType
    @types={}
    def self.exists?(id); @types.key?(id); end
    def self.register(row); @types[row.fetch(:id)]=row; end
  end
end
$DEBUG=false
$lines=[]
$game_map=Struct.new(:map_id,:tileset_name).new(4050,"UnovaApprovedGeometry4050")
$game_player=Struct.new(:x,:y,:direction).new(20,15,8)
$PokemonGlobal=Struct.new(:blue_regions,:partner).new({
  "version"=>1,"current"=>"UNOVA","achievements"=>{"UNOVA"=>["BOLT"]},
  "field_events"=>{"UNOVA"=>["NIMBASA_ELESA_DEFEATED"]}},nil)
story=BlueUnovaApprovedR5StoryQA
events=$PokemonGlobal.blue_regions.fetch("field_events")
verify(!story.action(4),"Alder skipped rival")
events["UNOVA"] << BlueUnovaR5Cheren::DONE
$game_map.tileset_name="OtherRoute5"
verify(!story.action(4),"Alder accepted unrelated tileset")
$game_map.tileset_name="UnovaApprovedGeometry4050"
$game_player.x,$game_player.y=19,13
verify(!story.action(4),"Alder accepted old coordinates")
$game_player.x,$game_player.y=20,15
verify(story.action(4) && !story.action(4),"Alder introduction not exactly once")
$game_player.x=9
verify(!story.action(1),"Bridge raised flag skipped children's battle")
events["UNOVA"] << BlueUnovaRoute5Alder::DONE
verify(story.action(1) && !story.action(1),"Bridge's local flag not exactly once")
$game_map.map_id=4020
$game_player.x,$game_player.y=0,7
verify(!BlueUnovaRoute5Bridge.departure_allowed?(:bridge_to_city),"Missing neighboring map exposed a transfer")
verify($lines.length==3,"Unexpected dialogue count")
puts "UNOVA_ROUTE5_APPROVED_CALLBACK_DOUBLES_OK"
