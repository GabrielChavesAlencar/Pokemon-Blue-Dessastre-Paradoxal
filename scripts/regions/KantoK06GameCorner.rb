# Author-owned guard for the first Rocket entrance. This module is not loaded
# by the production installer until the maps and trainer are integrated.
module BlueKantoGameCorner
  CORNER_SOURCE = 129
  ENTRY_SOURCE = 131
  GUARD_EVENT = 54
  POSTER_EVENT = 52
  GUARD_KEY = "KANTO_GAME_CORNER_WATCH_054".freeze
  TRAINER_TYPE = :BLUE_KANTO_ROCKET
  TRAINER_NAME = "Game Corner Guard".freeze

  def self.corner_event?(event, id)
    return false unless $game_map && $PokemonGlobal && BlueKantoPilot.kanto_current?
    map = BlueKantoPilot.kanto_map_id(CORNER_SOURCE)
    return false unless map && $game_map.map_id == map
    return false unless event && $game_map.events[id].equal?(event)
    entry = BlueKantoPilot.kanto_map_id(ENTRY_SOURCE)
    !!(entry && entry != map)
  end

  def self.guard_won?
    wins = BlueKantoPilot.progress["pilot_wins"]
    wins.is_a?(Array) && wins.include?(GUARD_KEY)
  end

  def self.challenge(event)
    return false unless corner_event?(event, GUARD_EVENT)
    return true if guard_won?
    # Same battle path as other Kanto encounters: keeps blackout and balancing.
    # A dedicated trainer name prevents generic legacy "Grunt" wins colliding.
    return false unless BlueKantoPilot.battle(TRAINER_TYPE, TRAINER_NAME, GUARD_KEY)
    guard_won?
  end

  def self.poster_open?(event)
    corner_event?(event, POSTER_EVENT) && guard_won?
  end
end
