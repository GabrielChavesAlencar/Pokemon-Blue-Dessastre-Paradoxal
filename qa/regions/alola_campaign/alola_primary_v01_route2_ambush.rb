# frozen_string_literal: true
require_relative "alola_primary_v01_route2_land"

# Candidate only: exact USUM first-southern-grass encounter. The ordinary Land
# tables and the Crabrawler/Beach stage have separate ownership.
module BlueAlolaV01Route2Ambush
  LAND = BlueAlolaV01Route2Land
  NORTH = BlueAlolaV01HauoliNorth
  SEAL = BlueAlolaV01School
  KEY = "alola:usum:route_02:ambush"
  FIELD = :@blue_alola_v01_route2_ambush
  STEP_HOOK = :blue_alola_v01_route2_ambush_step
  END_HOOK = :blue_alola_v01_route2_ambush_end
  MOVES = [:LEER,:WRAP,:POISONSTING,:BITE].freeze
  TERMINAL = {1=>"defeated",3=>"escaped",4=>"captured"}.freeze

  def self.state
    scope=NORTH.ready? && SEAL.seal(KEY)
    return :invalid unless scope
    row=$PokemonGlobal.instance_variable_get(FIELD)
    return :pending if row.nil?
    return :invalid unless row.is_a?(Hash) && row.size==scope.size+1 &&
      row.reject { |k,_| k=="outcome" }==scope && TERMINAL.value?(row["outcome"])
    :done
  end

  def self.site?
    return false unless LAND.owns_map? && $game_player && !$PokemonGlobal.surfing
    xy=[$game_player.x,$game_player.y]
    LAND::CELLS[xy]==:south && $game_map.terrain_tag(*xy).land_wild_encounters
  end

  def self.pending_here?
    site? && state==:pending
  end

  # Only the step hook can set @token. No turning or direct interaction
  # can consume this scene. Compiled engine order needs to be checked.
  def self.install!
    EventHandlers.add(:on_player_step_taken_can_transfer,STEP_HOOK,proc do |handled|
      next if handled[0] || @token || !pending_here? || !$scene.is_a?(Scene_Map) ||
        $game_player.move_route_forcing || pbMapInterpreterRunning? || $game_temp.in_menu ||
        $game_temp.player_transferring || $game_temp.in_battle || !$player.able_party.any?
      next if $DEBUG || BattleCreationHelperMethods.skip_battle? ||
        !$game_temp.battle_rules.empty?
      @token=Object.new
      begin
        handled[0]=start_from_step(@token)
      ensure
        @token=nil
        $game_temp.encounter_triggered=false if handled[0]
      end
    end)
    PokemonEncounters.prepend(OrdinaryTurnGuard) unless PokemonEncounters.ancestors.include?(OrdinaryTurnGuard)
    BattleCreationHelperMethods.singleton_class.prepend(SceneHook) unless
      BattleCreationHelperMethods.singleton_class.ancestors.include?(SceneHook)
  end

  def self.active?
    !!@seed && !!@token
  end

  def self.start_from_step(token)
    return false unless @token && @token.equal?(token) && pending_here? &&
      !$game_temp.in_battle && !$game_temp.player_transferring
    origin=$PokemonGlobal
    scope=SEAL.seal(KEY)
    @seed=Pokemon.new(:EKANS,10)
    @seed.ability=:INTIMIDATE
    @seed.item=nil
    @seed.moves=MOVES.map { |m| Pokemon::Move.new(m) }
    EventHandlers.add(:on_end_battle,END_HOOK,proc { |result,_| @outcome=result })
    setBattleRule("single","outcomevar",-1)
    raw=WildBattle.start_core(@seed)
    raise "Ekans native decision mismatch" unless @battle && raw==@terminal && raw==@outcome
    if TERMINAL.key?(raw)
      raise "Ekans save owner changed" unless $PokemonGlobal.equal?(origin) &&
        state==:pending && SEAL.seal(KEY)==scope
      origin.instance_variable_set(FIELD,scope.merge("outcome"=>TERMINAL.fetch(raw)).freeze)
    end
    true # Even a loss must suppress a second same-step normal encounter.
  ensure
    if @token && @token.equal?(token)
      EventHandlers.remove(:on_end_battle,END_HOOK)
      $game_temp.clear_battle_rules
      @seed=@scene_battle=@battle=@terminal=@outcome=nil
    end
  end

  # The exact packed Blue WildTeams initializer can honor this one-instance
  # guard. The ordinary wild and trainer scaling paths must stay untouched.
  def self.keep_fixed?(battle,args)
    return false unless active? && pending_here? && (args[4].nil? || Array(args[4]).empty?) &&
      args[2].is_a?(Array) && args[2].one? && args[2].first.equal?(@seed)
    raise "Ekans battle initialized twice" if @battle
    @battle=battle
    true
  end

  def self.started(battle)
    foe=battle.pbParty(1).compact
    pkmn=foe.first
    # Without campaign scaling there is no packed callback to bind @battle.
    @battle=battle if active? && !@battle && !BlueCampaign.active? && pkmn.equal?(@seed)
    raise "wrong scripted Ekans" unless active? && pending_here? && @battle.equal?(battle) &&
      !@scene_battle && battle.wildBattle? && !battle.trainerBattle? && foe.one? &&
      pkmn.personalID==@seed.personalID &&
      [pkmn.species,pkmn.level,pkmn.ability_id,pkmn.item_id,pkmn.moves.map(&:id)]==
        [:EKANS,10,:INTIMIDATE,nil,MOVES]
    @scene_battle=battle
  end

  def self.ended(battle,decision)
    raise "unowned Ekans decision" unless @scene_battle.equal?(battle) && battle.decision==decision &&
      @terminal.nil?
    @terminal=decision
  end

  module OrdinaryTurnGuard
    def encounter_possible_here?
      return false if BlueAlolaV01Route2Ambush.pending_here?
      super
    end
  end

  module SceneWitness
    def pbStartBattle(battle)
      super
      BlueAlolaV01Route2Ambush.started(battle)
    end
    def pbEndBattle(decision)
      BlueAlolaV01Route2Ambush.ended(@battle,decision)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(SceneWitness) if BlueAlolaV01Route2Ambush.active?
      scene
    end
  end
end
