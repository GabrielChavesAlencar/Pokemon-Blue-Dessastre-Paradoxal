require_relative "../../scripts/regions/GalarNorthWildStory"
def ck(v,m);raise m unless v;end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(54)
$game_map=Struct.new(:map_id).new(7002)
who=[$PokemonGlobal,$player,54,188].freeze
gold=false
s=BlueGalarNorthWildStory.bind(roles:BlueGalarNorthWildStory::FIXED.merge(wild_start:7042),owner:->{who},
  badge:->(k,o){o==who&&(k!=:kabu||gold)},verify:->(k,r,o,ids){o==who&&r[:witness]==k})
packet=->(k,kind,extra={}){{map:$game_map.map_id,owner:54,starter:188,kind:kind,witness:k}.merge(extra).freeze}
a=packet.call(:sendoff,:completed_scene,{cast:[:milo,:nessa,:kabu,:hop],completed:true})
ck(!s.observe(:sendoff,a)&&!s.allow?(:north_story_release),"no Fire Badge bypass")
gold=true
ck(s.observe(:sendoff,a)&&!s.observe(:sendoff,a),"send-off repeated or lost")
$game_map.map_id=7042
ck(s.observe(:wild_arrival,packet.call(:wild_arrival,:native_arrival,{from:7002,story_path: :motostoke_exit,native_transfer:true}))&&
  s.allow?(:north_story_release)&&!s.allow?(:city_gate),"wrong Wild Area route opened city")
$game_map.map_id=7055
ck(!s.observe(:badge_guard,packet.call(:badge_guard,:signed_action,{guard: :hammerlocke_entrance,
  seen_badges:[:milo,:nessa,:kabu],completed:true})),"guard allowed without north arrival")
ck(s.observe(:hills_arrival,packet.call(:hills_arrival,:native_arrival,{from:7053,story_path: :northern_hills,native_transfer:true})),
  "missing hillside arrival")
ck(s.observe(:badge_guard,packet.call(:badge_guard,:signed_action,{guard: :hammerlocke_entrance,
  seen_badges:[:milo,:nessa,:kabu],completed:true}))&&!s.allow?(:city_gate),"guard packet drove through Bede")
ck(!s.observe(:bede,packet.call(:bede,:completed_scene,{speaker: :bede,completed:true,player_battle_started:true}))&&
  s.observe(:bede,packet.call(:bede,:completed_scene,{speaker: :bede,completed:true,player_battle_started:false}))&&
  s.allow?(:city_gate),"Bede story event not correctly limited")
$game_map.map_id=7005
ck(s.observe(:hammerlocke_arrival,packet.call(:hammerlocke_arrival,:native_arrival,{from:7055,
   story_path: :north_city_gate,native_transfer:true}))&&s.allow?(:vault_arrival_prerequisite),"city arrival not signed")
$PokemonGlobal=Object.new
ck(!s.allow?(:city_gate),"second owner inherited the three badges")
puts "MAPID_GALAR_G04_NORTH_WILD_STORY_FIXTURE_OK three_badges=true guard_and_bede=true native=false"
