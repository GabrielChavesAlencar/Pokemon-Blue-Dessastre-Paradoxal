# frozen_string_literal: true
require_relative "alola_route01_primary_lab_admission"
require_relative "alola_route01_primary_hala_event"

# The validated exterior facade is staged independently of the interior.
# There is deliberately no Transfer Player command in this event.
module BlueAlolaPrimaryLabDoor
  ADMIT=BlueAlolaPrimaryLabAdmission
  HALA=BlueAlolaPrimaryHalaHandoff
  HA=BlueAlolaFirstHauPrimary
  NAME="Alola: porta do laboratório de Kukui"
  CALL="BlueAlolaPrimaryLabDoor.interact"

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end

    def owned?
      map=$game_map
      return false unless HA.position==[ADMIT::ROUTE,*ADMIT::APPROACH] && $game_player.direction==8 &&
        [map.width,map.height]==[68,65] && pbMapInterpreter.running?
      actor=map.events[5]
      return false unless actor && pbMapInterpreter.get_self.equal?(actor) &&
        [actor.id,actor.name,actor.x,actor.y,actor.trigger]==[5,NAME,*ADMIT::DOOR,0] &&
        actor.character_name==BlueAlolaPrimaryNebbyEntry::CHARACTER && !actor.through
      list=actor.list
      list && list.map(&:code)==[355,0] && list[0].parameters==[CALL] && list[1].parameters==[]
    end

    def interact
      return @last_result=:unavailable unless owned?
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      return @last_result=:unavailable unless journey.is_a?(Hash) && $player && journey["trainer"]==$player.id
      ready=ADMIT.allowed?(journey:journey,victory:$PokemonGlobal.instance_variable_get(HALA::VICTORY_FIELD),
        reward:$PokemonGlobal.instance_variable_get(HALA::RING_FIELD),inventory:HALA::REWARD.inventory)
      @last_result=ready ? :ready_but_sealed : :locked_for_festival
      announce(ready ? "O laboratório ainda não está acessível nesta versão." :
        "A visita ao laboratório acontece depois do festival de Iki.")
      @last_result
    end

    def announce(text); pbMessage(text); end
  end
end
