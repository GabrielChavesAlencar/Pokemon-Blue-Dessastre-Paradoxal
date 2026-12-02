# Engine proof of a disposable two-tile candidate, not original lighthouse access.
module JohtoOlivineLighthouseStairCheck
  O=JohtoOpeningNativeCheck
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  def self.need(ok,msg); O.require!(ok,"Olivine escada QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_STAIR_CONFIG_V1" && ls[3]=="" &&
      ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    id=O.integers(ls[2],1).first
    need((800...1000).cover?(id),"Mapa fora de QA")
    [ls[1],id]
  end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !defined?(BlueJohtoJasmine) &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  def self.stairs
    g=$game_map
    [[31,32],[33,32]].flat_map { |x,y| [2,1,0].map { |z| g.data[x,y,z] } }
  end

  def self.walk_stairs(city,from,dir,xs,legs,positions)
    need(O.position==[city,from,32] && $game_map.events.empty?,"Início da escada não é físico")
    xs.each do |x|
      here=O.position
      need(O.dry_tile?([x,32]) && $game_player.passable?(*here[1,2],dir),"Degrau não é passável no motor")
      O.step(dir)
      O.on_foot!
      need(O.position==[city,x,32] && !pbMapInterpreter.running?,"Degrau físico não alcançado")
      legs<<1
      positions.concat(O.position)
    end
  end

  def self.run(cfg,result)
    token,city=decode(File.binread(cfg,221))
    home=[city,22,16]; west=[city,30,32]; east=[city,34,32]; porch=[city,38,36]
    phase("OLIVINE_LIGHTHOUSE_STAIR_CANDIDATE_SPAWN")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Spawn não é isolado")
    O.start_new
    g=$game_map; factory=$map_factory
    expected_tiles=[775,440,441,775,440,441]
    need(O.position==home && stock_world? && g.name=="Olivine North Regional QA" && g.events.empty? &&
      [g.width,g.height]==[72,70] && stairs==expected_tiles && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Mapa inicial não é o candidato limitado de Olivine")
    distance=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    old_bag=Marshal.dump($bag); old_switches=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    positions=[]

    phase("OLIVINE_LIGHTHOUSE_NATIVE_STAIR_EAST")
    legs=[O.dry_walk(west)]
    need(legs==[46],"Entrada oeste não percorreu a cidade original")
    walk_stairs(city,30,6,[31,32,33,34],legs,positions)

    phase("OLIVINE_LIGHTHOUSE_NATIVE_ORIGINAL_PORCH")
    legs<<O.dry_walk(porch)
    $game_player.turn_generic(8)
    ahead=factory.getFacingTile(8,$game_player)
    need(O.position==porch && $game_player.direction==8 && ahead==[city,38,35] &&
      O.dry_tile?([38,36]) && g.events.empty? && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring && legs==[46,1,1,1,1,8],
      "Não alcançou fachada original do Farol ou tentou entrar")
    frontage=[*O.position,8,*ahead[1,2]]

    phase("OLIVINE_LIGHTHOUSE_NATIVE_STAIR_WEST")
    legs<<O.dry_walk(east)
    walk_stairs(city,34,4,[33,32,31,30],legs,positions)
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[46,1,1,1,1,8,8,1,1,1,1,46] && stats==[116,116,0,0] && O.position==home &&
      $player.autosave_steps==116 && $stats.distance_walked-distance==116 &&
      $stats.bump_count==bumps && $stats.surf_count==surf && $stats.distance_surfed==wet &&
      audit[:bumps].empty? && audit[:landings].empty? && $game_system.save_count==audit[:save_count] &&
      $game_map.equal?(g) && $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[city] &&
      $game_map.events.empty? && stairs==expected_tiles && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && stock_world? && $player.party.empty? && $player.badges==badges &&
      Marshal.dump($bag)==old_bag && Marshal.dump($game_switches)==old_switches,
      "Retorno alterou dados ou trajeto: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    proof=[home,legs,positions,frontage,O.position,stairs,stats]
    File.binwrite(result,(["JOHTO_OLIVINE_LIGHTHOUSE_STAIR_RESULT_V1",token]+proof.map { |x| x.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
