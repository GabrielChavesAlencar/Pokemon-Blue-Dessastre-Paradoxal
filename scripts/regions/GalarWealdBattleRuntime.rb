# Detached runtime adapter for the first Slumbering Weald visit.
# Exact verified Essentials engine: Pokemon-Decades ff6091b23603b3298ad72a7584b02a51e1d01c0e.
# No map registration, save/progress flags, reward, callback at file load, or global overrides.
module BlueGalarWealdBattleRuntime
  extend self

  MID=7022
  ART="195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261".freeze
  E={
    first: [7201,"GALAR_WEALD_STORY_FIRST_SKWOVET".freeze,[39,65].freeze,:SKWOVET,2].freeze,
    rookidee: [7202,"GALAR_WEALD_STORY_ROOKIDEE".freeze,[27,31].freeze,:ROOKIDEE,2].freeze,
    second: [7203,"GALAR_WEALD_STORY_SECOND_SKWOVET".freeze,[35,28].freeze,:SKWOVET,3].freeze,
    fog: [7204,"GALAR_WEALD_STORY_FOG".freeze,[37,27].freeze,nil,nil].freeze
  }.freeze
  START_OBSERVER=:blue_galar_weald_scoped_start
  END_OBSERVER=:blue_galar_weald_scoped_end
  WILD_RULES=["single","cannotLose","canRun","disablePokeBalls","setStyle","noPartner","outcomeVar",0].freeze
  FOG_RULES=["single","canLose","cannotRun","cannotSwitch","disablePokeBalls","noExp","noMoney",
             "setStyle","noPartner","outcomeVar",0].freeze
  HERO=[:ZACIAN,:ZAMAZENTA].freeze

  # This receives a trusted *future* map mount and ordered story attestation,
  # never controls supplied by an RMXP event, saved flag, or battle caller.
  # Keep the exact recipe pinned. The emitter for story state is not this module.
  def configure!(revision:, attest:, appearance:)
    raise ArgumentError,"cannot replace Weald binding" if @attest || @active
    raise ArgumentError,"unverified Weald binding" unless revision==ART && attest.is_a?(Proc) && appearance.is_a?(Proc)
    @attest,@appearance=attest,appearance
    nil
  end

  def encounter(interpreter, key)
    raise ArgumentError,"not a Weald wild contact" unless E.key?(key) && key!=:fog
    return :busy if @active
    ctx=verified_contact(interpreter,key)
    return :not_ready unless ctx && ctx[4].able? && clean_battle?
    species,level=E.fetch(key)[3,2]
    return :data_missing unless GameData::Species.exists?(species)
    mine=Object.new
    @active=mine
    started=0
    answers=[]
    EventHandlers.add(:on_start_battle,START_OBSERVER,proc do
      started+=1 if @active.equal?(mine) && same_world?(ctx)
    end)
    EventHandlers.add(:on_end_battle,END_OBSERVER,proc do |outcome,can_lose|
      answers << outcome if @active.equal?(mine) && same_world?(ctx) && can_lose==false
    end)
    setBattleRule(*WILD_RULES)
    # Returns the numeric result, not WildBattle.start's ambiguous Boolean.
    # start_core also avoids roaming override and random-encounter chain hooks.
    result=WildBattle.start_core(species,level)
    return :not_completed unless started==1 && answers==[result] && same_world?(ctx)
    return :loss_retry if [2,5].include?(result)
    return :not_completed unless [1,3].include?(result) && verified_contact(interpreter,key)==ctx
    result==1 ? :won : :fled
  ensure
    if mine && @active.equal?(mine)
      EventHandlers.remove(:on_start_battle,START_OBSERVER)
      EventHandlers.remove(:on_end_battle,END_OBSERVER)
      $game_temp.clear_battle_rules if $game_temp.equal?(ctx[2])
      @active=nil
    end
  end

  # Story apparition remains an ephemeral, instance-scoped real Battle. No
  # start/end handler, ordinary encounter, stats, reward, or capture pipeline.
  def fog(interpreter)
    return :busy if @active
    ctx=verified_contact(interpreter,:fog)
    return :not_ready unless ctx && ctx[4].able? && clean_battle?
    appearance=@appearance.call(ctx[3])
    return :data_missing unless HERO.include?(appearance) && GameData::Species.exists?(appearance)
    mine=Object.new
    @active=mine
    starter=Marshal.load(Marshal.dump(ctx[4]))  # Keep combat UI/PP on a disposable clone.
    foe=Pokemon.new(appearance,5)
    foe.name="???"
    scene=BattleCreationHelperMethods.create_battle_scene
    scene.extend(FogSceneView)
    battle=Battle.new(scene,[starter],[foe],[ctx[0]],nil)
    battle.extend(FogTurns)
    battle.internalBattle=false
    setBattleRule(*FOG_RULES)
    BattleCreationHelperMethods.prepare_battle(battle)
    ctx[2].clear_battle_rules
    outcome=nil
    pbFadeOutIn { pbSceneStandby { outcome=battle.pbStartBattle } }
    return :not_completed unless outcome==0 && battle.weald_finished? &&
      verified_contact(interpreter,:fog)==ctx && same_world?(ctx)
    :fog_disperse
  ensure
    if mine && @active.equal?(mine)
      $game_temp.clear_battle_rules if $game_temp.equal?(ctx[2])
      @active=nil
    end
  end

  module FogTurns
    # Only extended onto our one encounter Battle. The stock command/move menus
    # run normally. The attack phase is reached only by a registered Fight move.
    def pbFightMenu(idx)
      ok=super
      @weald_committed=(idx==0 && ok && @choices[idx][0]==:UseMove)
      ok
    end

    def pbRunMenu(_idx)
      pbDisplay(_INTL("Você não consegue fugir da névoa."))
      false
    end
    def pbItemMenu(*)
      pbDisplay(_INTL("A névoa impede o uso da mochila."))
      false
    end
    def pbPartyMenu(*)
      pbDisplay(_INTL("A névoa impede trocar de Pokémon."))
      false
    end
    def pbCanMegaEvolve?(*); false; end
    def pbSetSeen(*); end
    def pbOnAllBattlersEnteringBattle; end
    def pbEndOfRoundPhase; end

    def pbAttackPhase
      # Foreign/forced non-Fight commands must fail closed without a result.
      return pbAbort unless @weald_committed && @choices[0][0]==:UseMove
      @weald_committed=false
      @scene.pbBeginAttackPhase
      @weald_turns=(@weald_turns || 0)+1
      @scene.weald_hide_apparition(@weald_turns)
      pbDisplay(_INTL("O ataque não fez efeito. A névoa ficou mais densa."))
      return if @weald_turns<3
      pbDisplay(_INTL("A névoa cobriu tudo."))
      @weald_finished=true
      # The exact engine catches this in pbStartBattle, returns 0, and closes
      # the scene. This is neither win, loss, flee, capture nor legendary choice.
      pbAbort
    end

    def weald_finished?
      @weald_finished==true && @weald_turns==3
    end
  end

  module FogSceneView
    def pbStartBattle(battle)
      super
      weald_hide_apparition(0)
    end
    def pbBeginCommandPhase
      super
      weald_hide_apparition(@weald_density || 0)
    end
    def weald_hide_apparition(density)
      # Scene-bound visual. Only the foe box/sprite are touched; no Pokédex
      # data or version choice. A fuller fog animation remains art QA.
      data=@sprites.fetch("dataBox_1")
      sprite=@sprites.fetch("pokemon_1")
      data.visible=false
      data.opacity=0
      sprite.color=Color.new(20+12*density,35+12*density,42+13*density,255)
      @weald_density=density
    end
  end

  private

  def same_world?(ctx)
    $player.equal?(ctx[0]) && $PokemonGlobal.equal?(ctx[1]) && $game_temp.equal?(ctx[2])
  end

  def clean_battle?
    $DEBUG==false && $game_temp.battle_rules.empty? && !$PokemonGlobal.partner &&
      !BattleCreationHelperMethods.skip_battle?
  end

  def verified_contact(interpreter,key)
    data=E[key]
    return nil unless @attest && data && interpreter && $game_system &&
      interpreter.equal?($game_system.map_interpreter) && interpreter.running? &&
      $game_map && $game_map.map_id==MID && $game_player &&
      [$game_player.x,$game_player.y]==data[2] && $player && $PokemonGlobal && $game_temp
    e=$game_map.events[data[0]]
    return nil unless e && e.equal?(interpreter.get_self) && e.trigger==1 && e.name==data[1] && [e.x,e.y]==data[2]
    return nil unless defined?(BlueRegions) && BlueRegions.snapshot&.fetch("current",nil)=="GALAR" &&
      defined?(BlueGalarFirstHopBattle) && defined?(BlueGalarApprovedOpening)
    h=BlueGalarFirstHopBattle.completion_receipt
    s=BlueGalarApprovedOpening.starter_receipt
    return nil unless h && s && h[:owner_id]==s[:owner_id] && s[:owner_id]==$player.id &&
      h[:starter_personal_id]==s[:personal_id] && [1,2,5].include?(h[:decision])
    mon=$player.party.find{|p| p.personalID==s[:personal_id] && p.owner.id==$player.id}
    return nil unless mon && @attest.call(key,$game_map,e,interpreter,s)==true
    [$player,$PokemonGlobal,$game_temp,s,mon]
  end
end
