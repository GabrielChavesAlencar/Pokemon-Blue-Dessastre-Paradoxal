# Clean-room 1F geometric trial, no imported map, upper warps or story.
module JohtoOlivineLighthouse1FCleanCheck
  O=JohtoOpeningNativeCheck
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ROOM="Olivine Lighthouse 1F Clean-Room QA".freeze
  def self.need(ok,msg); O.require!(ok,"Farol 1F QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_1F_CONFIG_V1" && ls[3]=="" &&
      ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |i| (800...1000).cover?(i) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !defined?(BlueJohtoJasmine) &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  def self.stairs
    [[31,32],[33,32]].flat_map { |x,y| [2,1,0].map { |z| $game_map.data[x,y,z] } }
  end

  def self.cross(scene,src,door,dst,arrival,dir)
    ev=$game_map.events.fetch(1)
    need([ev.x,ev.y]==door && ev.trigger==1 && ev.list.map(&:code)==[201,0] &&
      ev.list.first.parameters==[0,dst,*arrival,dir,0],"Soleira QA não é o par limitado")
    result=O.cross(scene,{"source"=>src,"event"=>1,"threshold"=>door,
               "destination"=>dst,"arrival"=>arrival},dry:true)
    need($game_player.direction==dir,"Orientação da soleira divergente")
    result
  end

  def self.closed(scene,room,stand,blocked,top_tile)
    here=[room,*stand]
    steps=O.dry_walk(here)
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[room,*blocked] &&
         $game_map.data[*blocked,2]==top_tile && !$game_player.passable?(*stand,8) &&
         $game_map.events.keys==[1] && !pbMapInterpreter.running?,
         "A posição superior não continua sendo barreira física")
    O.measure_foot_action(:bump,here) do
      $game_player.move_generic(8,true)
      need(O.position==here && $game_player.moving? && $game_player.instance_variable_get(:@bumping)==true,
           "A barreira não produziu colisão nativa")
      O.finish_foot_animation
    end
    scene.updateMaps; scene.updateSpritesets; Graphics.update
    need(O.position==here && !$game_temp.player_transferring && !pbMapInterpreter.running?,
         "Barreira causou transição ou acionou evento")
    [steps,[*here,8,*blocked,0]]
  end

  def self.run(cfg,result)
    token,(c,r)=decode(File.binread(cfg,221))
    home=[c,38,36]
    phase("LIGHTHOUSE_1F_ORIGINAL_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Spawn não isolado")
    O.start_new
    outer=$game_map; factory=$map_factory
    tiles=[775,440,441,775,440,441]
    need(O.position==home && outer.name=="Olivine North Regional QA" && [outer.width,outer.height]==[72,70] &&
      stairs==tiles && outer.events.keys==[1] && stock_world? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Fachada não preservou o candidato da escada")
    distance=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)

    phase("LIGHTHOUSE_1F_NATIVE_CLEAN_ROOM_ENTRY")
    into=cross(scene,c,[38,35],r,[8,16],8)
    inside=$game_map
    need(O.position==[r,8,16] && inside.name==ROOM &&
       [inside.width,inside.height,inside.tileset_id]==[17,19,26] && inside.events.keys==[1] &&
       !inside.metadata.outdoor_map && stock_world?,"1F não é proposta isolada e sem atores")
    legs=[into["steps"]]

    phase("LIGHTHOUSE_1F_NATIVE_CLOSED_UPPER_ACCESS")
    n,stair=closed(scene,r,[2,4],[2,3],2297)
    legs<<n
    n,lift=closed(scene,r,[8,5],[8,4],1993)
    legs<<n

    phase("LIGHTHOUSE_1F_NATIVE_RETURN_TO_PORCH")
    away=cross(scene,r,[8,17],c,[38,36],2)
    legs<<away["steps"]
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[1,18,7,12] && stats==[40,38,2,0,0] && O.position==home &&
      $player.autosave_steps==40 && $stats.distance_walked-distance==38 && $stats.bump_count-bumps==2 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:bumps]==[[r,2,4],[r,8,5]] &&
      audit[:landings].empty? && $game_system.save_count==audit[:save_count] &&
      $game_map.map_id==c && $game_map.events.keys==[1] && stairs==tiles && $map_factory.equal?(factory) &&
      factory.maps.compact.map(&:map_id)==[c] && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && stock_world? && $player.party.empty? && $player.badges==badges &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches,"Volta, barreiras, passos ou estado divergiram")
    O.on_foot!
    proof=[home,legs,[*into["touched"],*into["arrived"]],stair+lift,
      [*away["touched"],*away["arrived"]],O.position,stairs,stats]
    File.binwrite(result,(["JOHTO_OLIVINE_LIGHTHOUSE_1F_RESULT_V1",token]+proof.map { |x| x.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
