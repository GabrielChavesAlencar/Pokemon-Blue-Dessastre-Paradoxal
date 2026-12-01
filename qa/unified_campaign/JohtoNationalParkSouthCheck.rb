# Native PlayerTouch gates through a clean-room south gate and untouched donor park.
module JohtoNationalParkSouthCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"National Park sul QA: #{msg}"); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_PARK_SOUTH_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire do parque inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.assert_area(id,name,dims,points)
    need($game_map.map_id==id && $game_map.name==name && [$game_map.width,$game_map.height]==dims &&
         $game_map.events.sort.map { |n,ev| [n,ev.x,ev.y] }==points &&
         $map_factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring,
         "Mapa incorreto, conexões ou portas fora do recorte")
    O.on_foot!
  end

  def self.cross(scene,src,id,xy,dst,pos,face)
    event=$game_map.events.fetch(id)
    need(event.list.map(&:code)==[201,0] && event.list.first.parameters==[0,dst,*pos,face,0],
         "Door #{src}/#{id} não contém o destino exato")
    row=O.cross(scene,{"source"=>src,"event"=>id,"threshold"=>xy,"destination"=>dst,"arrival"=>pos},dry:true)
    need($game_player.direction==face && row["touched"]==[src,*xy] && row["arrived"]==[dst,*pos],
         "O motor não tocou a soleira ou não chegou na direção exata")
    [[src,id,*row["touched"][1,2],*row["arrived"],$game_player.direction],row["steps"]]
  end

  def self.run(cfg,result)
    token,(r35,park,gate)=decode_config(File.binread(cfg,241))
    home=[r35,16,19]
    File.binwrite(PHASE,"R35_NATIVE_PARK_SOUTH_GATE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !$DEBUG,
         "O ensaio não começa no pátio da R35 já comprovado")
    O.start_new
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && $bag.quantity(:SQUIRTBOTTLE)==0,
         "Perfil sintético fora do isolamento")
    assert_area(r35,"Route 35 Regional QA",[84,51],[[1,16,18]])
    start=O.position
    bag=Marshal.dump($bag)
    badges=$player.badges.dup
    distance=$stats.distance_walked
    money=$player.money
    bumps=$stats.bump_count
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    first,n=cross(scene,r35,1,[16,18],gate,[25,10],8)
    legs=[n]
    assert_area(gate,"National Park South Gate Regional QA",[29,13],[[1,25,11],[2,25,2]])

    File.binwrite(PHASE,"PARK_NATIVE_NORTH_DOOR")
    into,n=cross(scene,gate,2,[25,2],park,[32,80],8)
    legs << n
    assert_area(park,"National Park Regional QA",[86,92],[[1,32,81]])

    File.binwrite(PHASE,"PARK_NATIVE_FOUNTAIN_PATH")
    legs << O.dry_walk([park,43,78])
    landmark=O.position

    File.binwrite(PHASE,"PARK_SAME_SOUTH_GATE_RETURN")
    south,n=cross(scene,park,1,[32,81],gate,[25,3],2)
    legs << n
    assert_area(gate,"National Park South Gate Regional QA",[29,13],[[1,25,11],[2,25,2]])

    File.binwrite(PHASE,"PARK_RETURN_R35_EXACT_APRON")
    last,n=cross(scene,gate,1,[25,11],r35,[16,19],2)
    legs << n
    assert_area(r35,"Route 35 Regional QA",[84,51],[[1,16,18]])
    audit=O.autosave_audit
    steps=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[1,8,13,14,8] && steps==[44,44,44,44] && O.position==home &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]] && $stats.bump_count==bumps,
         "Caminhada/portas mudaram: trechos=#{legs.inspect}; passos=#{steps.inspect}")
    need($player.badges==badges && $player.party.empty? && $player.money==money && Marshal.dump($bag)==bag &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count] &&
         !pbMapInterpreter.running?,"O ensaio mudou progressão, bolsa ou save")
    data=[start,legs,first,into,landmark,south,last,
          [*O.position,audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_PARK_SOUTH_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
