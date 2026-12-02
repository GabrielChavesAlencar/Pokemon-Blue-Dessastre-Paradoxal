# Actual Olivine/R40 seam and authored R40 start only after native stock Surf.
load "Data/blue-johto-r40-surf-v46-verified.rb"
module JohtoRoute40StorySurfCheck
  O=JohtoOpeningNativeCheck
  Q=JohtoRoute40LocalSurfCheck
  LF=10.chr.freeze
  STORY="Data/blue-johto-cianwood-chuck-qa.rb".freeze
  MESSAGES=["Para atravessar o mar, voce precisa de Surf e da Fog Badge.",
     "Rota 40: a travessia ate Cianwood comecou."].freeze
  def self.need(ok,msg); O.require!(ok,"R40 história QA: #{msg}"); end
  def self.tracing?; @tracing==true; end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoRoute40StorySurfCheck
      q.need(args.empty? && q::MESSAGES.include?(msg),"Mensagem não é da fonte da Rota 40")
      q.messages<<msg
      nil
    end
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoRoute40StorySurfCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,2)
      result=super
      q.observe(chain,args)
      result
    end
  end

  def self.observe(chain,args)
    row=[*args,*O.position]
    need(chain.map { |p| [p.path,p.lineno,p.base_label] }==@callers && args.length==1 &&
      row==@expected_entries[@entries.size],"Borda original escapou de MapFactory: #{row.inspect}")
    @entries<<row
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_R40_STORY_SURF_CONFIG_V1" && ls[3]=="" &&
      ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |p| (800...1000).cover?(p) },"Mapas fora da QA")
    [ls[1],ids]
  end

  def self.check_map(id,name,size,factory)
    need($game_map.map_id==id && $game_map.name==name && [$game_map.width,$game_map.height]==size &&
      $game_map.events.empty? && $map_factory.equal?(factory) && !$game_temp.player_transferring,
      "Mapa original ou factory incorreto")
    O.on_foot!
  end

  def self.prepare_surf(r)
    stock=Object.instance_method(:pbSurf)
    orig=Object.instance_method(:__followingpkmn__pbSurf)
    badge=Object.instance_method(:pbCheckHiddenMoveBadge)
    w,b,h=[stock,orig,badge].map(&:source_location)
    need([stock,orig,badge].all? { |m| m.owner==Object } &&
      stock.parameters==[[:rest,:args]] && w==["[Following Pokemon EX] Field Moves.rb",6] &&
      orig.parameters.empty? && orig.original_name==:pbSurf && h && b==[h[0],h[1]+634],
      "Surf não é nativo da fonte exata")
    {city:r,native_surf:stock,active:true,gate:[],prompts:{surf:[],teach:[]},picks:[]}.each do |key,value|
      Q.instance_variable_set("@#{key}",value)
    end
    Object.prepend(Q::ScopedInput)
    PokemonSummary_Scene.prepend(Q::TeachingSelection)
    badge
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,241))
    home=[c,22,16]; ce=[c,0,32]; re=[r,47,32]; shore=[r,47,35]; board=[r,47,36]; way=[r,47,37]
    Q.phase("OLIVINE_R40_STORY_DRY_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !defined?(BlueJohtoEcruteak) && !$DEBUG,
      "Início não isolado")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    load STORY
    j=BlueJohtoOlivineCianwood
    story=j.method(:route40)
    need(story.owner==j.singleton_class && story.parameters==[[:opt,:tool_ready]] &&
      File.realpath(story.source_location[0])==File.realpath(STORY),"Callback regional não é o original pinado")
    j.singleton_class.prepend(StoryUI)
    @messages=[]
    badge=prepare_surf(r)
    O.start_new
    factory=$map_factory
    check_map(c,"Olivine North Regional QA",[72,70],factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM03)==0 &&
      !$game_switches[96] && !$game_switches[97],"Novo jogo não está limpo")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio esperado")
    empty=Marshal.dump(state); bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; before=Q.count; saves=$game_system.save_count; bumps=$stats.bump_count
    sc,mc=factory.method(:setCurrentMap),factory.method(:setMapChanged)
    sf,sl=sc.source_location; mf,ml=mc.source_location
    need(sc.owner==factory.class && sc.owner==mc.owner && sf && sf==mf && ml-sl==51,"MapFactory não é stock")
    @callers=[[mf,ml+1,"setMapChanged"],[sf,sl+15,"setCurrentMap"]]
    @entries=[]; @expected_entries=[[c,*re],[r,*ce]]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace); @tracing=true
    legs=[O.dry_walk(ce)]
    go=O.cross_pbs(scene,ce,re,4)
    check_map(r,"Route 40 Dry Shore Regional QA",[48,78],factory)
    legs<<O.dry_walk(shore)
    need(legs==[56,3] && @entries==[[c,*re]] && Q.count.zip(before).map { |x,y| x-y }==[60,0,0,60] &&
      flags.empty?,"Entrada seca disparou progresso ou divergiu")

    Q.phase("R40_EXACT_STORY_AND_NATIVE_FIELD_REFUSALS")
    cold=[story.call(true)]
    need(cold==[false] && @messages.empty? && Marshal.dump(state)==empty,"Sem chegada a Olivine progrediu")
    flags["olivine_visited"]=true # V51.1 witness.
    just_city=Marshal.dump(state)
    cold<<story.call(false)
    need(cold==[false,false] && @messages==MESSAGES.take(1) && Marshal.dump(state)==just_city,
      "Apenas Olivine liberou início")
    Q.refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 da prova do Teatro indisponível")
    flags["ecruteak_surf_rewarded"]=true # V37.1 actual item/reward.
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!j.surf_allowed?(true),"Política original liberou sem Fog")
    Q.refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && j.surf_allowed?(true) && !j.surf_allowed?(false) &&
      $player.badges==badges,"Fog da prova anterior não é regional")
    not_taught=Pokemon.new(:TOTODILE,5)
    need(not_taught.compatible_with_move?(:SURF) && !not_taught.hasMove?(:SURF),"Controle frio já aprendeu")
    $player.party.replace([not_taught]); Q.refuse(shore,3); $player.party.replace([p])
    need(!flags["route40_surf_started"] && @messages==MESSAGES.take(1) &&
      Q.count.zip(before).map { |x,y| x-y }==[60,0,0,60],"Tentativa negada marcou progresso")
    expected=Marshal.load(Marshal.dump(state))
    expected["johto_pilot"]["route40_surf_started"]=true

    Q.phase("R40_NATIVE_SURF_AND_AUTHORED_START")
    stamp=Q.count
    boarded=Q.advance(board,true,true,2)
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    tag=$game_map.terrain_tag(*board[1,2])
    ready=(boarded==[*board,1] && O.position==board && $PokemonGlobal.surfing && tag.id==:Water &&
      tag.can_surf_freely && p.hasMove?(:SURF) && gate==[1,2,3,0] && prompts[:surf].size==1 &&
      Q.count.zip(stamp).map { |x,y| x-y }==[0,1,1,1])
    need(ready && story.call(ready) && state==expected && @messages==MESSAGES,
      "Início ocorreu sem Surf nativo ou callback original divergiu")

    Q.phase("R40_NATIVE_REACH_AND_DISEMBARK")
    wet=Q.advance(way,true,false,2)
    need(wet==[*way,1] && $game_map.terrain_tag(*way[1,2]).id==:Water,"Marco costeiro não é água original")
    Q.advance(board,true,false,8)
    landed=Q.advance(shore,false,false,8)
    need(landed==[*shore,0],"Desembarque nativo na margem falhou")
    O.on_foot!
    legs<<O.dry_walk(re)

    Q.phase("R40_OLIVINE_STORY_RETURN")
    back=O.cross_pbs(scene,re,ce,6); check_map(c,"Olivine North Regional QA",[72,70],factory)
    legs<<O.dry_walk(home)
    delta=Q.count.zip(before).map { |x,y| x-y }
    old_bag=Marshal.load(bag)
    need(legs==[56,3,3,56] && O.position==home && delta==[120,4,1,124] &&
      @entries==@expected_entries && $game_map.events.empty? && $stats.bump_count==bumps &&
      (factory.maps.compact.map(&:map_id)-[c,r]).empty? &&
      $game_system.save_count==saves && Dir.empty?(SaveData::SAVE_DIR) &&
      old_bag.add(:HM03,1) && Marshal.dump(old_bag)==Marshal.dump($bag) && $player.party==[p] && p.hasMove?(:SURF) &&
      $player.badges==badges && Marshal.dump($game_switches)==switches &&
      $PokemonGlobal.blue_regions.equal?(state) && state==expected && BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
      @messages==MESSAGES && !pbMapInterpreter.running? &&
      Object.instance_method(:pbCheckHiddenMoveBadge)==badge,"Retorno alterou estado, contador ou dados: #{delta.inspect}")
    O.on_foot!
    local=%w[olivine_visited ecruteak_surf_rewarded route40_surf_started route41_visited cianwood_visited].
      map { |key| flags[key] ? 1 : 0 }
    proof=[home,legs,go,back,@entries.flatten,cold.map { |x| x ? 1 : 0 },gate,taught,
      [*boarded,*wet,*landed],[*local,@messages.size,prompts[:surf].size],
      [*delta,Dir.children(SaveData::SAVE_DIR).size,flags.size-3]]
    File.binwrite(out,(["JOHTO_R40_STORY_SURF_RESULT_V1",token]+proof.map { |x| x.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @tracing=false
    scene.dispose if scene
  end
end
