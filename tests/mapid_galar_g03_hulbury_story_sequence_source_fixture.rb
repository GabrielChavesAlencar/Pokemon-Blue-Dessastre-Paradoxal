require_relative "../scripts/regions/GalarHulburyStory"
$player=Struct.new(:id).new(73)
$PokemonGlobal=Object.new
$game_map=Struct.new(:map_id).new(7004)
owner=-> {[$PokemonGlobal,$player,$player.id,804]}
arrived=false
badge=false
expected=nil
story=BlueGalarHulburyStory.bind(owner:owner,arrival:->(_){arrived},water_badge:->(_){badge},
  contact:->(event,p,_){event==expected&&p[:physical]==true})
proof={owner:73,starter:804,completed:true,physical:true}.freeze
def ck(valid); raise "Hulbury story sequencing changed" unless valid;end
s=$PokemonGlobal
ck(!story.allow?(:stadium_mission)&&!story.allow?(:mine2))
expected=:nessa_lighthouse
ck(!story.record!(expected,proof)&&!s.instance_variable_defined?(BlueGalarHulburyStory::KEY))
arrived=true
$game_map.map_id=7015
ck(!story.record!(expected,proof))
$game_map.map_id=7004
ck(!story.record!(expected,proof.merge(physical:false))&&!story.record!(expected,proof.merge(owner:74)))
ck(story.record!(expected,proof)&&story.allow?(:stadium_mission)&&!story.record!(expected,proof))
expected=:hop_after_nessa
ck(!story.record!(expected,proof)&&!story.allow?(:captains_table))
badge=true
ck(story.allow?(:captains_table)&&!story.record!(expected,proof)&&!story.allow?(:mine2))
expected=:rose_and_sonia_lunch
ck(!story.record!(expected,proof)) # The city exterior cannot stand in for the meal.
$game_map.map_id=7300             # Synthetic restaurant ID, not a reservation.
ck(!story.record!(:hop_after_nessa,proof)&&!story.allow?(:mine2))
ck(story.record!(expected,proof)&&story.allow?(:retaliate_reward)&&story.allow?(:captains_table)&&
  story.allow?(:hop_briefing)&&!story.allow?(:mine2)&&!story.record!(expected,proof))
expected=:hop_after_nessa
ck(!story.record!(expected,proof))
$game_map.map_id=7004
ck(story.record!(expected,proof)&&!story.allow?(:hop_briefing)&&story.allow?(:mine2)&&!story.record!(expected,proof))
packed=Marshal.dump(s)
$PokemonGlobal=Marshal.load(packed)
ck(story.allow?(:mine2)&&Marshal.dump($PokemonGlobal)==packed)
badge=false
ck(!story.allow?(:mine2))
badge=true
$player=Struct.new(:id).new(74)
ck(!story.allow?(:mine2))
puts "MAPID_GALAR_G03_HULBURY_STORY_SEQUENCE_SOURCE_OK ordered_receipts=3 badge_lunch_hop=true native=false installer=false"
