# Genuine Route 40/41 wet seam, original stock coast helpers and movement.
load "Data/blue-johto-r40-surf-v46-verified.rb"
module JohtoRoute40R41WetCheck
  O=JohtoOpeningNativeCheck
  Q=JohtoRoute40LocalSurfCheck
  LF=10.chr.freeze
  PLAN=[[2,7],[4,4],[2,1],[4,4],[2,1],[4,2],[2,1],[4,2],[2,2],[4,2],[2,29],[6,1]].freeze
  INV={2=>8,4=>6,6=>4,8=>2}.freeze
  def self.need(ok,msg); O.require!(ok,"R40/R41 QA: #{msg}"); end
  def self.tracing?; @tracing==true; end

  module EnterTrace
    def trigger(event,*args)
      q=JohtoRoute40R41WetCheck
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
    need(ls.size==4 && ls[0]=="JOHTO_R40_R41_WET_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.length==2 && ids.all? { |id| (800...1000).cover?(id) },"Mapa fora de QA")
    [ls[1],ids]
  end

  def self.water(pos)
    tag=$game_map.terrain_tag(*pos[1,2])
    pos[0]==$game_map.map_id && $game_map.valid?(*pos[1,2]) && tag.id==:Water && tag.can_surf_freely
  end

  def self.next_tile(pos,d)
    dx,dy=O::DIRS.fetch(d)
    [pos[0],pos[1]+dx,pos[2]+dy]
  end

  def self.ocean(id,dirs)
    dirs.each do |d|
      from=O.position; dest=next_tile(from,d)
      need(from[0]==id && water(from) && water(dest) && $PokemonGlobal.surfing &&
           $game_player.passable?(from[1],from[2],d),"Corredor original bloqueado: #{from.inspect} -> #{dest.inspect}")
      Q.advance(dest,true,false,d)
    end
    dirs.length
  end

  def self.cross(scene,factory,from,to,dir,sections)
    edge=next_tile(from,dir)
    $game_player.turn_generic(dir)
    need(O.position==from && water(from) && !$game_map.valid?(*edge[1,2]) &&
        factory.getFacingTile(dir,$game_player)==to && $game_player.passable?(from[1],from[2],dir) &&
        $PokemonGlobal.surfing && !$game_player.through && !$game_temp.player_transferring,
        "Fronteira nativa não reconhece o destino exacto: #{from.inspect} -> #{to.inspect}")
    prior=Q.count
    Q.advance(edge,true,false,dir)
    scene.updateMaps; scene.updateSpritesets; Graphics.update
    counts=Q.count.zip(prior).map { |a,b| a-b }
    need(O.position==to && water(to) && $PokemonGlobal.surfing && $map_factory.equal?(factory) &&
      !($game_player.through || $game_temp.player_transferring) && $game_map.events.empty? &&
      (factory.maps.compact.map(&:map_id)-sections).empty? && counts==[0,1,0,1],
      "Fronteira ou contadores divergem: posição=#{O.position.inspect}, contadores=#{counts.inspect}")
    [*from,dir,*O.position]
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
    Q.phase("R40_R41_NATIVE_DRY_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,
      "Início não é o recorte isolado")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    badge=runtime_setup(r)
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
    @entries=[]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace); @tracing=true
    legs=[O.dry_walk(shore)]
    need(legs==[3] && water(board) && $game_map.passable?(47,35,2,$game_player) &&
      @entries.empty? && Q.count.zip(before).map { |a,b| a-b }==[3,0,0,3],"Margem original divergiu")

    Q.phase("R40_R41_NATIVE_SURF_PERMISSION")
    Q.refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 da prova anterior indisponível")
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!BlueJohtoEcruteak.surf_allowed?(true),"Surf sem insígnia abriu")
    Q.refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.surf_allowed?(true) &&
      !BlueJohtoEcruteak.surf_allowed?(false) && $player.badges==badges,"Fog anterior não é regional")
    cold=Pokemon.new(:TOTODILE,5)
    need(cold.compatible_with_move?(:SURF) && !cold.hasMove?(:SURF),"Controle frio já sabe Surf")
    $player.party.replace([cold]); Q.refuse(shore,3); $player.party.replace([p])

    Q.phase("R40_R41_NATIVE_OUTBOUND_WATER")
    Q.advance(board,true,true,2)
    legs<<ocean(r,route)
    go=cross(scene,factory,re,se,2,[r,s])
    need([$game_map.width,$game_map.height]==[70,98] && $game_map.name=="Route 41 Regional Aquatic QA" &&
      @entries==[[r,*se]],"A chegada não alcançou R41 na água")
    legs<<ocean(s,[2]*3)
    way=[*O.position,$PokemonGlobal.surfing ? 1 : 0]
    need(way==[s,55,3,1],"Marco aquático R41 divergiu")

    Q.phase("R41_R40_NATIVE_RETURN_WATER")
    legs<<ocean(s,[8]*3)
    back=cross(scene,factory,se,re,8,[r,s])
    need(@entries==[[r,*se],[s,*re]],"Retorno original não emitiu callback stock")
    legs<<ocean(r,route.reverse.map { |dir| INV.fetch(dir) })
    Q.advance(shore,false,false,8)
    O.on_foot!

    Q.phase("R40_R41_NATIVE_DRY_RETURN")
    legs<<O.dry_walk(home)
    delta=Q.count.zip(before).map { |x,y| x-y }; expected_bag=Marshal.load(bag)
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    need(legs==[3,56,3,3,56,3] && delta==[6,122,1,128] && gate==[1,2,3,0] && prompts[:surf].size==1 &&
      O.position==home && @entries==[[r,*se],[s,*re]] && $stats.bump_count==bumps &&
      expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges &&
      flags.empty? && Marshal.dump(flags)==old_flags && BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
      !defined?(BlueJohtoOlivineCianwood) && Marshal.dump($game_switches)==changes &&
      Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==saves &&
      [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
        [badge.owner,badge.source_location],"Retorno/contadores/estado divergem: #{legs.inspect} #{delta.inspect}")
    O.on_foot!
    proof=[home,legs,gate,taught,go,way,back,@entries.flatten,O.position,
      [*delta,Dir.children(SaveData::SAVE_DIR).size,flags.size]]
    File.binwrite(out,(["JOHTO_R40_R41_WET_RESULT_V1",token]+proof.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @tracing=false
    scene.dispose if scene
  end
end
