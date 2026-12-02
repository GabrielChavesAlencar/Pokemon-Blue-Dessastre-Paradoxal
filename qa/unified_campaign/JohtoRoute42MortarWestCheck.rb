# Original R42 and author Mt. Mortar 1F geometry, western portal only.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoRoute42MortarWestCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  def self.need(ok,msg); O.require!(ok,"Mt. Mortar Oeste QA: #{msg}"); end
  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_MORTAR_WEST_CONFIG_V1" && ls[3]=="" &&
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
    token,(r,c)=decode(File.binread(cfg,241))
    home=[r,15,26]; apron=[r,29,24]; start=[c,26,65]; arch=[c,40,52]
    Q.phase("MORTAR_WEST_R42_DRY_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoMahogany) && !$DEBUG,"Spawn fora de QA")
    O.start_new
    factory=$map_factory; check_map(r,false,factory)
    need(O.position==home && $player.party.empty? && ($player.autosave_steps||0)==0 &&
         Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] && !$game_switches[97],"Novo jogo não isolado")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    distance=$stats.distance_walked; surf=$stats.distance_surfed; uses=$stats.surf_count; bumps=$stats.bump_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0); O.begin_autosave_audit(0)
    legs=[O.dry_walk(apron)]
    need(legs==[16] && tile(29,23)==[838,396] && tile(29,24)==[116] &&
         $map_factory.getFacingTile(8,$game_player)==[r,29,23],"Boca ocidental não corresponde")

    Q.phase("MORTAR_WEST_NATIVE_RECIPROCAL_1F_DOOR")
    enter=Q.cross(scene,r,1,[29,23],c,[26,65],8)
    legs<<enter["steps"]; check_map(c,true,factory)
    frame=[26,67]
    need(O.position==start && tile(26,65)==[384] && tile(26,66)==[697,392] &&
      tile(*frame)==[705,433,384] && !$game_map.passable?(frame[0],frame[1],8,$game_player) &&
      $game_map.events.fetch(1).x==26 && $game_map.events.fetch(1).y==66,
      "Moldura deve permanecer sólida; só a borda interna recebe a volta")
    Q.phase("MORTAR_WEST_ORIGINAL_FIRST_BACK_ARCH")
    legs<<O.dry_walk(arch)
    need(O.position==arch && tile(40,52)==[590,392] && tile(39,52).first==589 &&
         tile(41,52).first==591 && $game_map.events.keys==[1] && !pbMapInterpreter.running?,
         "Arco original não foi alcançado ou há portal adiante")
    at=[*O.position,*tile(40,52)]

    Q.phase("MORTAR_WEST_NATIVE_PATH_RETURN")
    back=Q.cross(scene,c,1,[26,66],r,[29,24],2)
    legs<<back["steps"]; check_map(r,false,factory)
    need(O.position==apron && tile(29,23)==[838,396],"Volta não saiu na mesma boca")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[16,1,27,28,16] && stats==[88,88,0,0,0] && O.position==home &&
      audit[:landings].empty? && $player.autosave_steps==88 && $stats.distance_walked-distance==88 &&
      $stats.distance_surfed==surf && $stats.surf_count==uses && $stats.bump_count==bumps &&
      $game_system.save_count==audit[:save_count] && $player.party.empty? && $player.badges==badges &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      Q.stock_world? && !defined?(BlueJohtoMahogany),"Caminhada ou isolamento divergiram")
    data=[home,legs,enter["touched"]+enter["arrived"]+[8],at,back["touched"]+back["arrived"]+[2],O.position,stats]
    File.binwrite(out,(["JOHTO_MORTAR_WEST_RESULT_V1",token]+data.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
