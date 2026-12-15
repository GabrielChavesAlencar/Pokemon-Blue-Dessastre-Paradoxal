# Runtime callbacks referenced by the native Kanto events carried over from POCO.
# Does not install any hooks or load any Android bootstrap.
module BlueKantoWestSouth
  ACTIVE_MAPS = [365,369,650].freeze

  def self.mine?(map_id,event_id)
    return false unless ACTIVE_MAPS.include?(map_id) && $game_map &&
      $game_map.map_id == map_id && $game_map.events.key?(event_id)
    actor = pbMapInterpreter.get_self if pbMapInterpreterRunning?
    actor && actor.id == event_id
  end

  def self.clear(map_id,event_ids)
    return false unless $game_map && $game_map.map_id == map_id && $game_self_switches
    event_ids.each { |id| $game_self_switches[[map_id,id,"A"]] = true }
    $game_map.need_refresh = true
    true
  end

  def self.pickup(map_id,event_id,kind)
    return false unless mine?(map_id,event_id) && $bag && GameData::Item.exists?(kind)
    return false if $game_self_switches[[map_id,event_id,"A"]]
    return false unless pbReceiveItem(kind)
    clear(map_id,[event_id])
  end

  def self.can_fight?(count)
    $player && $game_temp && $player.party.count { |pkmn|
      pkmn && !pkmn.egg? && !pkmn.fainted?
    } >= count && !BattleCreationHelperMethods.skip_battle?
  end

  def self.bind_event_teams(teams)
    raise "Expected 22 Kanto event bindings" unless teams.size == 22 &&
      teams.keys.all? { |map_id,event_id| [365,650].include?(map_id) && event_id > 0 }
    @event_teams = teams.freeze
  end

  def self.fight(map_id,event_id)
    return false unless mine?(map_id,event_id) && @event_teams
    match = @event_teams[[map_id,event_id]]
    return false unless match
    type,name,ids = match
    return false if ids.any? { |id| $game_self_switches[[map_id,id,"A"]] }
    unless can_fight?(ids.size)
      pbMessage(_INTL("Traga {1} Pokémon em condição de batalhar.", ids.size))
      return false
    end
    setBattleRule("double") if ids.size == 2
    # This is one original trainer record even for paired actors. Do not look
    # for a second unrelated trainer through the engine's simultaneous trigger.
    outcome = TrainerBattle.start_core(type,name,0)
    outcome == 1 && clear(map_id,ids)
  end

  def self.snorlax
    return false unless mine?(650,1) && !$game_self_switches[[650,1,"A"]]
    unless $bag && $bag.has?(:POKEFLUTE)
      pbMessage(_INTL("Snorlax bloqueia o caminho. Um som conhecido pode acordá-lo."))
      return false
    end
    unless can_fight?(1)
      pbMessage(_INTL("Você precisa de um Pokémon em condição de batalhar."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Usar a Poké Flauta?"))
    return false unless can_fight?(1)
    Pokemon.play_cry(:SNORLAX)
    # Distinguish the actual engine decisions. Defeat or draw do not remove
    # Snorlax. A real retreat, capture, or knockout ends this road encounter.
    outcome = WildBattle.start_core(:SNORLAX,30)
    [1,3,4].include?(outcome) && clear(650,[1])
  end
end
