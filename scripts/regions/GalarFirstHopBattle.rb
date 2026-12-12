# Postwick's first Hop battle. Pure source until a verified local Action binds it.
# Original Postwick setting: https://www.pokemon.com/us/features/remember-the-region-galar-spotlight
# Actual battle capture: https://www.youtube.com/watch?v=OgVBT_TDXOI
# Team/can-lose cross-check: https://bulbapedia.bulbagarden.net/wiki/Hop/Sword_and_Shield#First_battle
module BlueGalarFirstHopBattle
  extend self

  FIGHTER=:BLUE_GALAR_HOP_QA
  EVENT_NAME="GALAR_B01_HOP_FIRST_BATTLE".freeze
  MAP=7000
  EVENT=3
  STAND=[42,16].freeze
  ACTOR=[41,16].freeze
  DIRECTION=4
  KEY=:@blue_galar_first_hop_battle_v1
  MILESTONE="galar.story.first-hop-battle.v1".freeze
  WOOL=[:WOOLOO,3,[:TACKLE].freeze,:RUNAWAY].freeze
  TEAMS={
    GROOKEY: [0,[:SOBBLE,5,[:POUND,:GROWL].freeze,:TORRENT].freeze].freeze,
    SCORBUNNY: [1,[:GROOKEY,5,[:SCRATCH,:GROWL].freeze,:OVERGROW].freeze].freeze,
    SOBBLE: [2,[:SCORBUNNY,5,[:TACKLE,:GROWL].freeze,:BLAZE].freeze].freeze
  }.freeze

  def completion_receipt
    return nil unless $PokemonGlobal && $player
    o=BlueGalarApprovedOpening.starter_receipt
    r=$PokemonGlobal.instance_variable_get(KEY)
    return nil unless o && r.is_a?(Hash) && r.size==5 &&
      r[:schema]==1 && r[:milestone]==MILESTONE && [1,2,5].include?(r[:decision]) &&
      r[:owner_id]==$player.id && r[:owner_id]==o[:owner_id] && r[:starter_personal_id]==o[:personal_id]
    r.dup.freeze
  end

  # Only the live, compiler-backed NPC instance for this exact native Action
  # may retain its authored tutorial team through the shared campaign.
  # Matching a trainer type/name or calling outside this event is insufficient.
  def authored_opponents?(trainers)
    return false unless @battle && $player.equal?(@battle[0]) &&
      $PokemonGlobal.equal?(@battle[1]) && $player.party.first.equal?(@battle[2])
    foes=Array(trainers)
    foes.length==1 && foes.first.equal?(@battle[3]) && contact?(@battle[4])
  end

  def challenge(interpreter)
    return :wrong_contact unless contact?(interpreter)
    return :already_battled if completion_receipt
    base=BlueGalarApprovedOpening.starter_receipt
    return :not_ready unless base && BlueGalarApprovedOpening.starter_in_current_party? &&
                             $player.party.size==1 && $player.party.first.able?
    return :busy if @battle
    version,other=TEAMS.fetch(base[:species])
    hop=compiled_team(version,other)
    return :data_missing unless hop
    return :declined unless pbConfirmMessage(_INTL("Hop: Quer batalhar comigo agora?"))
    return :wrong_contact unless contact?(interpreter) &&
      BlueGalarApprovedOpening.starter_receipt==base && BlueGalarApprovedOpening.starter_in_current_party?
    player,metadata,initial=$player,$PokemonGlobal,$player.party.first
    register_end_hook
    @battle=[player,metadata,initial,hop,interpreter].freeze
    @decision=nil
    # Passing the genuine PBS-derived NPCTrainer preserves this authored
    # tutorial roster through native loading. The shared Blue campaign also
    # recognizes only this exact live Action's opponent instance.
    # Outcome variable zero requests no event-variable storage; the native
    # end-battle event records the outcome for this one scoped battle.
    setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
    won=TrainerBattle.start(hop)
    value=@decision
    return :not_completed unless [1,2,5].include?(value) && won==(value==1) &&
      $player.equal?(player) && $PokemonGlobal.equal?(metadata) && $player.party.first.equal?(initial) &&
      initial.personalID==base[:personal_id] && initial.owner.id==base[:owner_id] && contact?(interpreter)
    metadata.instance_variable_set(KEY,{schema:1,milestone:MILESTONE,decision:value,
      owner_id:base[:owner_id],starter_personal_id:base[:personal_id]}.freeze)
    :completed
  ensure
    if player && @battle && @battle.first.equal?(player)
      @battle=@decision=nil
    end
  end

  def roster(trainer)
    trainer.party.map{|m|[m.species,m.level,m.moves.map(&:id),m.ability_id]}
  end

  def compiled_team(version,second)
    row=GameData::Trainer.try_get(FIGHTER,"Hop",version)
    return nil unless row && row.items.empty? && row.pokemon.length==2
    trainer=row.to_trainer
    return nil unless trainer.trainer_type==FIGHTER && trainer.items.empty? &&
      roster(trainer)==[WOOL,second] && trainer.party.all?{|mon|mon.male? && mon.item.nil?}
    trainer
  end

  private

  def contact?(interpreter)
    return false unless interpreter && $game_system && interpreter.equal?($game_system.map_interpreter) &&
      interpreter.running? && $game_map && $game_map.map_id==MAP && $game_player &&
      [$game_player.x,$game_player.y]==STAND && $game_player.direction==DIRECTION &&
      defined?(BlueRegions) && BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
    actor=$game_map.events[EVENT]
    actor && actor.equal?(interpreter.get_self) && actor.name==EVENT_NAME &&
      actor.trigger==0 && [actor.x,actor.y]==ACTOR
  end

  def register_end_hook
    return if @observer
    EventHandlers.add(:on_end_battle,:blue_galar_first_hop_battle,
      proc do |decision, can_lose|
        next unless @battle && can_lose && $player.equal?(@battle[0]) && $PokemonGlobal.equal?(@battle[1])
        raise "More than one engine result for the first Hop battle" unless @decision.nil?
        @decision=decision
      end)
    @observer=true
  end
end
