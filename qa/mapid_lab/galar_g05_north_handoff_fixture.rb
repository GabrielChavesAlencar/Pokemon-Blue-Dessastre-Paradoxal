require_relative "../../scripts/regions/GalarNorthWildStory"
require_relative "../../scripts/regions/GalarNorthWildHandoff"
def ck(v,msg);raise msg unless v;end
Player=Struct.new(:id)
Cell=Struct.new(:x,:y,:direction)
Scene=Struct.new(:map_id)
$PokemonGlobal=Object.new
$player=Player.new(54)
$game_player=Cell.new(49,10,2)
s_scene=Scene.new(7002);w_scene=Scene.new(7042);$game_map=s_scene
who=[$PokemonGlobal,$player,54,188].freeze
receipt_token=nil
story=BlueGalarNorthWildStory.bind(roles:BlueGalarNorthWildStory::FIXED.merge(wild_start:7042),
  owner:->{who},badge:->(badge,x){x==who && x[0].equal?(who[0]) && x[1].equal?(who[1])},verify:->(event,r,o,ids){
    event==:sendoff ? r[:signed_scene]==true : r[:native_cue].equal?(receipt_token)
  })
cfg={map:7002,id:7336,stand:[55,60],action:[55,61],face:2,reverse: :east_to_motostoke,
     destination:[7042,49,10,2].freeze,revision:"a"*64,sha256:"b"*64}
qualified=true
args={story:story,owner:->{who.dup.freeze},transaction:->(cue,ticket,w,row){cue.equal?(receipt_token)&&row[:id]==7336},
      chapter:->(w){qualified&&w==who}}
ck(!BlueGalarNorthWildHandoff.build(**args,signed_row:cfg.merge(id:7350)),"replacement door unexpectedly accepted")
ck(!BlueGalarNorthWildHandoff.build(**args,signed_row:cfg.merge(destination:[7047,49,10,2])),"unreviewed alternate destination")
bridge=BlueGalarNorthWildHandoff.build(**args,signed_row:cfg)
ck(bridge,"exact hub row not accepted")
ticket={key: :motostoke_to_east,identity:who,source:s_scene,target:cfg[:destination],depth:3}.freeze
cue={scope: :south_land,cohort:cfg[:revision],owner:who,ticket:ticket,source:s_scene,
  native_map:w_scene,role:7042,at:cfg[:destination]}.freeze
ck(!bridge.accepted_south_landing?(cue)&&!story.allow?(:north_story_release),"early walking changed story")
sendoff={map:7002,kind: :completed_scene,owner:54,starter:188,cast:[:hop,:milo,:nessa,:kabu],
         completed:true,signed_scene:true}.freeze
ck(story.observe(:sendoff,sendoff),"expected prerequisite scene absent")
$game_map=w_scene
ck(!bridge.accepted_south_landing?(cue)&&!story.allow?(:north_story_release),"unattested transfer")
receipt_token=cue
qualified=false
ck(!bridge.accepted_south_landing?(cue),"wrong chapter admitted")
qualified=true
$game_player.x=50
ck(!bridge.accepted_south_landing?(cue),"wrong actual arrival square")
$game_player.x=49
ck(!bridge.accepted_south_landing?(cue.merge(scope: :galar_taxi).freeze),"taxi qualified as native story travel")
ck(bridge.accepted_south_landing?(cue)&&story.allow?(:north_story_release),"verified native receipt did not advance")
ck(!bridge.accepted_south_landing?(cue)&&!story.allow?(:city_gate),"replay bypassed Hills")
puts "MAPID_GALAR_G05_MOTOSTOKE_NORTH_HANDOFF_FIXTURE_OK retained_action=7336 saves_external=0 native=false mounted=false"
