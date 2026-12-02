# Native Route 41/Cianwood sea seam and original story only after dry landing.
load "Data/blue-johto-cianwood-r41-v48-verified.rb"
module JohtoCianwoodStoryArrivalCheck
  C=JohtoCianwoodR41DockCheck
  W=C::W
  O=W::O
  Q=W::Q
  LF=W::LF
  STORY="Data/blue-johto-cianwood-chuck-qa.rb".freeze
  MESSAGE="Bem-vindo a Cianwood. A farmacia fica perto do mar.".freeze
  def self.need(ok,msg); O.require!(ok,"Cianwood chegada QA: #{msg}"); end
  def self.tracing?; @tracing==true; end

  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoCianwoodStoryArrivalCheck
      q.need(msg==q::MESSAGE && args.empty?,"Mensagem não vem da fonte pinada")
      q.messages<<msg
      nil
    end
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoCianwoodStoryArrivalCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,2)
      result=super
      q.observe(chain,args)
      result
    end
  end

  def self.observe(chain,args)
    seen=chain.map { |p| [p.path,p.lineno,p.base_label] }
    need(seen==@callers && args.length==1 && [*args,*O.position]==@expected_entries[@entries.size],
      "Callback escapou da origem MapFactory: #{seen.inspect}")
    @entries<<[*args,*O.position]
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_STORY_ARRIVAL_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.length==2 && ids.all? { |id| (800...1000).cover?(id) },"Mapa fora de QA")
    [ls[1],ids]
  end

  def self.runtime_setup(r)
    stock=Object.instance_method(:pbSurf)
    native=Object.instance_method(:__followingpkmn__pbSurf)
    badge=Object.instance_method(:pbCheckHiddenMoveBadge)
    w,b,h=[stock,native,badge].map(&:source_location)
    need([stock,native,badge].all? { |m| m.owner==Object } &&
      stock.parameters==[[:rest,:args]] && w==["[Following Pokemon EX] Field Moves.rb",6] &&
      native.parameters.empty? && native.original_name==:pbSurf && h && b==[h[0],h[1]+634],
      "Surf instalado ou alias stock divergiu")
    {city:r,native_surf:stock,active:true,gate:[],prompts:{surf:[],teach:[]},picks:[]}.each do |key,value|
      Q.instance_variable_set("@#{key}",value)
    end
    Object.prepend(Q::ScopedInput)
    PokemonSummary_Scene.prepend(Q::TeachingSelection)
    badge
  end

  def self.run(cfg,out)
    token,(r,s)=decode(File.binread(cfg,241))
    home=[r,33,37]; shore=[r,38,37]; board=[r,39,37]; re=[r,41,37]; se=[s,0,43]
    Q.phase("CIANWOOD_STORY_ORIGINAL_DOCK_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,
      "Início não é o recorte isolado")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    load STORY
    j=BlueJohtoOlivineCianwood
    story=j.method(:cianwood_arrive)
    need(story.owner==j.singleton_class && story.parameters.empty? &&
      File.realpath(story.source_location[0])==File.realpath(STORY),"Chegada regional deve usar a fonte pinada")
    j.singleton_class.prepend(StoryUI)
    @messages=[]
    badge=W.runtime_setup(r)
    Q.singleton_class.prepend(C::DockGate)
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM03)==0 &&
      !$game_switches[96] && !$game_switches[97] && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==[42,66] && $game_map.name=="Cianwood Original Dock Regional QA",
      "Novo jogo não é o cais original isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress; old_flags=Marshal.dump(flags)
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado prévio não podia existir")
    bag=Marshal.dump($bag); changes=Marshal.dump($game_switches); badges=$player.badges.dup
    before=Q.count; saves=$game_system.save_count; bumps=$stats.bump_count
    factory=$map_factory
    sc,cm=factory.method(:setCurrentMap),factory.method(:setMapChanged)
    sf,sl=sc.source_location; cf,cl=cm.source_location
    need(sc.owner==factory.class && sc.owner==cm.owner && sf && sf==cf && cl-sl==51,"MapFactory não é stock")
    @callers=[[cf,cl+1,"setMapChanged"],[sf,sl+15,"setCurrentMap"]]
    @entries=[]; @expected_entries=[[r,*se],[s,*re]]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace); @tracing=true
    C.instance_variable_set(:@tracing,true)
    legs=[O.dry_walk(shore)]
    need(legs==[5] && W.water(board) && $game_map.passable?(38,37,6,$game_player) &&
      @entries.empty? && Q.count.zip(before).map { |a,b| a-b }==[5,0,0,5],"Margem original divergiu")

    Q.phase("CIANWOOD_STORY_AUTHORED_AND_NATIVE_REFUSALS")
    cold=story.call
    need(cold==false && @messages.empty? && Marshal.dump(flags)==old_flags &&
      @entries.empty?,"Novo jogo local sem R41 marcou chegada")
    flags["route41_visited"]=true # Exact native V53 receipt, no other story seed.
    C.refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 da prova anterior indisponível")
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!BlueJohtoEcruteak.surf_allowed?(true),"Surf sem insígnia abriu")
    C.refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.surf_allowed?(true) &&
      !BlueJohtoEcruteak.surf_allowed?(false) && $player.badges==badges,"Fog anterior não é regional")
    untaught=Pokemon.new(:TOTODILE,5)
    need(untaught.compatible_with_move?(:SURF) && !untaught.hasMove?(:SURF),"Controle frio já sabe Surf")
    $player.party.replace([untaught]); C.refuse(shore,3); $player.party.replace([p])

    expected=Marshal.load(Marshal.dump(state))
    expected["johto_pilot"]["cianwood_visited"]=true

    Q.phase("CIANWOOD_STORY_R41_NATIVE_OUTBOUND_WATER")
    Q.advance(board,true,true,6)
    legs<<W.ocean(r,[6]*2)
    go=W.cross(scene,factory,re,se,6,[r,s])
    need([$game_map.width,$game_map.height]==[70,98] && $game_map.name=="Route 41 Regional Aquatic QA" &&
      @entries==[[r,*se]],"A chegada não alcançou R41 na água")
    legs<<W.ocean(s,[6]*3)
    way=[*O.position,$PokemonGlobal.surfing ? 1 : 0]
    need(way==[s,3,43,1],"Marco aquático R41 divergiu")

    Q.phase("CIANWOOD_STORY_NATIVE_LANDING_AND_AUTHORED_ARRIVAL")
    legs<<W.ocean(s,[4]*3)
    back=W.cross(scene,factory,se,re,4,[r,s])
    need(@entries==@expected_entries && O.position==re && W.water(re) && $PokemonGlobal.surfing &&
      flags=={"route41_visited"=>true} && @messages.empty?,"Chegou na água com história indevida")
    legs<<W.ocean(r,[4]*2)
    before_land=Q.count
    need(O.position==board && W.water(board) && $PokemonGlobal.surfing &&
      flags=={"route41_visited"=>true} && @messages.empty?,"Desembarque não parte da água nativa")
    landed=Q.advance(shore,false,false,4)
    need(landed==[*shore,0] && O.position==shore && O.dry_tile?(shore[1,2]) && !$PokemonGlobal.surfing &&
      [$game_map.width,$game_map.height]==[42,66] && $game_map.events.empty? &&
      !$game_temp.player_transferring && @entries==@expected_entries &&
      Q.count.zip(before_land).map { |x,y| x-y }==[0,1,0,1],"Desembarque nativo no cais falhou")
    O.on_foot!
    accepted=story.call
    need(accepted==true && @messages==[MESSAGE] && state==expected,
      "Fonte original não registrou exatamente a chegada depois do cais")

    Q.phase("CIANWOOD_STORY_DRY_RETURN_AND_ONESHOT_CONTROL")
    legs<<O.dry_walk(home)
    # Separate one-shot control; this is not a second physical crossing.
    duplicate=story.call
    need(duplicate==false && @messages==[MESSAGE] && state==expected,
      "Chegada original permitiu duplicação")
    delta=Q.count.zip(before).map { |x,y| x-y }; expected_bag=Marshal.load(bag)
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    need(legs==[5,2,3,3,2,5] && delta==[10,14,1,24] && gate==[1,2,3,0] && prompts[:surf].size==1 &&
      O.position==home && @entries==[[r,*se],[s,*re]] && $stats.bump_count==bumps &&
      expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges &&
      state==expected && flags=={"route41_visited"=>true,"cianwood_visited"=>true} &&
      BlueRegions.local_achievements(state,"JOHTO")==["FOG"] && Marshal.dump($game_switches)==changes &&
      Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==saves &&
      [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
        [badge.owner,badge.source_location],"Retorno/contadores/estado divergem: #{legs.inspect} #{delta.inspect}")
    O.on_foot!
    bits=%w[route41_visited cianwood_visited cianwood_medicine_received].map { |k| flags[k] ? 1 : 0 }
    story_row=[accepted ? 1 : 0,duplicate ? 1 : 0,@messages.size,*bits,*O.position]
    proof=[home,legs,[cold ? 1 : 0],gate,taught,go,way,back,@entries.flatten,landed,story_row,
      [*delta,Dir.children(SaveData::SAVE_DIR).size,flags.size-2]]
    File.binwrite(out,(["JOHTO_CIANWOOD_STORY_ARRIVAL_RESULT_V1",token]+proof.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @tracing=false
    C.instance_variable_set(:@tracing,false)
    scene.dispose if scene
  end
end
