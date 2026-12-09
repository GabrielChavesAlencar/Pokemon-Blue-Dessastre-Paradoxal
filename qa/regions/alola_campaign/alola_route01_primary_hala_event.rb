# frozen_string_literal: true
require_relative "alola_route01_primary_nebby_reward"
require_relative "alola_route01_primary_festival_admission"

module BlueAlolaPrimaryHalaHandoff
  HA=BlueAlolaFirstHauPrimary
  REWARD=BlueAlolaPrimaryNebbyReward
  CALL="BlueAlolaPrimaryHalaHandoff.interact"
  PLACE=[6000,14,2].freeze
  CHARACTER=BlueAlolaPrimaryNebbyEntry::CHARACTER
  TEXT="Hala: Obrigado por ajudar Lillie e Nebby."
  FESTIVAL_TEXT="Hala: Venha ao festival de Iki. Hau está esperando por você."
  FESTIVAL_FIELD=:@blue_alola_primary_festival_invitation

  class << self
    attr_reader :last_result
    def clear; @last_result=nil; end

    def owns?
      map=$game_map
      return false unless HA.position==PLACE && $game_player.direction==6 &&
        [map.width,map.height]==[29,27] && pbMapInterpreter.running?
      hala,lillie=map.events.values_at(3,4)
      return false unless hala && lillie && pbMapInterpreter.get_self.equal?(hala) &&
        [hala.id,hala.name,hala.character_name,hala.x,hala.y,hala.trigger]==[3,"Alola: Hala em Iki",CHARACTER,15,2,0] &&
        [lillie.id,lillie.name,lillie.character_name,lillie.x,lillie.y,lillie.trigger]==[4,"Alola: Lillie em Iki",CHARACTER,13,2,0]
      list=hala.list
      list && list.map(&:code)==[355,0] && list[0].parameters==[CALL] && list[1].parameters==[] &&
        lillie.list && lillie.list.map(&:code)==[0]
    end

    def interact
      result=report
      @last_result=(result==:already_reported ? invite_to_festival : result)
    end

    def report
      return :unavailable unless owns?
      status=REWARD.state
      return :already_reported if status==:reported
      return :unavailable unless status==:received
      old=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      $PokemonGlobal.instance_variable_set(REWARD::FIELD,old.merge("stage"=>"reported").freeze)
      announce(TEXT)
      :reported
    end

    def invite_to_festival
      return :unavailable unless owns? && REWARD.state==:reported
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      return :unavailable unless journey.is_a?(Hash) && $player && journey["trainer"]==$player.id
      current=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
      gate=BlueAlolaPrimaryFestivalAdmission.build(journey:journey,hau:HA.receipt,report:current,
        presented_report:current,inventory:REWARD.inventory)
      return :unavailable unless gate && gate.stage==:reported
      expected=current.slice("owner","edition","starter").merge(
        "key"=>AlolaIkiFestival::MATCH,"stage"=>"invited").freeze
      prior=$PokemonGlobal.instance_variable_get(FESTIVAL_FIELD)
      return (prior==expected ? :festival_already_invited : :unavailable) if prior
      $PokemonGlobal.instance_variable_set(FESTIVAL_FIELD,expected)
      announce(FESTIVAL_TEXT)
      :festival_invited
    end

    def announce(line)
      pbMessage(line)
    end
  end
end
