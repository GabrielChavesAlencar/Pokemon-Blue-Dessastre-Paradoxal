# Runs actual pinned source logic under test doubles, not RPG Maker interpreter proof.
require ARGV.fetch(0)
require ARGV.fetch(1)
require_relative "../mapid_lab/sinnoh_physical_prologue_combined"
def pbMessage(text)
  $messages << text
end
def _INTL(text,*_args)
  text
end
def pbAddPokemonSilent(*)
  raise "No grant is permitted by detached binding"
end
module BlueRegionStart
  def self.select_and_prepare; end
  def self.with_new_game; end
end
def expect(value, message)
  raise message unless value
end
expect(BlueMapIDLabRegionalStart.enable!, "root marker API not enabled")
draft=BlueMapIDSinnohPrologueQA
Event=Struct.new(:name,:x,:y)
Player=Struct.new(:x,:y,:direction)
World=Struct.new(:map_id,:events)
$PokemonGlobal=Struct.new(:blue_regions).new
base={"version"=>1,"initial"=>"SINNOH","current"=>"SINNOH"}
mother,barry,rowan=draft::ACTORS.keys
script=lambda do |name,id,handler|
  row=(draft::ACTORS[name]||draft::BALLS[name]).first(3)
  $game_map=World.new(row[0],{id=>Event.new(name,row[1],row[2])})
  $game_player=Player.new(row[1],row[2]+1,8)
  draft.public_send(handler,name,id)
end
$messages=[]
$PokemonGlobal.blue_regions=base.dup
expect(!script.call(mother,1,:actor)&&$messages.empty?&&draft.lake_entry_allowed?, "legacy gained flags")
$PokemonGlobal.blue_regions=base.merge("initial"=>"HOENN","mapid_physical_prologue"=>{"version"=>1,"region"=>"SINNOH","phase"=>"pending"})
expect(!script.call(mother,1,:actor)&&$messages.empty?&&draft.lake_entry_allowed?, "visitor gained flags")
$PokemonGlobal.blue_regions=base.merge("mapid_physical_prologue"=>{"version"=>1,"region"=>"SINNOH","phase"=>"pending"})
expect(!draft.lake_entry_allowed?, "fresh bypasses Barry")
expect(!script.call(barry,1,:actor)&&!script.call(rowan,3,:actor)&&$messages.empty?, "S13 predecessor skipped")
expect(script.call(mother,1,:actor), "real Mother callback did not advance")
expect(!script.call(mother,1,:actor)&&$messages.length==1, "Mother replay unexpectedly advanced")
expect(!draft.lake_entry_allowed?, "Mother alone opens lake")
expect(script.call(barry,2,:actor)&&draft.lake_entry_allowed?, "real Barry callback or gate failed")
expect(!script.call(barry,2,:actor)&&$messages.length==2, "Barry replay unexpectedly advanced")
draft::BALLS.each_key.with_index(4) do |key,id|
  expect(script.call(key,id,:ball)==:denied, "ball bypasses Rowan")
end
expect(script.call(rowan,3,:actor), "real Rowan callback did not advance")
expect(!script.call(rowan,3,:actor)&&$messages.length==4, "Rowan replay unexpectedly advanced")
draft::BALLS.each_key.with_index(4) do |key,id|
  expect(script.call(key,id,:ball)==:physical_choice_candidate_only, "physical ball candidate unavailable")
  $game_player.direction=2
  expect(draft.ball(key,id)==:wrong_contact, "facing away from ball bypasses guard")
end
flags=$PokemonGlobal.blue_regions.fetch("sinnoh_pilot")
expect(flags=={"mother_intro"=>true,"barry_intro"=>true,"rowan_briefcase_seen"=>true}&&
       BlueMapIDLabRegionalStart.prologue_pending?("SINNOH")&&
       !BlueMapIDLabRegionalStart.finish_prologue!("SINNOH"),
       "detached QA set starter or completed marker")
puts "MAPID_SINNOH_COMBINED_S13_SOURCE_LOGIC_OK ordered_dialogues=3 physical_ball_candidates=3 native=0 grants=0"
