# frozen_string_literal: true
require_relative "alola_nebby_rescue"
require_relative "alola_route01_primary_hau_event"

module BlueAlolaPrimaryNebbyEntry
  NAME="Alola: Lillie em Mahalo"
  CHARACTER="AlolaNeutralQASprite"
  CALL="BlueAlolaPrimaryNebbyEntry.interact"

  class << self
    attr_reader :last_result,:stage
    def clear; @last_result=@stage=nil; end
    def interact; @last_result=enter; end

    def owned?
      map=$game_map
      actor=pbMapInterpreter.get_self
      return false unless map&.map_id==6028 && [map.width,map.height]==[26,31] &&
        actor && actor.id==2 && actor.equal?(map.events[2]) && [6028,actor.x,actor.y]==AlolaNebbyRescue::PRIMARY_TRIGGER &&
        actor.name==NAME && actor.character_name==CHARACTER && actor.trigger==0 && pbMapInterpreter.running?
      cmds=actor.list
      return BlueAlolaPrimaryRescue.valid_commands?(cmds) if defined?(BlueAlolaPrimaryRescue)
      !!(cmds && cmds.map(&:code)==[355,0] && cmds[0].parameters==[CALL] && cmds[1].parameters==[])
    end

    def ask
      pbConfirmMessage("Lillie: Nebby está em apuros. Pode me ajudar?")
    end

    def party
      $player.party.map { |mon| [mon,mon.hp,mon.totalhp] }
    end

    def enter
      return :unavailable unless $PokemonGlobal && $player && $game_player && owned?
      scene=Object.new
      rule=AlolaNebbyRescue.open_primary(trainer:$player.id,
        journey:$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY),
        gift:AlolaStarterEvent.receipt,win:BlueAlolaFirstHauPrimary.receipt,scene:scene,
        position:BlueAlolaFirstHauPrimary.position,facing:$game_player.direction,owned_actor:true)
      return :unavailable unless rule && !$player.party.empty?
      if defined?(BlueAlolaPrimaryNebbyReward)
        reward=BlueAlolaPrimaryNebbyReward.state
        return :reward_complete if [:received,:reported].include?(reward)
        return :unavailable unless reward==:new
      end
      run_battle=defined?(BlueAlolaPrimarySpearow)
      return :battle_complete if run_battle && BlueAlolaPrimarySpearow.completed?
      return :declined unless ask
      before=party
      $player.party.each(&:heal)
      raise "Lillie heal not witnessed" unless rule.accept_lillie_heal(scene:scene,
        site:AlolaNebbyRescue::SITE,actor: :LILLIE,before:before,after:party)
      if run_battle
        result=BlueAlolaPrimarySpearow.play(rule,scene,pbMapInterpreter.get_self)
        @stage=rule.stage
        return result
      end
      @stage=rule.stage
      :healed
    end
  end
end
