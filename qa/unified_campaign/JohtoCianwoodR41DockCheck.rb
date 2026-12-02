# Actual Cianwood/R41 sea crossing and landing on the untouched local dock.
load "Data/blue-johto-r40-r41-v47-verified.rb"
module JohtoCianwoodR41DockCheck
  W=JohtoRoute40R41WetCheck
  O=W::O
  Q=W::Q
  LF=W::LF
  def self.need(ok,msg); O.require!(ok,"Cianwood/R41 QA: #{msg}"); end
  def self.tracing?; @tracing==true; end

  # Only the new isolated dock coordinate changes from the V46 QA gate.
  # The stock field execution, policy, native HM, and original engine are untouched.
  module DockGate
    def local_gate
      return super unless JohtoCianwoodR41DockCheck.tracing?
      return 4 unless active? && O.position==[@city,38,37] && $game_player.direction==6 &&
        O.dry_tile?([38,37]) && $game_player.pbFacingTerrainTag.can_surf_freely &&
        !$PokemonGlobal.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.bicycle &&
        !$game_player.through && !$DEBUG && $game_map.events.empty? && !pbMapInterpreter.running?
      state=BlueJohtoEcruteak.record
      return 1 unless state && state["current"]=="JOHTO" && $bag.quantity(:HM03)==1
      return 2 unless BlueJohtoEcruteak.fog_earned?
      actual=$player.pokemon_party.find { |p| !p.egg? && !p.fainted? && p.hasMove?(:SURF) }
      return 3 unless actual && BlueJohtoEcruteak.surf_allowed?(true)
      0
    end
  end

  def self.refuse(shore,code)
    steps=Q.count; gates=Q.instance_variable_get(:@gate).dup
    Q.interact(6)
    need(Q.instance_variable_get(:@gate)==[*gates,code] && O.position==shore &&
      !$PokemonGlobal.surfing && !($game_player.moving? || $game_player.jumping?) && Q.count==steps &&
      Q.instance_variable_get(:@prompts)[:surf].empty? && !pbMapInterpreter.running?,
      "Recusa de cais nativa #{code} divergente")
  end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoCianwoodR41DockCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,2)
      result=super
      q.observe(chain,args)
      result
    end
  end

  def self.observe(chain,args)
    seen=chain.map { |p| [p.path,p.lineno,p.base_label] }
    need(seen==@callers && args.length==1 && @entries.size<2,
      "Callback escapou da origem MapFactory: #{seen.inspect}")
    @entries<<[*args,*O.position]
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_R41_DOCK_CONFIG_V1" && ls[3]=="" &&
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
    Q.phase("CIANWOOD_NATIVE_DRY_DOCK_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,
      "Início não é o recorte isolado")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    badge=W.runtime_setup(r)
    Q.singleton_class.prepend(DockGate)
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
    @entries=[]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace); @tracing=true
    legs=[O.dry_walk(shore)]
    need(legs==[5] && W.water(board) && $game_map.passable?(38,37,6,$game_player) &&
      @entries.empty? && Q.count.zip(before).map { |a,b| a-b }==[5,0,0,5],"Margem original divergiu")

    Q.phase("CIANWOOD_NATIVE_SURF_PERMISSION")
    refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 da prova anterior indisponível")
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!BlueJohtoEcruteak.surf_allowed?(true),"Surf sem insígnia abriu")
    refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.surf_allowed?(true) &&
      !BlueJohtoEcruteak.surf_allowed?(false) && $player.badges==badges,"Fog anterior não é regional")
    cold=Pokemon.new(:TOTODILE,5)
    need(cold.compatible_with_move?(:SURF) && !cold.hasMove?(:SURF),"Controle frio já sabe Surf")
    $player.party.replace([cold]); refuse(shore,3); $player.party.replace([p])

    Q.phase("CIANWOOD_R41_NATIVE_OUTBOUND_WATER")
    Q.advance(board,true,true,6)
    legs<<W.ocean(r,[6]*2)
    go=W.cross(scene,factory,re,se,6,[r,s])
    need([$game_map.width,$game_map.height]==[70,98] && $game_map.name=="Route 41 Regional Aquatic QA" &&
      @entries==[[r,*se]],"A chegada não alcançou R41 na água")
    legs<<W.ocean(s,[6]*3)
    way=[*O.position,$PokemonGlobal.surfing ? 1 : 0]
    need(way==[s,3,43,1],"Marco aquático R41 divergiu")

    Q.phase("R41_CIANWOOD_NATIVE_RETURN_WATER")
    legs<<W.ocean(s,[4]*3)
    back=W.cross(scene,factory,se,re,4,[r,s])
    need(@entries==[[r,*se],[s,*re]],"Retorno original não emitiu callback stock")
    legs<<W.ocean(r,[4]*2)
    landed=Q.advance(shore,false,false,4)
    need(landed==[*shore,0] && O.dry_tile?(shore[1,2]) && !$PokemonGlobal.surfing &&
      [$game_map.width,$game_map.height]==[42,66] && $game_map.events.empty?,"Desembarque nativo no cais falhou")
    O.on_foot!

    Q.phase("CIANWOOD_NATIVE_DOCK_LANDING")
    legs<<O.dry_walk(home)
    delta=Q.count.zip(before).map { |x,y| x-y }; expected_bag=Marshal.load(bag)
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    need(legs==[5,2,3,3,2,5] && delta==[10,14,1,24] && gate==[1,2,3,0] && prompts[:surf].size==1 &&
      O.position==home && @entries==[[r,*se],[s,*re]] && $stats.bump_count==bumps &&
      expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges &&
      flags.empty? && Marshal.dump(flags)==old_flags && BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
      !defined?(BlueJohtoOlivineCianwood) && Marshal.dump($game_switches)==changes &&
      Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==saves &&
      [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
        [badge.owner,badge.source_location],"Retorno/contadores/estado divergem: #{legs.inspect} #{delta.inspect}")
    O.on_foot!
    proof=[home,legs,gate,taught,go,way,back,@entries.flatten,landed,O.position,
      [*delta,Dir.children(SaveData::SAVE_DIR).size,flags.size]]
    File.binwrite(out,(["JOHTO_CIANWOOD_R41_DOCK_RESULT_V1",token]+proof.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @tracing=false
    scene.dispose if scene
  end
end
