# Author Olivine/R40 dry seam; no boarding or sea movement.
module JohtoOlivineR40ShoreCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"Olivine/R40 QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && $PokemonGlobal &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoOlivineR40ShoreCheck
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
    need(lines.size==4 && lines[0]=="JOHTO_OLIVINE_R40_SHORE_CONFIG_V1" && lines[3]=="" &&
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
    token,(c,r)=decode(File.binread(config,221))
    home=[c,22,16]; ce=[c,0,32]; re=[r,47,32]; shore=[r,47,35]; water=[47,36]
    phase("OLIVINE_R40_AUTHORED_WAYPOINT")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início não é o cenário isolado")
    O.start_new
    factory=$map_factory
    map(c,"Olivine North Regional QA",[72,70],factory)
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
      stock_world? && ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97],
      "Primeira partida não estava limpa")
    badges=$player.badges.dup; switches=Marshal.dump($game_switches); bag=Marshal.dump($bag)
    distance=$stats.distance_walked; bumps=$stats.bump_count; swims=$stats.surf_count
    wet=$stats.distance_surfed
    set=factory.method(:setCurrentMap); enter=factory.method(:setMapChanged)
    sfile,sline=set.source_location; efile,eline=enter.source_location
    need(sfile && efile==sfile && eline-sline==51 && set.owner==enter.owner && set.owner==factory.class,
      "Métodos stock de MapFactory divergiram")
    step_file,step_line=O::StockStepTrace.instance_method(:trigger).source_location
    @callers=[[step_file,step_line+1,"trigger"],[efile,eline+1,"setMapChanged"],[sfile,sline+15,"setCurrentMap"]]
    @entries=[]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace)
    O.begin_autosave_audit(0)
    @tracing=true

    phase("OLIVINE_R40_DRY_APPROACH")
    legs=[O.dry_walk(ce)]
    need(legs==[56] && !$game_player.passable?(0,30,4) && @entries.empty?,
      "Rota seca ou borda norte divergiu")
    phase("OLIVINE_R40_NATIVE_DRY_CROSS")
    go=O.cross_pbs(scene,ce,re,4)
    map(r,"Route 40 Dry Shore Regional QA",[48,78],factory)
    need(go==[*ce,4,*re] && @entries==[[c,*re]] && !$game_player.passable?(47,30,6),
      "Entrada não usou a conexão autoral seca")

    phase("R40_NATIVE_DRY_FACING_WATER")
    legs<<O.dry_walk(shore)
    counters=[$stats.distance_walked,$player.autosave_steps,$stats.bump_count,$stats.surf_count,$stats.distance_surfed]
    $game_player.turn_generic(2)
    plane=$map_factory.getFacingTile($game_player.direction,$game_player)
    tag=$game_player.pbFacingTerrainTag
    pass=$game_player.passable?(47,35,2)
    need(O.position==shore && $game_player.direction==2 && plane==[r,*water] &&
      tag.can_surf_freely && !pass && !$game_player.moving? && !$game_player.jumping? &&
      [$stats.distance_walked,$player.autosave_steps,$stats.bump_count,$stats.surf_count,$stats.distance_surfed]==counters &&
      @entries==[[c,*re]],"Ponto da margem, direção ou recusa seca divergiram")
    O.on_foot!
    witness=[*O.position,$game_player.direction,*plane[1,2],tag.can_surf_freely ? 1 : 0,pass ? 1 : 0]
    legs<<O.dry_walk(re)

    phase("R40_OLIVINE_NATIVE_DRY_RETURN")
    back=O.cross_pbs(scene,re,ce,6)
    map(c,"Olivine North Regional QA",[72,70],factory)
    need(back==[*re,6,*ce] && @entries==[[c,*re],[r,*ce]],"Volta não chamou o motor pela costura original")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    swim_delta=[$stats.surf_count-swims,$stats.distance_surfed-wet]
    need(legs==[56,3,3,56] && O.position==home && [audit[:steps],audit[:walk]]==[120,120] &&
      [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]] &&
      $player.autosave_steps==120 && $stats.distance_walked-distance==120 && $stats.bump_count==bumps && swim_delta==[0,0] &&
      $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $player.party.empty? && stock_world? && !$game_temp.player_transferring &&
      (factory.maps.compact.map(&:map_id)-[c,r]).empty? && @entries==[[c,*re],[r,*ce]] && !pbMapInterpreter.running?,
      "Retorno, contadores ou isolamento divergiram: pernas=#{legs.inspect}, contador=#{$player.autosave_steps}")
    O.on_foot!
    stats=[audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    data=[home,legs,go,witness,back,O.position,stats,@entries.flatten,swim_delta]
    File.binwrite(result,(["JOHTO_OLIVINE_R40_SHORE_RESULT_V1",token]+data.map { |v| v.join(",") }).join(LF)+LF)
  ensure
    @tracing=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
