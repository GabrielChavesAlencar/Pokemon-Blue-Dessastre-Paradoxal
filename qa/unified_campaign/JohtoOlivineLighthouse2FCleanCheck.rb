# Geometric clean-room 1F/2F reciprocal stair proof, nothing story-related.
module JohtoOlivineLighthouse2FCleanCheck
  O=JohtoOpeningNativeCheck
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  def self.need(ok,msg); O.require!(ok,"Farol 2F QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_LIGHTHOUSE_2F_CONFIG_V1" && ls[3]=="" &&
      ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |i| (800...1000).cover?(i) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !defined?(BlueJohtoJasmine) &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  def self.exterior_tiles
    [[31,32],[33,32]].flat_map { |x,y| [2,1,0].map { |z| $game_map.data[x,y,z] } }
  end

  def self.room(id,label,dims,events,factory)
    m=$game_map
    need(m.map_id==id && m.name==label && [m.width,m.height]==dims && m.tileset_id==26 &&
      m.events.keys.sort==events && !m.metadata.outdoor_map && stock_world? &&
      $map_factory.equal?(factory) && !$game_temp.player_transferring &&
      factory.maps.compact.map(&:map_id)==[id] && !pbMapInterpreter.running?,"Andar proposto fora de QA")
    O.on_foot!
  end

  def self.cross(scene,src,id,door,dst,land,dir)
    ev=$game_map.events.fetch(id)
    need([ev.x,ev.y]==door && ev.trigger==1 && ev.list.map(&:code)==[201,0] &&
      ev.list.first.parameters==[0,dst,*land,dir,0],"Única transferência esperada divergiu")
    x=O.cross(scene,{"source"=>src,"event"=>id,"threshold"=>door,
              "destination"=>dst,"arrival"=>land},dry:true)
    need($game_player.direction==dir,"Direção da transferência divergiu")
    x
  end

  def self.deny(scene,id,stand,dir,blocked,tile)
    pos=[id,*stand]
    steps=O.dry_walk(pos)
    $game_player.turn_generic(dir)
    need($map_factory.getFacingTile(dir,$game_player)==[id,*blocked] &&
         $game_map.data[*blocked,2]==tile && !$game_player.passable?(*stand,dir) &&
         !pbMapInterpreter.running?,"Barreira futura não está fisicamente fechada")
    O.measure_foot_action(:bump,pos) do
      $game_player.move_generic(dir,true)
      need(O.position==pos && $game_player.moving? && $game_player.instance_variable_get(:@bumping)==true,
           "Colisão não produziu tentativa nativa inóqua")
      O.finish_foot_animation
    end
    scene.updateMaps; scene.updateSpritesets; Graphics.update
    need(O.position==pos && !$game_temp.player_transferring && !pbMapInterpreter.running?,
         "Tentativa fechada fez transferência")
    [steps,[*pos,dir,*blocked,0]]
  end

  def self.run(cfg,out)
    token,(c,l,u)=decode(File.binread(cfg,221))
    home=[c,38,36]; lower="Olivine Lighthouse 1F Clean-Room QA"; upper="Olivine Lighthouse 2F Clean-Room QA"
    phase("LIGHTHOUSE_2F_ORIGINAL_FACADE_ENTRY")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Spawn não isolado")
    O.start_new
    factory=$map_factory; tiles=[775,440,441,775,440,441]
    need(O.position==home && $game_map.name=="Olivine North Regional QA" && exterior_tiles==tiles &&
      $game_map.events.keys==[1] && stock_world? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],
      "Ponto de fachada não é o original do candidato 1F.")
    dist=$stats.distance_walked; bumps=$stats.bump_count; wet=$stats.distance_surfed; surf=$stats.surf_count
    bag=Marshal.dump($bag); changes=Marshal.dump($game_switches); badges=$player.badges.dup
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    enter=cross(scene,c,1,[38,35],l,[8,16],8)
    room(l,lower,[17,19],[1,2],factory)
    need($game_map.data[2,3,2]==1092,"Degrau 1F não é a única adaptação esperada")
    legs=[enter["steps"]]

    phase("LIGHTHOUSE_2F_1F_ELEVATOR_STAYS_CLOSED")
    n,lift=deny(scene,l,[8,5],8,[8,4],1993)
    legs<<n

    phase("LIGHTHOUSE_2F_NATIVE_1F_UPSTAIR")
    up=cross(scene,l,2,[2,3],u,[5,4],2)
    room(u,upper,[17,17],[1],factory)
    legs<<up["steps"]

    phase("LIGHTHOUSE_2F_NATIVE_CLOSED_3F_LANDMARKS")
    n,first=deny(scene,u,[12,5],6,[13,5],2289)
    legs<<n
    n,second=deny(scene,u,[12,6],6,[13,6],2297)
    legs<<n

    phase("LIGHTHOUSE_2F_NATIVE_2F_DOWNSTAIR_AND_PORCH")
    down=cross(scene,u,1,[5,3],l,[2,4],2)
    room(l,lower,[17,19],[1,2],factory)
    legs<<down["steps"]
    leave=cross(scene,l,1,[8,17],c,[38,36],2)
    legs<<leave["steps"]
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[1,11,8,8,1,10,19] && stats==[61,58,3,0,0] && O.position==home &&
      $player.autosave_steps==61 && $stats.distance_walked-dist==58 && $stats.bump_count-bumps==3 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:bumps]==[[l,8,5],[u,12,5],[u,12,6]] &&
      audit[:landings].empty? && $game_system.save_count==audit[:save_count] &&
      $game_map.map_id==c && $game_map.events.keys==[1] && exterior_tiles==tiles &&
      $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[c] &&
      !$game_temp.player_transferring && !pbMapInterpreter.running? && stock_world? && $player.party.empty? &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==changes,
      "Volta ou isolamento divergiram: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    record=[home,legs,*[enter,up,down,leave].map { |x| [*x["touched"],*x["arrived"]] },
      lift+first+second,O.position,exterior_tiles,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_LIGHTHOUSE_2F_RESULT_V1",token]+record.map { |x| x.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
