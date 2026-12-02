# Native original borders drive two genuine Johto story methods, via QA binding only.
module JohtoR39OlivineStoryCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  SCRIPT="Data/blue-johto-cianwood-chuck-qa.rb".freeze
  LF=10.chr.freeze
  MESSAGES=["Rota 39: o farol de Olivine ja pode ser visto ao longe.",
            "Bem-vindo a Olivine! Ha algo errado com o Pokemon do farol."].freeze
  def self.need(ok,msg); O.require!(ok,"R39/Olivine história QA: #{msg}"); end
  def self.phase(p); File.binwrite(PHASE,p); end
  def self.tracing?; @tracing==true; end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoR39OlivineStoryCheck
      q.need(args.empty? && q::MESSAGES.include?(msg),"Mensagem não é da fonte de chegada")
      q.messages<<msg
      nil
    end
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoR39OlivineStoryCheck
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
    code=@policy[record[1]]
    return unless code
    hit=@methods.fetch(code).call
    need(hit==true || hit==false,"A fonte não retornou booleano")
    @outcomes<<[code,hit ? 1 : 0]
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_R39_OLIVINE_STORY_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |x| (800...1000).cover?(x) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.map(id,name,size,factory)
    need($game_map.map_id==id && $game_map.name==name && [$game_map.width,$game_map.height]==size &&
       $game_map.events.empty? && $map_factory.equal?(factory) && !$game_temp.player_transferring,
       "Mapa original ou factory trocado")
    O.on_foot!
  end

  def self.run(config,result)
    token,(h,r,o)=decode(File.binread(config,241))
    home=[h,24,20]; a=[h,21,38]; b=[r,24,0]; wayr=[r,24,8]; c=[r,22,33]; d=[o,22,0]; wayo=[o,22,16]
    phase("R38_OLIVINE_ARRIVAL_COLD_CONTROL")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
       !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    j=BlueJohtoOlivineCianwood
    @methods={1=>j.method(:route39),2=>j.method(:olivine_arrive)}
    need(@methods.values.all? { |m| m.owner==j.singleton_class && m.parameters.empty? &&
      File.realpath(m.source_location[0])==File.realpath(SCRIPT) },"Callbacks originais não pinados")
    j.singleton_class.prepend(StoryUI)
    @messages=[]; @entries=[]; @outcomes=[]
    @expected_entries=[[h,*b],[r,*d],[o,*c],[r,*d],[o,*c],[r,*a]]
    @policy={r=>1,o=>2}
    O.start_new
    factory=$map_factory
    map(h,"Route 38 Regional QA",[98,39],factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
      !$game_switches[96] && !$game_switches[97],"Novo jogo não isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio esperado")
    empty=Marshal.dump(state)
    cold=@methods.values.map(&:call)
    need(cold==[false,false] && @messages.empty? && Marshal.dump(state)==empty,
      "Callbacks frios progrediram sem pré-condição")
    flags["route38_visited"]=true # Exact earlier V44 proven receipt; no other seed.
    expected=Marshal.load(Marshal.dump(state))
    expected["johto_pilot"].merge!({"route39_visited"=>true,"olivine_visited"=>true})
    bag=Marshal.dump($bag); changes=Marshal.dump($game_switches); badges=$player.badges.dup
    steps=$stats.distance_walked; bumps=$stats.bump_count
    set,enter=factory.method(:setCurrentMap),factory.method(:setMapChanged)
    sf,sl=set.source_location; ef,el=enter.source_location
    sw,swl=O::StockStepTrace.instance_method(:trigger).source_location
    need(sf && ef==sf && el-sl==51 && set.owner==enter.owner && set.owner==factory.class,
        "MapFactory não é a origem stock")
    @callers=[[sw,swl+1,"trigger"],[ef,el+1,"setMapChanged"],[sf,sl+15,"setCurrentMap"]]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace)
    O.begin_autosave_audit(0); @tracing=true

    phase("R38_NATIVE_TO_R39_STORY")
    legs=[O.dry_walk(a)]
    need(legs==[21] && @entries.empty? && flags=={"route38_visited"=>true},"R38 alterou história antes da borda")
    O.cross_pbs(scene,a,b,2)
    map(r,"Route 39 Regional QA",[46,34],factory)
    need(@outcomes==[[1,1]] && flags=={"route38_visited"=>true,"route39_visited"=>true},
      "R39 não registrou chegada nativa única")
    legs<<O.dry_walk(wayr); first=O.position
    legs<<O.dry_walk(c)

    phase("R39_NATIVE_TO_OLIVINE_STORY")
    need(@outcomes==[[1,1]] && !flags["olivine_visited"],"Olivine progrediu antes da borda")
    O.cross_pbs(scene,c,d,2)
    map(o,"Olivine North Regional QA",[72,70],factory)
    need(@outcomes==[[1,1],[2,1]] && state==expected && @messages==MESSAGES,
      "A chegada em Olivine não executou a fonte pinada")
    legs<<O.dry_walk(wayo); second=O.position
    legs<<O.dry_walk(d)

    phase("OLIVINE_NATIVE_REENTRY_NO_DUPLICATION")
    O.cross_pbs(scene,d,c,8)
    O.cross_pbs(scene,c,d,2)
    O.cross_pbs(scene,d,c,8)
    map(r,"Route 39 Regional QA",[46,34],factory)
    need(@outcomes==[[1,1],[2,1],[1,0],[2,0],[1,0]] && state==expected &&
      @messages==MESSAGES,"Reentrada escreveu novamente uma chegada ou diálogo")
    legs<<O.dry_walk(wayr); legs<<O.dry_walk(b)

    phase("R38_NATIVE_STORY_RETURN")
    O.cross_pbs(scene,b,a,8)
    map(h,"Route 38 Regional QA",[98,39],factory)
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[21,12,27,16,16,27,12,21] && stats==[158,158,0,0] && [first,second]==[wayr,wayo] &&
      @entries==@expected_entries && @outcomes==[[1,1],[2,1],[1,0],[2,0],[1,0]] &&
      @messages==MESSAGES && O.position==home && audit[:bumps].empty? && audit[:landings].empty? &&
      $player.autosave_steps==158 && $stats.distance_walked-steps==158 && $stats.bump_count==bumps &&
      $game_system.save_count==audit[:save_count] && $player.badges==badges && Marshal.dump($bag)==bag &&
      Marshal.dump($game_switches)==changes && $player.party.empty? && $PokemonGlobal.blue_regions.equal?(state) &&
      state==expected && BlueRegions.local_achievements(state,"JOHTO").empty? &&
      !pbMapInterpreter.running?,"Retorno, contadores ou escopo de história divergem: #{stats.inspect}")
    O.on_foot!
    states=%w[route38_visited route39_visited olivine_visited route40_surf_started].map { |k| flags[k] ? 1 : 0 }
    data=[home,legs,[*first,*second],@entries.flatten,@outcomes.flatten,cold.map { |k| k ? 1 : 0 },
          states,[@messages.size,BlueRegions.local_achievements(state,"JOHTO").size],O.position,stats]
    File.binwrite(result,(["JOHTO_R39_OLIVINE_STORY_RESULT_V1",token]+data.map { |x| x.join(",") }).join(LF)+LF)
  ensure
    @tracing=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
