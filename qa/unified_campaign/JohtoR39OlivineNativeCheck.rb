# Original Ecruteak-independent R39/Olivine crossing: observe, do not fire callbacks.
module JohtoR39OlivineNativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"R39/Olivine QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && $PokemonGlobal &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoR39OlivineNativeCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,3)
      value=super
      q.observe(chain,args)
      value
    end
  end

  def self.tracing?; @tracing==true; end

  def self.observe(chain,args)
    locations=chain.map { |p| [p.path,p.lineno,p.base_label] }
    need(locations==@callers && args.size==1 && @entries.size<2,
      "Callback entrou por fora de MapFactory: #{locations.inspect}, #{args.inspect}")
    @entries<<[*args,*O.position]
  end

  def self.decode(raw)
    lines=raw.split(LF,-1)
    need(lines.size==4 && lines[0]=="JOHTO_R39_OLIVINE_CONFIG_V1" && lines[3]=="" &&
      lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.size==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [lines[1],ids]
  end

  def self.map(id,name,shape,factory)
    need($game_map.map_id==id && $game_map.name==name && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==shape && !$game_temp.player_transferring &&
      $map_factory.equal?(factory),"Mapa alterado ou transferência inesperada")
    O.on_foot!
  end

  def self.run(config,result)
    token,(r,o)=decode(File.binread(config,221))
    home=[r,24,8]; edge_r=[r,22,33]; edge_o=[o,22,0]; way=[o,22,16]
    phase("R39_AUTHORED_APRON")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Não é uma rota isolada")
    O.start_new
    factory=$map_factory
    map(r,"Route 39 Regional QA",[46,34],factory)
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
      stock_world? && ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97],
      "Primeira partida não estava limpa")
    badges=$player.badges.dup
    switches=Marshal.dump($game_switches)
    bag=Marshal.dump($bag)
    distance=$stats.distance_walked; bumps=$stats.bump_count
    set=factory.method(:setCurrentMap); enter=factory.method(:setMapChanged)
    sfile,sline=set.source_location
    efile,eline=enter.source_location
    need(sfile && efile==sfile && eline-sline==51 && set.owner==enter.owner && set.owner==factory.class,
      "Métodos stock de MapFactory divergiram")
    step_file,step_line=O::StockStepTrace.instance_method(:trigger).source_location
    @callers=[[step_file,step_line+1,"trigger"],
              [efile,eline+1,"setMapChanged"],[sfile,sline+15,"setCurrentMap"]]
    @entries=[]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    # StockStepTrace must see the native pbOnStepTaken without an extra caller.
    EventHandlers.singleton_class.prepend(EnterTrace)
    O.begin_autosave_audit(0)
    @tracing=true

    phase("R39_NATIVE_SOUTH_APPROACH")
    legs=[O.dry_walk(edge_r)]
    need(legs==[27] && [19,25].all? { |x| !$game_player.passable?(x,33,2) } &&
      !$game_player.passable?(24,0,8) && @entries.empty?,"Trecho/limites R39 divergem")

    phase("R39_OLIVINE_NATIVE_ENTRY_CALLBACK")
    go=O.cross_pbs(scene,edge_r,edge_o,2)
    map(o,"Olivine North Regional QA",[72,70],factory)
    need(go==[*edge_r,2,*edge_o] && @entries==[[r,*edge_o]] &&
      [19,25].all? { |x| !$game_player.passable?(x,0,8) },
      "Olivine não recebeu a chegada exata pelo callback do próprio motor")

    phase("OLIVINE_NATIVE_NORTH_WAYPOINT")
    legs<<O.dry_walk(way)
    visited=O.position
    loaded=factory.maps.compact.map(&:map_id)
    need(visited==way && legs==[27,16] && $game_map.events.empty? &&
      loaded.include?(o) && (loaded-[r,o]).empty? &&
      !$game_player.passable?(22,16,2) && @entries==[[r,*edge_o]],"Marco norte de Olivine não corresponde")
    legs<<O.dry_walk(edge_o)

    phase("OLIVINE_R39_NATIVE_RETURN_CALLBACK")
    back=O.cross_pbs(scene,edge_o,edge_r,8)
    map(r,"Route 39 Regional QA",[46,34],factory)
    need(back==[*edge_o,8,*edge_r] && @entries==[[r,*edge_o],[o,*edge_r]],
      "Volta não chamou o motor uma vez pelo caminho original")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    need(legs==[27,16,16,27] && O.position==home && [audit[:steps],audit[:walk]]==[88,88] &&
      [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]] &&
      $player.autosave_steps==88 && $stats.distance_walked-distance==88 && $stats.bump_count==bumps &&
      $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $player.party.empty? && stock_world? && !$game_temp.player_transferring &&
      @entries==[[r,*edge_o],[o,*edge_r]] && !pbMapInterpreter.running?,
      "Passos, callbacks ou isolamento divergiram: pernas=#{legs.inspect}, contador=#{$player.autosave_steps}")
    O.on_foot!
    stats=[audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    data=[home,legs,go,visited,back,O.position,stats,@entries.flatten]
    File.binwrite(result,(["JOHTO_R39_OLIVINE_RESULT_V1",token]+data.map { |l| l.join(",") }).join(LF)+LF)
  ensure
    @tracing=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
