# frozen_string_literal: true
require_relative "alola_route01_primary_lab_admission"
require_relative "alola_route01_primary_hala_event"
require_relative "alola_route01_primary_rotom_dex"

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
      return false unless [data.width,data.height]==[20,16] && data.events.keys.sort==[1,2]
      door=data.events[1]
      page=door.pages.first
      commands=page.list
      door.name==RETURN && [door.x,door.y,page.trigger]==[10,14,0] &&
        commands.map(&:code)==[201,0] && commands[0].parameters==[0,ADMIT::ROUTE,*ADMIT::APPROACH,2,0] &&
        BlueAlolaPrimaryLabStory.anchor?(data.events[2])
    rescue Errno::ENOENT
      false
    end

    def announce(text); pbMessage(text); end
  end
end

module BlueAlolaPrimaryLabStory
  POLICY=BlueAlolaPrimaryRotomDex
  DEX=BlueAlolaPrimaryIkiPokedex
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  FIELD=POLICY::FIELD
  NAME="Alola: Kukui no laboratorio"
  CALL="BlueAlolaPrimaryLabStory.interact"
  APPROACH=[6031,10,8].freeze
  LINES=["Kukui: Rotom, que tal dar uma força a este Treinador?",
         "Rotom Dex: Prazer! Vamos à Escola de Treinadores!"].freeze

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end

    def anchor?(event)
      return false unless event && [event.id,event.name,event.x,event.y]==[2,NAME,10,7]
      page=event.pages.first
      page && page.trigger==0 && page.graphic.character_name==BlueAlolaPrimaryNebbyEntry::CHARACTER &&
        !page.through && commands?(page.list)
    end

    def commands?(list)
      list && list.map(&:code)==[355,0] && list[0].parameters==[CALL] && list[1].parameters==[]
    end

    def owns_actor?
      return false unless HA.position==APPROACH && $game_player.direction==8 &&
        [$game_map.width,$game_map.height]==[20,16] && pbMapInterpreter.running?
      actor=$game_map.events[2]
      actor && pbMapInterpreter.get_self.equal?(actor) && !actor.through &&
        [actor.id,actor.name,actor.x,actor.y,actor.trigger]==[2,NAME,10,7,0] &&
        actor.character_name==BlueAlolaPrimaryNebbyEntry::CHARACTER && commands?(actor.list)
    end

    def state
      player=$player
      return nil unless player
      preliminary=DEX.expected_record
      native_dex=!!(preliminary && player.has_pokedex==true && player.pokedex.is_a?(Player::Pokedex) &&
        $PokemonGlobal.instance_variable_get(DEX::FIELD)==preliminary)
      {journey:$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY),
       victory:$PokemonGlobal.instance_variable_get(HALA::VICTORY_FIELD),
       reward:$PokemonGlobal.instance_variable_get(HALA::RING_FIELD),
       inventory:HALA::REWARD.inventory,trainer_id:player.id,native_dex:native_dex}
    end

    def upgraded?
      inputs=state
      !!(inputs && POLICY.upgraded?(current:$PokemonGlobal.instance_variable_get(FIELD),**inputs))
    end

    def interact
      @last_result=:unavailable
      return @last_result unless owns_actor? && (inputs=state)
      result,receipt=POLICY.interact(kukui_owned:true,current:$PokemonGlobal.instance_variable_get(FIELD),**inputs)
      if result==:upgraded
        $PokemonGlobal.instance_variable_set(FIELD,receipt)
        LINES.each { |text| announce(text) }
      end
      @last_result=result
    end

    def announce(text); pbMessage(text); end
  end
end
