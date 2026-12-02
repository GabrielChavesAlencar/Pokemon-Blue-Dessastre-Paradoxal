# Independent native field-use qualification on the original Ecruteak pond.
module JohtoEcruteakPondSurfCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  STORY="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"Ecruteak QA Surf: #{msg}"); end
  def self.phase(text); File.binwrite(PHASE,text); end
  def self.n(n); n ? 1 : 0; end
  def self.active?; @active==true && $game_map&.map_id==@city; end

  # Stock Decades permits zero badges (count mode), and MUI may find a
  # compatible but untrained field user. Keep both behaviors unchanged outside
  # this disposable map, but require actual local Fog + HM03 + learned Surf here.
  def self.local_gate
    return 4 unless active? && O.position==[@city,41,36] && $game_player.direction==6 &&
      O.dry_tile?([41,36]) && $game_player.pbFacingTerrainTag.can_surf_freely &&
      !$PokemonGlobal.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.bicycle &&
      !$game_player.through && !$DEBUG && $game_map.events.empty? && !pbMapInterpreter.running?
    state=BlueJohtoEcruteak.record
    return 1 unless state && state["current"]=="JOHTO" &&
      BlueJohtoEcruteak.progress["ecruteak_surf_rewarded"]==true && $bag.quantity(:HM03)==1
    return 2 unless BlueJohtoEcruteak.fog_earned?
    actual=$player.pokemon_party.find { |p| !p.egg? && !p.fainted? && p.hasMove?(:SURF) }
    return 3 unless actual && BlueJohtoEcruteak.surf_allowed?(true)
    0
  end

  module ScopedInput
    def pbSurf
      q=JohtoEcruteakPondSurfCheck
      return super unless q.active?
      code=q.local_gate
      q.record_gate(code)
      return false unless code==0
      q.native_surf(self)
    end
    def pbConfirmMessage(*args,&block)
      q=JohtoEcruteakPondSurfCheck
      return super unless q.active? && q.mode
      q.record_prompt(args.first)
      true
    end
    def pbMessage(*args,&block)
      q=JohtoEcruteakPondSurfCheck
      return super unless q.active? && q.mode==:teach
      q.need(args.first.is_a?(String) && args.first.bytesize.between?(1,511),"Mensagem HM inválida")
      nil
    end
    private :pbSurf, :pbConfirmMessage, :pbMessage
  end

  module TeachingSelection
    def pbChooseMoveToForget(move)
      q=JohtoEcruteakPondSurfCheck
      return super unless q.active? && q.mode==:teach
      q.pick(@pokemon,move)
    end
  end

  def self.mode; @mode; end
  def self.record_gate(code); @gate<<code; end
  def self.record_prompt(text)
    need(text.is_a?(String) && text.bytesize.between?(1,511),"Prompt nativo inválido")
    @prompts.fetch(@mode)<<text
    need(@prompts[@mode].length<=(@mode==:teach ? 2 : 1),"Prompt inesperado")
  end
  def self.pick(pkmn,move)
    need(pkmn.equal?(@student) && move==:SURF && pkmn.numMoves==Pokemon::MAX_MOVES &&
         pkmn.moves[0].id!=:SURF && @picks.empty?,"Escolha nativa de movimento inválida")
    @picks<<pkmn.moves[0].id
    0
  end

  def self.native_surf(receiver)
    need(@mode.nil? && @prompts[:surf].empty? && @gate==[1,2,3,0],"Acionamento duplicado")
    @mode=:surf
    @native_surf.bind(receiver).call
  ensure
    @mode=nil
  end

  def self.teach(p,scene)
    hm=GameData::Item.get(:HM03)
    need(hm.id==:HM03 && hm.is_HM? && hm.is_machine? && !hm.consumed_after_use? && hm.move==:SURF &&
      $player.pokemon_party==[p] && p.compatible_with_move?(:SURF) && !p.hasMove?(:SURF) &&
      pbCheckUseOnPokemon(:HM03,p,scene) && $bag.quantity(:HM03)==1,"HM/alvo nativo divergiu")
    before=p.moves.map(&:id)
    need(before.size==Pokemon::MAX_MOVES,"Lista nativa Totodile divergiu: #{before.inspect}")
    @mode=:teach
    @student=p
    need(pbUseItemOnPokemon(:HM03,p,scene)==true,"pbUseItemOnPokemon recusou a HM03")
    need(p.moves.map(&:id)==[:SURF,*before.drop(1)] && $bag.quantity(:HM03)==1 &&
         @picks==before.take(1) && @prompts[:teach].length==2,"Ensino nativo não preservou HM03/slots")
    [1,@picks.size,@prompts[:teach].size,$bag.quantity(:HM03)]
  ensure
    @mode=nil
    @student=nil
  end

  def self.count
    [$stats.distance_walked,$stats.distance_surfed,$stats.surf_count,$player.autosave_steps||0]
  end
  def self.interact(dir)
    $game_player.turn_generic(dir)
    EventHandlers.trigger(:on_player_interact)
  end
  def self.refuse(point,code)
    before=count
    prior=@gate.length
    interact(6)
    need(@gate[prior..]==[code] && O.position==point && !$PokemonGlobal.surfing &&
         !($game_player.moving? || $game_player.jumping?) && count==before &&
         @prompts[:surf].empty? && !pbMapInterpreter.running?,"Recusa nativa #{code} divergente")
  end
  def self.advance(point,swim,board=false,dir=6)
    before=count
    if board
      interact(dir)
    else
      $game_player.move_generic(dir,true)
    end
    need(O.position==point && ($game_player.moving? || $game_player.jumping?) &&
      !$game_player.through && !$game_temp.player_transferring,
      "A engine não atravessou para #{point.inspect}, chegou em #{O.position.inspect}")
    deadline=System.uptime+6
    loop do
      Graphics.update
      $game_player.update
      break unless $game_player.moving? || $game_player.jumping?
      need(System.uptime<deadline,"Animação nativa não terminou")
    end
    expected=[before[0],before[1]+1,before[2]+n(board),before[3]+1]
    need(O.position==point && n($PokemonGlobal.surfing)==n(swim) && !$game_player.through &&
      !$game_temp.ending_surf && !$game_temp.surf_base_coords && count==expected && !pbMapInterpreter.running?,
      "Ação de água/terra divergente ponto=#{O.position.inspect} surf=#{$PokemonGlobal.surfing.inspect} contadores=#{count.inspect} esperados=#{expected.inspect}")
    [*point,n(swim)]
  end

  def self.run(cfg,out)
    lines=File.binread(cfg,241).split(LF,-1)
    need(lines.size==4 && lines[0]=="JOHTO_ECR_POND_CONFIG_V1" &&
      lines[1].length==24 && lines[1].delete("0123456789abcdef").empty? && lines[3]=="","Wire inválido")
    token=lines[1]
    @city=O.integers(lines[2],1).first
    need((800...1000).cover?(@city),"Disposição regional inválida")
    home=[@city,25,56]; shore=[@city,41,36]; water=[@city,42,36]; inner=[@city,43,36]
    phase("ECRUTEAK_POND_ORIGINAL_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load STORY
    stock=Object.instance_method(:pbSurf)
    native=Object.instance_method(:__followingpkmn__pbSurf)
    badge=Object.instance_method(:pbCheckHiddenMoveBadge)
    w,b,h=[stock,native,badge].map(&:source_location)
    need([stock,native,badge].all? { |m| m.owner==Object } &&
       stock.parameters==[[:rest,:args]] && w==["[Following Pokemon EX] Field Moves.rb",6] &&
       native.parameters.empty? && native.original_name==:pbSurf &&
       h && b==[h[0],h[1]+634],
       "Surf instalado ou alias stock divergiu: #{[w,b,h].inspect}")
    @native_surf=stock
    Object.prepend(ScopedInput)
    PokemonSummary_Scene.prepend(TeachingSelection)
    @active=true
    @gate=[]; @prompts={surf:[],teach:[]}; @picks=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      $bag.quantity(:HM03)==0 && Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] &&
      !$game_switches[97] && count[3]==0 && $game_map.events.empty? &&
      [$game_map.width,$game_map.height]==[82,64] && $map_factory.maps.compact.map(&:map_id)==[@city],
      "Instalação nativa não está isolada")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Progresso prévio inesperado")
    flags["ecruteak_visited"]=true # V25 context. No later gates or map rewards tested here.
    changes=Marshal.dump($game_switches)
    badges=$player.badges.dup
    old_bag=Marshal.dump($bag)
    before=count
    saves=$game_system.save_count
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    legs=[O.dry_walk(shore)]
    need(legs==[36] && O.dry_tile?(shore[1,2]) &&
      [water,inner].all? { |p| $game_map.terrain_tag(*p[1,2]).can_surf_freely } &&
      $game_map.passable?(41,36,6,$game_player) && count.zip(before).map { |x,y| x-y }==[36,0,0,36],
      "Margem/faceta donadora não é o percurso seco pinado")
    refuse(shore,1)

    phase("ECRUTEAK_POND_NATIVE_TEACH_HM03")
    # Reconstitute the exact owned reusable reward from V37; never claim a new gift.
    flags["ecruteak_surf_rewarded"]=true
    flags["dance_theater_rocket_defeated"]=true
    need($bag.add(:HM03,1) && $bag.quantity(:HM03)==1,"Objeto HM03 de V37 não montou")
    p=Pokemon.new(:TOTODILE,5)
    $player.party.replace([p])
    learned=teach(p,scene)

    phase("ECRUTEAK_POND_REGIONAL_FOG_HM03_AND_LEARNED_GATES")
    need(!BlueJohtoEcruteak.surf_allowed?(true) && !BlueJohtoEcruteak.fog_earned?,"Fog prévia indevida")
    refuse(shore,2) # item AND actual learned Surf, but no Fog
    # Reconstitute V36's prior regional Fog only; no writes to native badges.
    need(BlueRegions.award(state,"JOHTO","FOG") && BlueJohtoEcruteak.fog_earned? &&
      BlueJohtoEcruteak.surf_allowed?(true) && !BlueJohtoEcruteak.surf_allowed?(false) &&
      $player.badges==badges,"Fixture do recibo Fog não corresponde")
    untrained=Pokemon.new(:TOTODILE,5)
    need(untrained.compatible_with_move?(:SURF) && !untrained.hasMove?(:SURF),"Controle já sabe Surf")
    $player.party.replace([untrained])
    refuse(shore,3) # item AND Fog, but no learned Surf
    $player.party.replace([p])
    old=count
    interact(4)
    need(@gate==[1,2,3] && count==old && O.position==shore && !$PokemonGlobal.surfing,
      "Interação em terra desviou para Surf")

    phase("ECRUTEAK_POND_NATIVE_BOARD_AND_WATER_STEPS")
    wet=[advance(water,true,true),advance(inner,true),advance(water,true,false,4),
         advance(shore,false,false,4)]
    need(@gate==[1,2,3,0] && @prompts[:surf].length==1,"Surf não abriu um único prompt nativo")
    O.on_foot!
    phase("ECRUTEAK_POND_NATIVE_DRY_RETURN")
    legs<<O.dry_walk(home)
    expected_delta=count.zip(before).map { |x,y| x-y }
    expected_bag=Marshal.load(old_bag)
    need(expected_bag.add(:HM03,1) && Marshal.dump(expected_bag)==Marshal.dump($bag) &&
      expected_delta==[72,4,1,76] && legs==[36,36] && O.position==home &&
      $player.party==[p] && p.hasMove?(:SURF) && $player.badges==badges &&
      BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
      flags=={"ecruteak_visited"=>true,"ecruteak_surf_rewarded"=>true,"dance_theater_rocket_defeated"=>true} &&
      Marshal.dump($game_switches)==changes && Dir.empty?(SaveData::SAVE_DIR) &&
      $game_system.save_count==saves && [Object.instance_method(:pbCheckHiddenMoveBadge).owner,
      Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==[badge.owner,badge.source_location],
      "Fim divergiu: contadores=#{expected_delta.inspect}, pernas=#{legs.inspect}")
    O.on_foot!
    receipt=[home,legs,shore,@gate,learned,wet.flatten,[*expected_delta,Dir.children(SaveData::SAVE_DIR).size],O.position]
    File.binwrite(out,(["JOHTO_ECR_POND_RESULT_V1",token]+receipt.map { |v| v.join(",") }).join(LF)+LF)
  ensure
    @active=false
    @mode=nil
    scene.dispose if scene
  end
end
