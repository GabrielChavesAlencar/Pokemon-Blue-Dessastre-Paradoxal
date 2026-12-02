# Native shifted dry crossing on donor terrain; no NPC, warp or story phase.
module JohtoR38R39NativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"R38/R39 QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && $PokemonGlobal &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  def self.decode(raw)
    lines=raw.split(LF,-1)
    need(lines.size==4 && lines[0]=="JOHTO_R38_R39_CONFIG_V1" && lines[3]=="" &&
      lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.size==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [lines[1],ids]
  end

  def self.map(id,name,shape,factory)
    need($game_map.map_id==id && $game_map.name==name && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==shape && !$game_temp.player_transferring &&
      $map_factory.equal?(factory),"Mapa já alterado ou transferência inesperada")
    O.on_foot!
  end

  def self.run(config,result)
    token,(r38,r39)=decode(File.binread(config,221))
    home=[r38,24,20]; edge38=[r38,21,38]; edge39=[r39,24,0]; way=[r39,24,8]
    phase("R38_AUTHORED_APRON")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,
      "Não é uma rota isolada")
    O.start_new
    factory=$map_factory
    map(r38,"Route 38 Regional QA",[98,39],factory)
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
      stock_world? && ($player.autosave_steps||0)==0 &&
      !$game_switches[96] && !$game_switches[97],"A primeira partida não estava limpa")
    badges=$player.badges.dup
    switches=Marshal.dump($game_switches)
    bag=Marshal.dump($bag)
    distance=$stats.distance_walked; bumps=$stats.bump_count
    native=factory.method(:setCurrentMap).source_location
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    phase("R38_NATIVE_APPROACH")
    legs=[O.dry_walk(edge38)]
    need(legs==[21] && [17,25].all? { |x| !$game_player.passable?(x,38,2) } &&
      !$game_player.pbFacingTerrainTag(2).can_surf && !pbMapInterpreter.running?,"Trecho ou limites de R38 divergem")

    phase("R38_R39_NATIVE_SHIFTED_CROSSING")
    outbound=O.cross_pbs(scene,edge38,edge39,2)
    map(r39,"Route 39 Regional QA",[46,34],factory)
    need(outbound==[*edge38,2,*edge39] &&
      [20,28].all? { |x| !$game_player.passable?(x,0,8) } &&
      !$game_player.passable?(22,33,2),
      "Chegada deslocada ou bloqueio do limite não montado de Olivine divergiu")

    phase("R39_NATIVE_DRY_WAYPOINT")
    legs<<O.dry_walk(way)
    visited=O.position
    need(visited==way && legs==[21,12] && $game_map.events.empty? &&
      factory.maps.compact.map(&:map_id).uniq.sort==[r38,r39].sort,"Marco seco de R39 não corresponde")
    legs<<O.dry_walk(edge39)

    phase("R39_R38_NATIVE_SHIFTED_RETURN")
    inbound=O.cross_pbs(scene,edge39,edge38,8)
    map(r38,"Route 38 Regional QA",[98,39],factory)
    need(inbound==[*edge39,8,*edge38],"Volta não usou o mesmo deslocamento")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    need(legs==[21,12,12,21] && O.position==home && audit[:steps]==68 && audit[:walk]==68 &&
      audit[:thresholds].empty? && audit[:landings].empty? && audit[:bumps].empty? &&
      $player.autosave_steps==68 && $stats.distance_walked-distance==68 && $stats.bump_count==bumps &&
      $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $player.party.empty? && stock_world? && !$game_temp.player_transferring &&
      factory.method(:setCurrentMap).source_location==native && !pbMapInterpreter.running?,
      "Passos, retorno ou isolamento divergiram: pernas=#{legs.inspect}, contador=#{$player.autosave_steps}")
    O.on_foot!
    stats=[audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    data=[home,legs,outbound,visited,inbound,O.position,stats]
    File.binwrite(result,(["JOHTO_R38_R39_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
