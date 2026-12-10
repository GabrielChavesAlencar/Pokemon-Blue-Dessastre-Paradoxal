# frozen_string_literal: true
require_relative "alola_route01_primary_lab_door"

module BlueAlolaPrimarySchoolyard
  HA=BlueAlolaFirstHauPrimary
  APPROACH=[6010,14,45].freeze
  LANDING=[6030,17,27].freeze
  ENTRY="Alola: entrada do patio da Escola"
  EXIT="Alola: saida do patio da Escola"
  CALL="BlueAlolaPrimarySchoolyard.allowed?"
  SIDE_PLACE=[6030,11,10].freeze
  INSIDE=[6030,5,47].freeze
  SIDE_NAME="Alola: entrada lateral da Escola"
  SIDE_EXIT="Alola: retorno lateral da Escola"
  SIDE_CALL="BlueAlolaPrimarySchoolyard.side_allowed?"

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end

    def owns_actor?
      map=$game_map
      return false unless HA.position==APPROACH && $game_player.direction==8 &&
        [map.width,map.height]==[68,65] && pbMapInterpreter.running?
      actor=map.events[6]
      return false unless actor && pbMapInterpreter.get_self.equal?(actor) && !actor.through &&
        [actor.id,actor.name,actor.x,actor.y,actor.trigger]==[6,ENTRY,14,44,0] &&
        actor.character_name==BlueAlolaPrimaryNebbyEntry::CHARACTER
      list=actor.list
      list && list.map(&:code)==[111,201,412,0] && list[0].parameters==[12,CALL] &&
        list[1].parameters==[0,*LANDING,8,0]
    end

    def anchored?
      yard=load_data("Data/Map6030.rxdata")
      return false unless [yard.width,yard.height]==[36,77] && yard.events.keys.sort==[1,2,3]
      door=yard.events[1]
      page=door.pages.first
      page && [door.id,door.name,door.x,door.y,page.trigger]==[1,EXIT,17,28,0] &&
        page.list.map(&:code)==[201,0] && page.list[0].parameters==[0,*APPROACH,2,0] &&
        side_anchored?(yard)
    rescue Errno::ENOENT
      false
    end

    def side_anchored?(yard)
      entry,exit=yard.events.values_at(2,3)
      return false unless entry && exit
      left,right=entry.pages.first,exit.pages.first
      left && right && [entry.id,entry.name,entry.x,entry.y,left.trigger]==[2,SIDE_NAME,12,10,0] &&
        [exit.id,exit.name,exit.x,exit.y,right.trigger]==[3,SIDE_EXIT,4,47,0] &&
        side_commands?(left.list) && right.list.map(&:code)==[201,0] &&
        right.list[0].parameters==[0,*SIDE_PLACE,4,0]
    end

    def side_commands?(list)
      list && list.map(&:code)==[111,201,412,0] && list[0].parameters==[12,SIDE_CALL] &&
        list[1].parameters==[0,*INSIDE,6,0]
    end

    def side_allowed?
      return false unless HA.position==SIDE_PLACE && $game_player.direction==6 &&
        pbMapInterpreter.running?
      actor=$game_map.events[2]
      actor && pbMapInterpreter.get_self.equal?(actor) && !actor.through &&
        [actor.id,actor.name,actor.x,actor.y,actor.trigger]==[2,SIDE_NAME,12,10,0] &&
        actor.character_name==BlueAlolaPrimaryNebbyEntry::CHARACTER && side_commands?(actor.list) &&
        anchored? && BlueAlolaPrimaryLabStory.upgraded?
    end

    def allowed?
      @last_result=:unavailable
      return false unless owns_actor?
      unless BlueAlolaPrimaryLabStory.upgraded?
        @last_result=:locked_for_rotom
        announce("Kukui ainda quer falar com você no laboratório.")
        return false
      end
      return false unless anchored?
      @last_result=:entering
      true
    end

    def announce(text); pbMessage(text); end
  end
end
