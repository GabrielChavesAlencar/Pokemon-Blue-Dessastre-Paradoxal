# Original Route 42 StillWater and dry Mt. Mortar approach. No cave warp.
load "Data/blue-johto-r40-surf-v46-verified.rb"
module JohtoRoute42MortarApproachCheck
  O=JohtoOpeningNativeCheck
  Q=JohtoRoute40LocalSurfCheck
  LF=10.chr.freeze
  SHORE=[31,29].freeze
  PATH=[[32,29],[33,29],[34,29],[34,28],[34,27],[34,26],[34,25],[34,24],[33,24],[32,24]].freeze
  DIRS=[6,6,8,8,8,8,8,4,4].freeze
  def self.need(ok,msg); O.require!(ok,"R42 Mt. Mortar QA: #{msg}"); end
  def self.scoped?; @armed==true; end

  module StillWaterGate
    def local_gate
      probe=JohtoRoute42MortarApproachCheck
      return super unless probe.scoped?
      return 4 unless active? && O.position==[@city,*SHORE] && $game_player.direction==6 &&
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
    Q.interact(6)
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
    need(ls.size==4 && ls[0]=="JOHTO_R42_MORTAR_APPROACH_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],1)
    need((800...1000).cover?(ids[0]),"Mapa fora de QA")
    [ls[1],ids[0]]
  end

  def self.water?(xy)
    tag=$game_map.terrain_tag(*xy)
    $game_map.valid?(*xy) && tag.id==:StillWater && tag.id_number==6 && tag.can_surf_freely
  end

  def self.run(cfg,out)
    token,r=decode(File.binread(cfg,241)); home=[r,15,26]; shore=[r,*SHORE]
    land=[r,31,24]; mouth=[r,29,23]
    Q.phase("R42_NATIVE_ORIGINAL_SOUTH_BANK")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoMahogany) &&
      !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    badge=runtime_setup(r)
    Q.singleton_class.prepend(StillWaterGate)
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM03)==0 &&
      !$game_switches[96] && !$game_switches[97] && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==[82,52] && $game_map.name=="Route 42 Regional QA" &&
      $game_map.metadata.outdoor_map,"Novo jogo não é a R42 do autor")
    factory=$map_factory
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Save inicial não isolado")
    flags.merge!({"ecruteak_visited"=>true,"route42_visited"=>true}) # Reconstitute exact V72 context.
    need(BlueRegions.award(state,"JOHTO","MINERAL"),"Recibo V71/V72 divergente")
    old_flags=Marshal.dump(flags)
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    before=Q.count; saves=$game_system.save_count; bumps=$stats.bump_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    legs=[O.dry_walk(shore)]; @armed=true
    need(legs==[19] && PATH.all? { |p| water?(p) } &&
      $game_map.passable?(*SHORE,6,$game_player) && O.dry_tile?(land[1,2]),"Margens nativas divergiram")

    Q.phase("R42_NATIVE_STILLWATER_REFUSALS")
    refuse(shore,1)
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"HM03 do recibo não existe")
    p=Pokemon.new(:TOTODILE,5); $player.party.replace([p]); taught=Q.teach(p,scene)
    need(!BlueJohtoEcruteak.surf_allowed?(true),"Só Mineral não dá Surf")
    refuse(shore,2)
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.surf_allowed?(true) &&
      !BlueJohtoEcruteak.surf_allowed?(false) && $player.badges==badges,"Fog anterior não é regional")
    cold=Pokemon.new(:TOTODILE,5)
    need(cold.compatible_with_move?(:SURF) && !cold.hasMove?(:SURF),"Controle frio já sabe Surf")
    $player.party.replace([cold]); refuse(shore,3); $player.party.replace([p])

    Q.phase("R42_NATIVE_STILLWATER_CROSS_TO_DISTINCT_LANDING")
    boarded=Q.advance([r,*PATH.first],true,true,6)
    visited=[O.position[1,2]]
    PATH.drop(1).zip(DIRS).each do |xy,dir|
      from=O.position
      actual=O::DIRS.fetch(dir)
      need(water?(from[1,2]) && [from[1]+actual[0],from[2]+actual[1]]==xy && water?(xy) &&
           $PokemonGlobal.surfing && $game_player.passable?(from[1],from[2],dir),"Caminho StillWater não passou")
      Q.advance([r,*xy],true,false,dir)
      visited<<O.position[1,2]
    end
    legs<<visited.length-1
    landed=Q.advance(land,false,false,4)
    O.on_foot!
    need(visited==PATH && landed==[*land,0] && O.position==land && land!=shore && O.dry_tile?(land[1,2]),
      "Desembarque não atingiu margem distinta")

    Q.phase("R42_NATIVE_MORTAR_WEST_MOUTH_AND_RETURN")
    legs<<O.dry_walk(mouth)
    art=[$game_map.data[29,23,2],$game_map.data[29,23,1],$game_map.data[29,23,0]].reject(&:zero?)
    need(O.position==mouth && art==[838,396] && O.dry_tile?(mouth[1,2]) &&
         $game_map.events.empty? && !pbMapInterpreter.running?,"Soleira de Mt. Mortar não corresponde")
    mt=[*O.position,*art]
    legs<<O.dry_walk(home)
    delta=Q.count.zip(before).map { |x,y| x-y }
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    expected_bag=Marshal.load(bag)
    need(legs==[19,9,3,17] && delta==[39,11,1,50] && gate==[1,2,3,0] && prompts[:surf].length==1 &&
      boarded==[r,32,29,1] && O.position==home && $stats.bump_count==bumps &&
      expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges && Marshal.dump(flags)==old_flags &&
      BlueRegions.local_achievements(state,"JOHTO").sort==["FOG","MINERAL"] &&
      !defined?(BlueJohtoMahogany) && Marshal.dump($game_switches)==switches &&
      Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==saves &&
      $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[r] &&
      !$game_temp.player_transferring && !pbMapInterpreter.running? &&
      [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
        [badge.owner,badge.source_location],"Retorno e isolamento divergiram: #{legs.inspect} #{delta.inspect}")
    O.on_foot!
    data=[home,legs,gate,taught,boarded+landed,[visited.length,6],mt,O.position,
          [*delta,Dir.children(SaveData::SAVE_DIR).size,$stats.bump_count-bumps]]
    File.binwrite(out,(["JOHTO_R42_MORTAR_APPROACH_RESULT_V1",token]+data.map { |a| a.join(",") }).join(LF)+LF)
  ensure
    Q.instance_variable_set(:@active,false)
    @armed=false
    scene.dispose if scene
  end
end
