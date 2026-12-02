# Original native Mahogany/Route 43 border, QA-only binding of the authored callback.
module JohtoMahoganyR43ArrivalCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  SCRIPT="Data/blue-johto-ecruteak-r42-story.rb".freeze
  LF=10.chr.freeze
  MESSAGES=["Route 43: a trilha ao norte leva ao Lake of Rage."].freeze
  def self.need(ok,msg); O.require!(ok,"Mahogany/R43 QA: #{msg}"); end
  def self.phase(p); File.binwrite(PHASE,p); end
  def self.tracing?; @tracing==true; end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoMahoganyR43ArrivalCheck
      q.need(args.empty? && q::MESSAGES.include?(msg),"Mensagem não é da fonte de chegada")
      q.messages<<msg
      nil
    end
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoMahoganyR43ArrivalCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,3)
      result=super
      q.observe(chain,args)
      result
    end
  end

  def self.observe(chain,args)
    native=chain.map { |p| [p.path,p.lineno,p.base_label] }
    record=[*args,*O.position]
    expected=@expected_entries[@entries.length]
    need(native==@callers && args.length==1 && expected && record==expected,
      "Chegada fora de MapFactory ou mapa errado: #{record.inspect}, #{native.inspect}")
    @entries<<record
    return unless record[1]==@city
    hit=@method.call
    need(hit==true || hit==false,"A fonte não retornou booleano")
    @outcomes<<(hit ? 1 : 0)
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_MAHOGANY_R43_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |x| (800...1000).cover?(x) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.map(id,name,size,factory)
    need($game_map.map_id==id && $game_map.name==name && [$game_map.width,$game_map.height]==size &&
       $game_map.events.empty? && $map_factory.equal?(factory) && !$game_temp.player_transferring,
       "Mapa original ou factory trocado")
    O.on_foot!
  end

  def self.run(config,result)
    token,(c,r)=decode(File.binread(config,241)); @city=r
    home=[c,5,31]; from=[c,22,0]; to=[r,22,47]; walk=[r,22,42]
    phase("MAHOGANY_R43_NATIVE_ORIGINAL_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
       !defined?(BlueRegions) && !defined?(BlueJohtoMahogany) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    j=BlueJohtoMahogany
    @method=j.method(:route43)
    need(@method.owner==j.singleton_class && @method.receiver.equal?(j) && @method.parameters.empty? &&
      File.realpath(@method.source_location[0])==File.realpath(SCRIPT),"Callback original não pinado")
    j.singleton_class.prepend(StoryUI)
    @messages=[]; @entries=[]; @outcomes=[]
    @expected_entries=[[c,*to],[r,*from]]*3
    O.start_new
    factory=$map_factory
    map(c,"Mahogany Original West Regional QA",[47,52],factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
      !$game_switches[96] && !$game_switches[97],"Novo jogo não isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio esperado")
    empty=Marshal.dump(state)
    bag=Marshal.dump($bag); changes=Marshal.dump($game_switches); badges=$player.badges.dup
    steps=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.distance_surfed; swims=$stats.surf_count
    set,enter=factory.method(:setCurrentMap),factory.method(:setMapChanged)
    sf,sl=set.source_location; ef,el=enter.source_location
    sw,swl=O::StockStepTrace.instance_method(:trigger).source_location
    need(sf && ef==sf && el-sl==51 && set.owner==enter.owner && set.owner==factory.class,
        "MapFactory não é a origem stock")
    @callers=[[sw,swl+1,"trigger"],[ef,el+1,"setMapChanged"],[sf,sl+15,"setCurrentMap"]]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace)
    O.begin_autosave_audit(0); @tracing=true
    legs=[O.dry_walk(from)]
    need(legs==[62] && @entries.empty? && Marshal.dump(state)==empty &&
         $game_map.data[22,0,0]==96 && $game_map.metadata.outdoor_map,"Via norte de Mahogany mudou antes da borda")

    phase("MAHOGANY_R43_NATIVE_COLD_STORY_REFUSAL")
    O.cross_pbs(scene,from,to,8)
    map(r,"Route 43 Original South Regional QA",[47,48],factory)
    need(@outcomes==[0] && @messages.empty? && Marshal.dump(state)==empty,
          "Chegada narrativa sem o marcador anterior")
    O.cross_pbs(scene,to,from,2)
    map(c,"Mahogany Original West Regional QA",[47,52],factory)
    need(flags.empty? && Marshal.dump(state)==empty && @entries.size==2,"Controle frio mudou estado")
    flags["mahogany_visited"]=true # Exact V77 receipt only.
    expected=Marshal.load(Marshal.dump(state)); expected["johto_pilot"]["route43_visited"]=true

    phase("MAHOGANY_R43_NATIVE_AUTHORED_ARRIVAL")
    O.cross_pbs(scene,from,to,8)
    map(r,"Route 43 Original South Regional QA",[47,48],factory)
    need(@outcomes==[0,1] && state==expected && @messages==MESSAGES && $game_map.metadata.outdoor_map &&
         $game_map.data[22,47,0]==96,"Route 43 não executou a fonte pinada na borda")
    legs<<O.dry_walk(walk); mark=O.position
    need(mark==walk && $game_map.data[22,42,0]==116,"A via nativa da rota divergiu")
    legs<<O.dry_walk(to)
    O.cross_pbs(scene,to,from,2)
    map(c,"Mahogany Original West Regional QA",[47,52],factory)
    phase("MAHOGANY_R43_NATIVE_REPEAT_AND_RETURN")
    O.cross_pbs(scene,from,to,8)
    need(@outcomes==[0,1,0] && state==expected && @messages==MESSAGES,"Reentrada duplicou progresso")
    O.cross_pbs(scene,to,from,2)
    map(c,"Mahogany Original West Regional QA",[47,52],factory)
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[62,5,5,62] && stats==[140,140,0,0,0] && @entries==@expected_entries &&
      @outcomes==[0,1,0] && @messages==MESSAGES && O.position==home && audit[:landings].empty? &&
      $player.autosave_steps==140 && $stats.distance_walked-steps==140 && $stats.bump_count==bumps &&
      $stats.distance_surfed==surf && $stats.surf_count==swims &&
      $game_system.save_count==audit[:save_count] && $player.badges==badges && Marshal.dump($bag)==bag &&
      Marshal.dump($game_switches)==changes && $player.party.empty? && $PokemonGlobal.blue_regions.equal?(state) &&
      state==expected && BlueRegions.local_achievements(state,"JOHTO").empty? &&
      !flags.key?("lake_of_rage_visited") && !pbMapInterpreter.running?,"Retorno, recorte ou contadores divergiram")
    O.on_foot!
    bits=%w[mahogany_visited route43_visited lake_of_rage_visited].map { |x| flags[x] ? 1 : 0 }
    data=[home,legs,mark,@entries.flatten,@outcomes,bits,[@messages.size,BlueRegions.local_achievements(state,"JOHTO").size],O.position,stats]
    File.binwrite(result,(["JOHTO_MAHOGANY_R43_RESULT_V1",token]+data.map { |x| x.join(",") }).join(LF)+LF)
  ensure
    @tracing=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
