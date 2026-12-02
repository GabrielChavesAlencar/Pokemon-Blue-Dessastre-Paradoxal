# Stock lake StillWater and dry reprise; no actor/readiness/story binds.
load "Data/blue-johto-r40-surf-v46-verified.rb"
module JohtoLakeStillWaterCheck
  O=JohtoOpeningNativeCheck
  Q=JohtoRoute40LocalSurfCheck
  LF=10.chr.freeze
  SHORE=[47,50].freeze
  PATH=[[47,49],[48,49],[48,48],[49,48],[49,47],[49,46],[49,45],[48,45],[48,44],
        [48,43],[48,42],[48,41],[47,41],[47,40],[46,40],[45,40],[44,40]].freeze
  DIRS=[6,8,6,8,8,8,4,8,8,8,8,4,8,4,4,4].freeze
  INV={2=>8,4=>6,6=>4,8=>2}.freeze
  def self.need(ok,msg); O.require!(ok,"Lake of Rage Surf QA: #{msg}"); end
  def self.scoped?; @armed==true; end

  module StillWaterGate
    def local_gate
      probe=JohtoLakeStillWaterCheck
      return super unless probe.scoped?
      return 4 unless active? && O.position==[@city,*SHORE] && $game_player.direction==8 &&
        O.dry_tile?(SHORE) && $game_player.pbFacingTerrainTag.id==:StillWater &&
        $game_player.pbFacingTerrainTag.can_surf_freely &&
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
    Q.interact(8)
    need(Q.instance_variable_get(:@gate)==[*gates,code] && O.position==shore &&
      !$PokemonGlobal.surfing && !($game_player.moving? || $game_player.jumping?) && Q.count==steps &&
      Q.instance_variable_get(:@prompts)[:surf].empty? && !pbMapInterpreter.running?,
      "Recusa StillWater nativa #{code} divergiu")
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

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_LAKE_STILLWATER_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],1)
    need((800...1000).cover?(ids[0]),"Mapa fora de QA")
    [ls[1],ids[0]]
  end

  def self.water?(xy)
    tag=$game_map.terrain_tag(*xy)
    $game_map.valid?(*xy) && tag.id==:StillWater && tag.id_number==6 && tag.can_surf_freely
  end

  def self.navigate(id,points,dirs)
    need(points.length==dirs.length,"Corredor incompleto")
    points.zip(dirs).each do |xy,d|
      now=O.position; dx,dy=O::DIRS.fetch(d)
      need(now[0]==id && [now[1]+dx,now[2]+dy]==xy && water?(now[1,2]) && water?(xy) &&
         $PokemonGlobal.surfing && $game_player.passable?(now[1],now[2],d),"Passo aquático fora do lago")
      Q.advance([id,*xy],true,false,d)
    end
    points.length
  end

  def self.run(cfg,out)
    token,id=decode(File.binread(cfg,241))
    home=[id,48,52]; shore=[id,*SHORE]; board=[id,*PATH.first]
    Q.phase("LAKE_NATIVE_ORIGINAL_BANK_SETUP")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoMahogany) &&
      !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    badge=runtime_setup(id)
    Q.singleton_class.prepend(StillWaterGate)
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM03)==0 &&
      !$game_switches[96] && !$game_switches[97] && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==[96,70] && $game_map.name=="Lake of Rage Original South Regional QA" &&
      $game_map.metadata.outdoor_map,"Novo jogo não é a geometria auditada do lago")
    factory=$map_factory
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Save inicial não isolado")
    old_flags=Marshal.dump(flags)
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    before=Q.count; saves=$game_system.save_count; bumps=$stats.bump_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    legs=[O.dry_walk(shore)]; @armed=true
    need(legs==[3] && PATH.all? { |p| water?(p) } &&
         $game_map.passable?(47,50,8,$game_player),"Banco original divergiu")

    Q.phase("LAKE_NATIVE_FIELD_FOG_HM_REFUSALS")
    refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 do recibo não existe")
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!BlueJohtoEcruteak.surf_allowed?(true),"Surf sem Fog foi aberto")
    refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.surf_allowed?(true) &&
      !BlueJohtoEcruteak.surf_allowed?(false) && $player.badges==badges,"Fog anterior não é regional")
    cold=Pokemon.new(:TOTODILE,5)
    need(cold.compatible_with_move?(:SURF) && !cold.hasMove?(:SURF),"Controle frio já sabe Surf")
    $player.party.replace([cold]); refuse(shore,3); $player.party.replace([p])

    Q.phase("LAKE_NATIVE_STILLWATER_WAYPOINT")
    boarded=Q.advance(board,true,true,8)
    legs<<navigate(id,PATH.drop(1),DIRS)
    way=[*O.position,$PokemonGlobal.surfing ? 1 : 0,$game_map.terrain_tag(44,40).id_number]
    need(way==[id,44,40,1,6] && $game_map.events.empty? && !pbMapInterpreter.running?,
         "Marco aquático não é a célula livre verificada")

    Q.phase("LAKE_NATIVE_STILLWATER_AND_DRY_RETURN")
    legs<<navigate(id,PATH.reverse.drop(1),DIRS.reverse.map { |d| INV.fetch(d) })
    need(O.position==board && water?(PATH.first),"Retorno deve alcançar a margem original")
    landed=Q.advance(shore,false,false,2)
    O.on_foot!
    need(landed==[*shore,0] && O.position==shore && O.dry_tile?(SHORE),"Não desembarcou a seco")
    legs<<O.dry_walk(home)
    delta=Q.count.zip(before).map { |x,y| x-y }
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    expected_bag=Marshal.load(bag)
    need(legs==[3,16,16,3] && delta==[6,34,1,40] && gate==[1,2,3,0] && prompts[:surf].length==1 &&
      boarded==[id,47,49,1] && O.position==home && $stats.bump_count==bumps &&
      expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges && Marshal.dump(flags)==old_flags &&
      BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
      !defined?(BlueJohtoMahogany) && Marshal.dump($game_switches)==switches &&
      Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==saves &&
      $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[id] &&
      $game_map.events.empty? && !$game_temp.player_transferring && !pbMapInterpreter.running? &&
      [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
        [badge.owner,badge.source_location],"Retorno e isolamento divergiram: #{legs.inspect} #{delta.inspect}")
    O.on_foot!
    data=[home,legs,gate,taught,boarded+landed,way,[legs[1]+1,legs[2]],O.position,
          [*delta,Dir.children(SaveData::SAVE_DIR).size,$stats.bump_count-bumps]]
    File.binwrite(out,(["JOHTO_LAKE_STILLWATER_RESULT_V1",token]+data.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @armed=false
    scene.dispose if scene
  end
end
