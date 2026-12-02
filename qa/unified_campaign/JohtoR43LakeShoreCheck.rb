# Original R43 and Lake dry topology; stock callbacks observed without story binding.
module JohtoR43LakeShoreCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"R43/Lake of Rage QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoMahogany) && $PokemonGlobal &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoR43LakeShoreCheck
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
    need(lines.size==4 && lines[0]=="JOHTO_R43_LAKE_SHORE_CONFIG_V1" && lines[3]=="" &&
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
    token,(r,l)=decode(File.binread(config,221))
    home=[r,22,42]; edge_r=[r,25,0]; edge_l=[l,46,69]; shore=[l,47,50]
    phase("R43_LAKE_NATIVE_ORIGINAL_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoMahogany) && !$DEBUG,"Não é uma rota isolada")
    O.start_new
    factory=$map_factory
    map(r,"Route 43 Original South Regional QA",[47,48],factory)
    need(O.position==home && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
      stock_world? && ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97] &&
      $game_map.metadata.outdoor_map,"Primeira partida não estava limpa")
    badges=$player.badges.dup; switches=Marshal.dump($game_switches); bag=Marshal.dump($bag)
    distance=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.distance_surfed; swims=$stats.surf_count
    set=factory.method(:setCurrentMap); enter=factory.method(:setMapChanged)
    sfile,sline=set.source_location; efile,eline=enter.source_location
    need(sfile && efile==sfile && eline-sline==51 && set.owner==enter.owner && set.owner==factory.class,
      "Métodos stock de MapFactory divergiram")
    step_file,step_line=O::StockStepTrace.instance_method(:trigger).source_location
    @callers=[[step_file,step_line+1,"trigger"],
              [efile,eline+1,"setMapChanged"],[sfile,sline+15,"setCurrentMap"]]
    @entries=[]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace)
    O.begin_autosave_audit(0)
    @tracing=true

    legs=[O.dry_walk(edge_r)]
    need(legs==[59] && O.position==edge_r && $game_map.data[25,0,0]==396 &&
         @entries.empty?,"Via original não chegou à fronteira seca")

    phase("R43_LAKE_NATIVE_OFFSET_BORDER")
    go=O.cross_pbs(scene,edge_r,edge_l,8)
    map(l,"Lake of Rage Original South Regional QA",[96,70],factory)
    need(go==[*edge_r,8,*edge_l] && @entries==[[r,*edge_l]] &&
         $game_map.data[46,69,0]==396 && $game_map.metadata.outdoor_map,
         "Lago não recebeu a chegada stock com offset 21")

    phase("LAKE_NATIVE_DRY_BANK_STILLWATER_VIEW")
    legs<<O.dry_walk(shore)
    $game_player.turn_generic(8)
    facing=factory.getFacingTile(8,$game_player)
    tag=$game_player.pbFacingTerrainTag
    loaded=factory.maps.compact.map(&:map_id)
    need(O.position==shore && legs==[59,20] && $game_map.events.empty? &&
      loaded.include?(l) && (loaded-[r,l]).empty? && O.dry_tile?([47,50]) &&
      $game_map.data[47,50,0]==396 && facing==[l,47,49] && $game_map.data[47,49,0]==316 &&
      tag.id==:StillWater && tag.id_number==6 && tag.can_surf_freely &&
      !$PokemonGlobal.surfing && $stats.distance_surfed==surf && $stats.surf_count==swims &&
      @entries==[[r,*edge_l]],"Não é a margem seca olhando o lago")
    view=[*O.position,$game_player.direction,*facing[1,2],tag.id_number]
    legs<<O.dry_walk(edge_l)

    phase("LAKE_R43_NATIVE_RECIPROCAL_RETURN")
    back=O.cross_pbs(scene,edge_l,edge_r,2)
    map(r,"Route 43 Original South Regional QA",[47,48],factory)
    need(back==[*edge_l,2,*edge_r] && @entries==[[r,*edge_l],[l,*edge_r]],
      "Volta não chamou o motor uma vez pelo caminho original")
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    need(legs==[59,20,20,59] && O.position==home && [audit[:steps],audit[:walk]]==[160,160] &&
      [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]] &&
      $player.autosave_steps==160 && $stats.distance_walked-distance==160 && $stats.bump_count==bumps &&
      $stats.distance_surfed==surf && $stats.surf_count==swims &&
      $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $player.party.empty? && stock_world? && !$game_temp.player_transferring &&
      @entries==[[r,*edge_l],[l,*edge_r]] && !pbMapInterpreter.running?,
      "Passos, callbacks ou isolamento divergiram: pernas=#{legs.inspect}, contador=#{$player.autosave_steps}")
    O.on_foot!
    stats=[audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    data=[home,legs,go,view,back,O.position,stats,@entries.flatten]
    File.binwrite(result,(["JOHTO_R43_LAKE_SHORE_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @tracing=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
