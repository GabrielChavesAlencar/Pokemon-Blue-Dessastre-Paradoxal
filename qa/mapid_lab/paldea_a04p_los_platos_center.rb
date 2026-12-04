# Los Platos native center counter only. Not a global Center or respawn policy.
module PaldeaLosPlatosCenter
  MAP=8001
  EVENT=201
  COUNTER=[27,10].freeze
  FRONT=[27,11].freeze
  SPRITE="NPC_SV_Nurse".freeze
  CALL="PaldeaLosPlatosCenter.interact".freeze

  def self.owner?(map,hero,interpreter)
    return false unless map.map_id==MAP && [hero.x,hero.y,hero.direction]==[*FRONT,8] &&
                        !hero.through && interpreter.running?
    nurse=map.events[EVENT]
    return false unless nurse && interpreter.get_self.equal?(nurse) && nurse.id==EVENT &&
        [nurse.x,nurse.y]==COUNTER && nurse.trigger==0 && nurse.character_name==SPRITE
    commands=nurse.list
    commands && commands.map(&:code)==[355,0] && commands[0].parameters==[CALL] &&
        commands[1].parameters==[]
  rescue NoMethodError,TypeError
    false
  end

  def self.ask
    pbConfirmMessage(_INTL("Quer que eu cuide dos seus Pokémon?"))
  end

  def self.thanks
    pbMessage(_INTL("Sua equipe está recuperada. Volte sempre!"))
  end

  def self.interact
    return :wrong_event unless owner?($game_map,$game_player,pbMapInterpreter) &&
              !$game_temp.in_battle && !$game_temp.player_transferring
    return :empty_team if !$player || $player.party.empty?
    return :declined unless ask
    return :wrong_event unless owner?($game_map,$game_player,pbMapInterpreter) &&
              !$game_temp.in_battle && !$game_temp.player_transferring
    # Use the actual Essentials party recovery, without a respawn or global rule.
    $player.heal_party
    thanks
    :healed
  end
end
