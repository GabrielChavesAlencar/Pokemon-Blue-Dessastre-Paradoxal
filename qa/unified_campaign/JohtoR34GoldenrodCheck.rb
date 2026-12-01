# Walk the authored PBS connection; the experiment has no warps or story seeds.
module JohtoR34GoldenrodCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"R34/Goldenrod QA: #{msg}"); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=220 && lines.length==4 && lines[0]=="JOHTO_R34_GOLDENROD_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.assert_current_map(id,name)
    need($game_map.map_id==id && $game_map.events.empty? &&
         $game_map.name==name,"Mapa chegou com eventos ou não é a cópia QA")
    O.on_foot!
  end

  def self.run(config,result)
    token,(route,city)=decode_config(File.binread(config,221))
    home=[route,34,28]; r_edge=[route,31,0]; c_edge=[city,31,46]
    landmark=[city,31,39]
    File.binwrite(PHASE,"R34_APRON_INTACT")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) &&
         !defined?(BlueJohtoAzalea) && !$DEBUG,"Ensaio não é uma base regional limpa")
    O.start_new
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) &&
         ($player.autosave_steps||0)==0 && $bag.quantity(:HM01)==0 && $player.party.empty?,
         "Novo jogo não iniciou legalmente no pátio R34 da prova separada")
    assert_current_map(route,"Route 34 Regional QA")
    initial=O.position
    badges=$player.badges.dup
    distance=$stats.distance_walked
    bumps=$stats.bump_count
    factory=$map_factory
    factory_set_current=factory.method(:setCurrentMap)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[]

    File.binwrite(PHASE,"R34_WALK_NORTH")
    legs << O.dry_walk(r_edge)
    need(legs==[35] && $game_map.events.empty?,"Caminhada até a borda original divergiu")
    File.binwrite(PHASE,"R34_ENTER_GOLDENROD")
    outbound=O.cross_pbs(scene,r_edge,c_edge,8)
    assert_current_map(city,"Goldenrod City Regional QA")
    need(outbound==[*r_edge,8,*c_edge] && $map_factory.equal?(factory) &&
         !$game_temp.player_transferring,"A chegada não ocorreu pela conexão PBS original")

    File.binwrite(PHASE,"GOLDENROD_SOUTH_WAYPOINT")
    legs << O.dry_walk(landmark)
    visited=O.position
    need(visited==landmark && legs==[35,7],"Marco seco da rua sul divergente")
    legs << O.dry_walk(c_edge)
    File.binwrite(PHASE,"GOLDENROD_RETURN_R34")
    inbound=O.cross_pbs(scene,c_edge,r_edge,2)
    assert_current_map(route,"Route 34 Regional QA")
    need(inbound==[*c_edge,2,*r_edge] && $map_factory.equal?(factory),
         "A volta não ocorreu pela conexão PBS original")
    legs << O.dry_walk(home)

    audit=O.autosave_audit
    need(legs==[35,7,7,35] && O.position==home &&
         [audit[:steps],audit[:walk],audit[:thresholds],audit[:bumps],audit[:landings]]==[86,86,[],[],[]] &&
         $player.autosave_steps==86 && $stats.distance_walked-distance==86 && $stats.bump_count==bumps &&
         $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
         $player.badges==badges && $bag.quantity(:HM01)==0 && $player.party.empty? &&
         factory.method(:setCurrentMap)==factory_set_current && !pbMapInterpreter.running?,
         "Os passos não foram nativos, algum save mudou ou houve progressão/transferência fora do escopo")
    data=[initial,legs,outbound,visited,inbound,O.position,[audit[:steps],$stats.distance_walked-distance,
                                                          audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_R34_GOLDENROD_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
