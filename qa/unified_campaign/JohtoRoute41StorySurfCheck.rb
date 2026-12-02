# Original R40/R41 sea crossing with real story callback only on native arrival.
load "Data/blue-johto-r40-r41-v47-verified.rb"
module JohtoRoute41StorySurfCheck
  W=JohtoRoute40R41WetCheck
  O=W::O
  Q=W::Q
  STORY="Data/blue-johto-cianwood-chuck-qa.rb".freeze
  MESSAGE="Rota 41: atravesse as aguas e tome cuidado com os redemoinhos.".freeze
  LF=10.chr.freeze
  PLAN=[[2,7],[4,4],[2,1],[4,4],[2,1],[4,2],[2,1],[4,2],[2,2],[4,2],[2,29],[6,1]].freeze
  INV={2=>8,4=>6,6=>4,8=>2}.freeze
  def self.need(ok,msg); O.require!(ok,"R41 história QA: #{msg}"); end
  def self.tracing?; @tracing==true; end

  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoRoute41StorySurfCheck
      q.need(msg==q::MESSAGE && args.empty?,"Mensagem de chegada não é da fonte")
      q.messages<<msg
      nil
    end
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoRoute41StorySurfCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,2)
      result=super
      q.observe(chain,args)
      result
    end
  end

  def self.observe(chain,args)
    seen=chain.map { |p| [p.path,p.lineno,p.base_label] }
    row=[*args,*O.position]
    need(seen==@callers && args.length==1 && row==@expected_entries[@entries.length],
      "Chegada não é a borda MapFactory fixada: #{row.inspect} #{seen.inspect}")
    @entries<<row
    return unless row[1]==@target[0]
    tag=$game_map.terrain_tag(*@target[1,2])
    ready=O.position==@target && W.water(@target) && tag.id==:Water &&
      $PokemonGlobal.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.bicycle &&
      !$game_temp.player_transferring && !$game_player.through && !$DEBUG &&
      $game_map.events.empty? && $bag.quantity(:HM03)==1 && $player.party==[@student] &&
      !@student.fainted? && @student.hasMove?(:SURF) &&
      BlueJohtoOlivineCianwood.surf_allowed?(true)
    need(ready,"Callback não nasceu de Surf nativo em R41")
    ok=@story.call(ready)
    need(ok==true || ok==false,"Fonte R41 retornou fora do contrato")
    @results<<(ok ? 1 : 0)
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_R41_STORY_SURF_CONFIG_V1" && ls[3]=="" &&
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
    home=[r,47,32]; shore=[r,47,35]; board=[r,47,36]; re=[r,34,77]; se=[s,55,0]
    route=PLAN.flat_map { |d,n| [d]*n }
    Q.phase("R41_ORIGINAL_R40_DRY_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,
      "Início não é o recorte isolado")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    load STORY
    j=BlueJohtoOlivineCianwood
    @story=j.method(:route41)
    need(@story.owner==j.singleton_class && @story.parameters==[[:opt,:tool_ready]] &&
      File.realpath(@story.source_location[0])==File.realpath(STORY),"Callback R41 não é a fonte pinada")
    j.singleton_class.prepend(StoryUI)
    @messages=[]; @results=[]
    badge=W.runtime_setup(r)
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM03)==0 &&
      !$game_switches[96] && !$game_switches[97] && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==[48,78] && $game_map.name=="Route 40 Dry Shore Regional QA",
      "Novo jogo não é a R40 original isolada")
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
    @entries=[]; @expected_entries=[[r,*se],[s,*re],[r,*se],[s,*re]]
    @target=se
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace); @tracing=true
    legs=[O.dry_walk(shore)]
    need(legs==[3] && W.water(board) && $game_map.passable?(47,35,2,$game_player) &&
      @entries.empty? && Q.count.zip(before).map { |a,b| a-b }==[3,0,0,3],"Margem original divergiu")

    Q.phase("R41_AUTHORED_AND_NATIVE_SURF_REFUSALS")
    Q.refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 da prova anterior indisponível")
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!BlueJohtoEcruteak.surf_allowed?(true),"Surf sem insígnia abriu")
    Q.refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.surf_allowed?(true) &&
      !BlueJohtoEcruteak.surf_allowed?(false) && $player.badges==badges,"Fog anterior não é regional")
    untaught=Pokemon.new(:TOTODILE,5)
    need(untaught.compatible_with_move?(:SURF) && !untaught.hasMove?(:SURF),"Controle frio já sabe Surf")
    $player.party.replace([untaught]); Q.refuse(shore,3); $player.party.replace([p])
    @student=p
    cold=[@story.call(true)]
    need(cold==[false] && @messages.empty? && Marshal.dump(flags)==old_flags,
      "R41 progrediu sem o início de R40")
    flags["route40_surf_started"]=true # Only the exact actual V52 receipt.
    before_story=Marshal.dump(state)
    denied=@story.call(false)
    need(denied==false && @messages.empty? && @results.empty? && Marshal.dump(state)==before_story &&
      flags=={"route40_surf_started"=>true},"R41 progrediu sem ferramenta nativa")
    expected=Marshal.load(before_story)
    expected["johto_pilot"]["route41_visited"]=true

    Q.phase("R41_FIRST_ORIGINAL_NATIVE_WATER_ARRIVAL")
    Q.advance(board,true,true,2)
    legs<<W.ocean(r,route)
    traversals=[W.cross(scene,factory,re,se,2,[r,s])]
    need([$game_map.width,$game_map.height]==[70,98] && $game_map.name=="Route 41 Regional Aquatic QA" &&
      @entries==[[r,*se]] && @results==[1] && @messages==[MESSAGE] && state==expected,
      "A chegada não registrou R41 pelo callback original")
    legs<<W.ocean(s,[2]*3)
    way=[*O.position,$PokemonGlobal.surfing ? 1 : 0]
    need(way==[s,55,3,1],"Marco aquático R41 divergiu")

    Q.phase("R41_ORIGINAL_NATIVE_WATER_REENTRY")
    legs<<W.ocean(s,[8]*3)
    traversals<<W.cross(scene,factory,se,re,8,[r,s])
    traversals<<W.cross(scene,factory,re,se,2,[r,s])
    need(@results==[1,0] && @messages==[MESSAGE] && state==expected,
      "Reentrada nativa duplicou missão ou diálogo")
    traversals<<W.cross(scene,factory,se,re,8,[r,s])
    need(@entries==@expected_entries,"Retorno não emitiu os quatro callbacks stock")
    legs<<W.ocean(r,route.reverse.map { |dir| INV.fetch(dir) })
    Q.advance(shore,false,false,8)
    O.on_foot!

    Q.phase("R41_ORIGINAL_NATIVE_R40_DRY_RETURN")
    legs<<O.dry_walk(home)
    delta=Q.count.zip(before).map { |x,y| x-y }; expected_bag=Marshal.load(bag)
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    need(legs==[3,56,3,3,56,3] && delta==[6,124,1,130] && gate==[1,2,3,0] && prompts[:surf].size==1 &&
      O.position==home && @entries==@expected_entries && $stats.bump_count==bumps &&
      expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges &&
      @results==[1,0] && @messages==[MESSAGE] && state==expected &&
      flags=={"route40_surf_started"=>true,"route41_visited"=>true} &&
      BlueRegions.local_achievements(state,"JOHTO")==["FOG"] && Marshal.dump($game_switches)==changes &&
      Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==saves &&
      [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
        [badge.owner,badge.source_location],"Retorno/contadores/estado divergem: #{legs.inspect} #{delta.inspect}")
    O.on_foot!
    bits=%w[route40_surf_started route41_visited cianwood_visited].map { |k| flags[k] ? 1 : 0 }
    proof=[home,legs,[*cold,denied].map { |v| v ? 1 : 0 },gate,taught,traversals.flatten,
      @entries.flatten,way,[*@results,@messages.size,*bits],O.position,
      [*delta,Dir.children(SaveData::SAVE_DIR).size,flags.size-2]]
    File.binwrite(out,(["JOHTO_R41_STORY_SURF_RESULT_V1",token]+proof.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @tracing=false
    scene.dispose if scene
  end
end
