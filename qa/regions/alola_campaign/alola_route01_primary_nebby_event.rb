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

    def layout(map=$game_map)
      return nil unless map&.map_id==6028
      case [map.width,map.height]
      when [26,31] then :primary
      when [55,39] then :v01
      end
    end

    def place
      AlolaNebbyRescue::APPROACHES[layout]
    end

    def owned?
      map=$game_map
      interpreter=pbMapInterpreter
      return false unless interpreter&.running?
      actor=interpreter.get_self
      config=case layout(map)
      when :primary then [2,AlolaNebbyRescue::PRIMARY_TRIGGER,CHARACTER]
      when :v01 then [4,AlolaNebbyRescue::V01_TRIGGER,"AlolaV01LillieKanto"]
      end
      return false unless config
      id,trigger,sprite=config
      return false unless actor && actor.id==id && actor.equal?(map.events[id]) &&
        [map.map_id,actor.x,actor.y]==trigger && actor.name==NAME && actor.character_name==sprite &&
        actor.trigger==0 && BlueAlolaFirstHauPrimary.position==place && $game_player.direction==8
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
        position:BlueAlolaFirstHauPrimary.position,facing:$game_player.direction,owned_actor:true,layout:layout)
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
