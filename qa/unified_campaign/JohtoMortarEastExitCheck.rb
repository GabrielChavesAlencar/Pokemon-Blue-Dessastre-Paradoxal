# Original Mt. Mortar east mouth and independent original Route 42 boundary.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoMortarEastExitCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Mt. Mortar Leste QA: #{msg}"); end
  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_MORTAR_EAST_EXIT_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |id| (800...1000).cover?(id) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.check_map(id,inside,factory)
    m=$game_map
    label=inside ? "Mt. Mortar Original Entrance 1F Regional QA" : "Route 42 Regional QA"
    dims=inside ? [110,100] : [82,52]
    tid=inside ? 29 : 28
    need(m.map_id==id && m.name==label && [m.width,m.height]==dims && m.tileset_id==tid &&
      m.events.keys==[1] && m.metadata.outdoor_map==(!inside) && Q.stock_world? &&
      $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[id] &&
      !$game_temp.player_transferring && !pbMapInterpreter.running?,"Recorte do autor mudou")
    O.on_foot!
  end

  def self.tile(x,y)
    [2,1,0].map { |z| $game_map.data[x,y,z] }.reject(&:zero?)
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,241))
    home=[c,76,65]; apron=[r,76,25]; edge=[r,81,31]
    Q.phase("MORTAR_NATIVE_EAST_EXIT_OUTWARD")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoMahogany) && !$DEBUG,"Spawn fora de QA")
    O.start_new
    factory=$map_factory; check_map(c,true,factory)
    need(O.position==home && $player.party.empty? && ($player.autosave_steps||0)==0 &&
         Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97] &&
         tile(76,65)==[384] && tile(76,66)==[697,392] && tile(76,67)==[705,433,384] &&
         !$game_map.passable?(76,67,8,$game_player),"Interior leste fora do recorte")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    distance=$stats.distance_walked; surf=$stats.distance_surfed; uses=$stats.surf_count; bumps=$stats.bump_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0); O.begin_autosave_audit(0)
    enter=Q.cross(scene,c,1,[76,66],r,[76,25],2)
    legs=[enter["steps"]]; check_map(r,false,factory)
    need(O.position==apron && tile(76,24)==[838,96] && tile(76,25)==[96],
         "Saída não chegou à boca leste original")

    Q.phase("MORTAR_NATIVE_R42_EAST_ROAD_EDGE")
    legs<<O.dry_walk(edge)
    need(O.position==edge && tile(81,31)==[384] && O.dry_tile?([81,31]) &&
         $game_map.width==82 && !$game_map.valid?(82,31) &&
         factory.getFacingTile(6,$game_player).nil? && !MapFactoryHelper.hasConnections?(r) &&
         factory.maps.compact.map(&:map_id)==[r],"Limite original não é a margem isolada R42")
    at=[*O.position,*tile(81,31),0,82,31]

    Q.phase("MORTAR_NATIVE_R42_EAST_RECIPROCAL_RETURN")
    back=Q.cross(scene,r,1,[76,24],c,[76,65],8)
    legs<<back["steps"]; check_map(c,true,factory)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[1,11,12] && stats==[24,24,0,0,0] && O.position==home &&
      audit[:landings].empty? && $player.autosave_steps==24 && $stats.distance_walked-distance==24 &&
      $stats.distance_surfed==surf && $stats.surf_count==uses && $stats.bump_count==bumps &&
      $game_system.save_count==audit[:save_count] && $player.party.empty? && $player.badges==badges &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      Q.stock_world? && !defined?(BlueJohtoMahogany),"Caminhada ou isolamento divergiram")
    data=[home,legs,enter["touched"]+enter["arrived"]+[2],at,back["touched"]+back["arrived"]+[8],O.position,stats]
    File.binwrite(out,(["JOHTO_MORTAR_EAST_EXIT_RESULT_V1",token]+data.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
