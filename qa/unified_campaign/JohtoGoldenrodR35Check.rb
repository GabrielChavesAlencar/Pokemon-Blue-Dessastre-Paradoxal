# Two genuine PBS-border crossings; stop at the National Park gate exterior.
module JohtoGoldenrodR35Check
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"Goldenrod/R35 QA: #{msg}"); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_GOLDENROD_R35_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire da R35 inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.assert_area(id,name,allowed)
    need($game_map.map_id==id && $game_map.name==name && $game_map.events.empty? &&
         ($map_factory.maps.compact.map(&:map_id)-allowed).empty? &&
         !$game_temp.player_transferring,"Mapa não é a origem intacta ou vazou uma terceira rota")
    O.on_foot!
  end

  def self.run(cfg,result)
    token,(city,r35)=decode_config(File.binread(cfg,241))
    home=[city,43,8]; city_edge=[city,32,0]; route_edge=[r35,22,50]; park=[r35,16,19]
    File.binwrite(PHASE,"GOLDENROD_R35_NORTH_ROAD")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !$DEBUG,
         "Ensaio não começa na calçada de Floricultura já comprovada")
    O.start_new
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && $bag.quantity(:SQUIRTBOTTLE)==0,
         "Perfil sintético não está isolado")
    assert_area(city,"Goldenrod City Regional QA",[city,r35])
    start=O.position
    bag=Marshal.dump($bag)
    badges=$player.badges.dup
    distance=$stats.distance_walked
    money=$player.money
    bumps=$stats.bump_count
    factory=$map_factory
    method=factory.method(:setCurrentMap)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(city_edge)]
    File.binwrite(PHASE,"GOLDENROD_R35_AUTHORED_EDGE")
    north=O.cross_pbs(scene,city_edge,route_edge,8)
    assert_area(r35,"Route 35 Regional QA",[city,r35])
    need(north==[*city_edge,8,*route_edge] && $map_factory.equal?(factory),
         "Conexão divergente: deslocamento original é dez tiles")

    File.binwrite(PHASE,"R35_PARK_GATE_EXTERIOR")
    legs << O.dry_walk(park)
    outside=O.position
    need(outside==park && legs==[23,43] && $game_map.events.empty?,
         "Não chegou a pé ao pátio original diante do portão do parque")
    legs << O.dry_walk(route_edge)
    File.binwrite(PHASE,"R35_EXACT_SEAM_RETURN")
    south=O.cross_pbs(scene,route_edge,city_edge,2)
    assert_area(city,"Goldenrod City Regional QA",[city,r35])
    need(south==[*route_edge,2,*city_edge] && $map_factory.equal?(factory),
         "Não retornou pela mesma conexão")

    File.binwrite(PHASE,"GOLDENROD_R35_FLOWER_STREET_RETURN")
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    steps=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[23,43,43,23] && steps==[134,134,134,134] && O.position==home &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]] && $stats.bump_count==bumps,
         "Caminhada/costura mudou: trechos=#{legs.inspect}; passos=#{steps.inspect}")
    need($player.badges==badges && $player.party.empty? && $player.money==money && Marshal.dump($bag)==bag &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count] &&
         factory.method(:setCurrentMap)==method && !pbMapInterpreter.running?,
         "O ensaio criou eventos, recompensas, progressão, saves ou mudou a fábrica")
    data=[start,legs,north,outside,south,O.position,
          [audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_GOLDENROD_R35_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
