require_relative "../scripts/regions/GalarRoseLine"
def ck(v); raise "Wyndon Rose Line state failed" unless v; end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(12)
$game_map=Struct.new(:map_id).new(7010)
roles={hunter_city:7010,station_concourse:7100,monorail_landing:7101,tower:7037}
owner=-> {[$PokemonGlobal,$player,$player.id,345]}
bind=-> {BlueGalarRoseLine.bind(owner:owner,roles:roles,chapter_ready:->(*_){true},
  verify:->(phase,r,_,_){r[:authorized]==phase})}
def wit(phase,attrs={})
  {authorized:phase,map:$game_map.map_id,owner:12,starter:345}.merge(attrs).freeze
end
def eric(beat,id,outcome=1)
  wit(:eric,battle: :macro_cosmos_eric,variant:beat,native_trainer_battle:true,result:outcome,
      team:BlueGalarRoseLine::ERIC.fetch(beat-1),contact_id:id)
end
s=bind.call
ck(s && !s.eric_won(2,eric(2,100)) && !s.eric_won(1,eric(1,101,2)))
ck(s.eric_won(1,eric(1,101)))
ck(!s.eric_won(2,eric(2,101)) && s.eric_won(2,eric(2,102)))
$game_map=Struct.new(:map_id).new(roles[:station_concourse])
ck(!s.piers_key(wit(:piers,scene: :piers_concourse_key,completed:true)))
$game_map=Struct.new(:map_id).new(7010)
ck(s.eric_won(3,eric(3,103)))
ck(!s.piers_key(wit(:piers,scene: :piers_concourse_key,completed:true)))
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal));s=bind.call
$game_map=Struct.new(:map_id).new(roles[:station_concourse])
ck(s.piers_key(wit(:piers,scene: :piers_concourse_key,completed:true)))
ck(s.key_valid_for_chapter?(wit(:key_receipt)))
can_travel={line: :wyndon_rose,mode: :monorail,target:7037,native_contact:true,contact_id:500}
$game_map=Struct.new(:map_id).new(roles[:monorail_landing])
ck(!s.request_departure(wit(:depart,can_travel.merge(mode: :train))))
ck(s.request_departure(wit(:depart,can_travel)))
out={previous_map:roles[:monorail_landing],depart_event:500,line: :wyndon_rose,mode: :monorail,native_arrival:true}
$game_map=Struct.new(:map_id).new(roles[:tower])
ck(!s.observe_arrival(wit(:arrive,out.merge(previous_map:roles[:station_concourse]))))
ck(!s.observe_arrival(wit(:arrive,out)))
$game_map=Struct.new(:map_id).new(roles[:monorail_landing])
ck(s.request_departure(wit(:depart,can_travel)))
$game_map=Struct.new(:map_id).new(roles[:tower])
ck(s.observe_arrival(wit(:arrive,out))&&!s.elevator_can_start?(wit(:elevator)))
guard={battle: :rose_tower_lobby_guard,native_trainer_battle:true,result:1}
ck(!s.tower_guard_won(wit(:guard,guard.merge(result:2))))
ck(s.tower_guard_won(wit(:guard,guard))&&s.elevator_can_start?(wit(:elevator)))
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal));s=bind.call
ck(s.elevator_can_start?(wit(:elevator)))
# Discrete approved rooms cannot accidentally share the guard's map ID.
separate=BlueGalarRoseLine.bind(owner:owner,roles:roles.merge(tower_elevator:7160),
  chapter_ready:->(*_){true},verify:->(phase,r,_,_){r[:authorized]==phase})
ck(separate&&!separate.elevator_can_start?(wit(:elevator)))
$game_map=Struct.new(:map_id).new(7160)
ck(separate.elevator_can_start?(wit(:elevator)))
ck(!BlueGalarRoseLine.bind(owner:owner,roles:roles.merge(tower_elevator:7037),
  chapter_ready:->(*_){true},verify:->(*_){true}))
$player.id=13
ck(!separate.elevator_can_start?(wit(:elevator)))
puts "MAPID_GALAR_G06_ROSE_TOWER_ELEVATOR_DISTINCT_ROOM_OK native=false"
puts "MAPID_GALAR_G06_WYNDON_ROSE_LINE_SOURCE_OK hunts=3 native=false installer=false"
