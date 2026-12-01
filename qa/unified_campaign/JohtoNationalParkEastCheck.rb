# Source-paired east gate and real west-side movement; no Sudowoodo progression.
module JohtoNationalParkEastCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"National Park leste QA: #{msg}"); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_PARK_EAST_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire do portão leste inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.assert_area(id,name,dims,points)
    need($game_map.map_id==id && $game_map.name==name && [$game_map.width,$game_map.height]==dims &&
         $game_map.events.sort.map { |n,ev| [n,ev.x,ev.y] }==points &&
         $map_factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring,
         "Mapa, conexões ou portas fora do recorte")
    O.on_foot!
  end

  def self.cross(scene,src,id,xy,dst,pos,face)
    event=$game_map.events.fetch(id)
    need(event.list.map(&:code)==[201,0] && event.list.first.parameters==[0,dst,*pos,face,0],
         "Soleira #{src}/#{id} não contém o destino exato")
    row=O.cross(scene,{"source"=>src,"event"=>id,"threshold"=>xy,"destination"=>dst,"arrival"=>pos},dry:true)
    need(row["touched"]==[src,*xy] && row["arrived"]==[dst,*pos] && $game_player.direction==face,
         "Soleira, destino ou direção divergentes")
    [[src,id,*row["touched"][1,2],*row["arrived"],$game_player.direction],row["steps"]]
  end

  def self.routes_from(start)
    # Use the real engine's passability even when the tile has an event; do
    # not mark the expected blockers as unreachable by hand.
    queue=[start]; seen={start=>true}
    until queue.empty?
      x,y=queue.shift
      O::DIRS.each do |direction,(dx,dy)|
        pt=[x+dx,y+dy]
        next if seen[pt] || !$game_map.valid?(*pt) || !$game_player.passable?(x,y,direction) || !O.dry_tile?(pt)
        seen[pt]=true
        queue << pt
      end
    end
    seen
  end

  def self.denied(scene,r36,at,num,y)
    got=O.dry_walk([r36,*at])
    ev=$game_map.events.fetch(num)
    need([ev.x,ev.y]==[36,y] && ev.tile_id==1019 && !ev.through &&
         ev.list.map(&:code)==[0] && !$game_player.passable?(*at,6),
         "Grade não é inerte ou a faixa já pode ser cruzada")
    spot=[r36,*at]
    O.measure_foot_action(:bump,spot) do
      $game_player.move_generic(6,true)
      need(O.position==spot && $game_player.moving? &&
           $game_player.instance_variable_get(:@bumping)==true,"Tentativa não bateu na grade nativa")
      O.finish_foot_animation
    end
    scene.updateMaps
    scene.updateSpritesets
    Graphics.update
    need(O.position==spot && !$game_temp.player_transferring && !pbMapInterpreter.running?,
         "Recusa alterou mapa ou executou evento")
    [[*O.position,6,ev.x,ev.y,$game_player.passable?(*at,6) ? 1 : 0],got]
  end

  def self.run(cfg,result)
    token,(park,r36,gate)=decode_config(File.binread(cfg,241))
    home=[park,43,78]
    File.binwrite(PHASE,"PARK_EAST_WALK_FROM_FOUNTAIN")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !$DEBUG,
         "O ensaio não começa no ponto do parque já comprovado")
    O.start_new
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && $bag.quantity(:SQUIRTBOTTLE)==0 && !$game_switches[96],
         "Perfil de teste não isolado")
    assert_area(park,"National Park Regional QA",[86,92],[[1,67,36]])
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
    first,n=cross(scene,park,1,[67,36],gate,[2,7],6)
    legs=[n]
    assert_area(gate,"National Park East Gate Regional QA",[12,9],[[1,1,7],[2,10,7]])

    File.binwrite(PHASE,"PARK_EAST_NATIVE_PORTARIA")
    into,n=cross(scene,gate,2,[10,7],r36,[18,9],6)
    legs << n

    File.binwrite(PHASE,"ROUTE36_WEST_NATIVE_ENTRY")
    assert_area(r36,"Route 36 West Regional QA",[76,27],[[1,17,9],[2,36,8],[3,36,9]])
    seen=routes_from([18,9])
    need(seen[[35,8]] && seen[[35,9]] && seen[[16,26]] && seen[[28,0]] &&
         !seen[[36,8]] && !seen[[36,9]] && !seen[[61,8]] && !seen[[58,8]] &&
         !$game_player.passable?(16,26,2) && !$game_player.passable?(28,0,8),
         "Engine encontrou atalho do lado oeste para leste, R35 ou R37")

    File.binwrite(PHASE,"ROUTE36_CLOSED_BOTH_ROAD_LANES")
    denied_s,n=denied(scene,r36,[35,9],3,9)
    legs << n
    denied_n,n=denied(scene,r36,[35,8],2,8)
    legs << n

    File.binwrite(PHASE,"ROUTE36_EXACT_WEST_RETURN")
    returned,n=cross(scene,r36,1,[17,9],gate,[9,7],4)
    legs << n
    assert_area(gate,"National Park East Gate Regional QA",[12,9],[[1,1,7],[2,10,7]])
    last,n=cross(scene,gate,1,[1,7],park,[66,36],4)
    legs << n

    File.binwrite(PHASE,"PARK_EAST_BACK_TO_FOUNTAIN")
    assert_area(park,"National Park Regional QA",[86,92],[[1,67,36]])
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    steps=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[66,8,25,1,27,8,65] && steps==[202,200,202,200] && O.position==home &&
         audit[:thresholds].empty? && audit[:landings].empty? &&
         audit[:bumps]==[[r36,35,9],[r36,35,8]] && $stats.bump_count-bumps==2,
         "Passos/recusas divergentes: trechos=#{legs.inspect}; nativos=#{steps.inspect}")
    need($player.badges==badges && $player.party.empty? && $player.money==money && Marshal.dump($bag)==bag &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count] &&
         !pbMapInterpreter.running?,"O ensaio mudou progressão, bolsa ou save")
    data=[start,legs,first,into,denied_s,denied_n,returned,last,
          [*O.position,audit[:steps],audit[:walk],audit[:bumps].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_PARK_EAST_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
