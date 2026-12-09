# frozen_string_literal: true
require_relative "alola_route01_primary_lab_admission"
require_relative "alola_route01_primary_hala_event"

# Native command 201 runs only when the saved-journal door condition succeeds.
module BlueAlolaPrimaryLabDoor
  ADMIT=BlueAlolaPrimaryLabAdmission
  HALA=BlueAlolaPrimaryHalaHandoff
  HA=BlueAlolaFirstHauPrimary
  NAME="Alola: porta do laboratório de Kukui"
  CALL="BlueAlolaPrimaryLabDoor.allowed?"
  RETURN="Alola: saida do laboratorio"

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
      list && list.map(&:code)==[111,201,412,0] && list[0].parameters==[12,CALL] &&
        list[1].parameters==[0,ADMIT::LAB,10,13,8,0]
    end

    def allowed?
      @last_result=:unavailable
      return false unless owned?
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      return false unless journey.is_a?(Hash) && $player && journey["trainer"]==$player.id
      ready=ADMIT.allowed?(journey:journey,victory:$PokemonGlobal.instance_variable_get(HALA::VICTORY_FIELD),
        reward:$PokemonGlobal.instance_variable_get(HALA::RING_FIELD),inventory:HALA::REWARD.inventory)
      unless ready
        @last_result=:locked_for_festival
        announce("A visita ao laboratório acontece depois do festival de Iki.")
        return false
      end
      unless anchored_lab?
        @last_result=:ready_but_sealed
        return false
      end
      @last_result=:entering
      true
    end

    def anchored_lab?
      data=load_data("Data/Map6031.rxdata")
      return false unless [data.width,data.height]==[20,16] && data.events.keys==[1]
      door=data.events[1]
      page=door.pages.first
      commands=page.list
      door.name==RETURN && [door.x,door.y,page.trigger]==[10,14,0] &&
        commands.map(&:code)==[201,0] && commands[0].parameters==[0,ADMIT::ROUTE,*ADMIT::APPROACH,2,0]
    rescue Errno::ENOENT
      false
    end

    def announce(text); pbMessage(text); end
  end
end
