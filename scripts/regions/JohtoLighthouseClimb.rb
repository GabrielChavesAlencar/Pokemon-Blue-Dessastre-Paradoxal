# Original intermediate floors. Return stairs never depend on this module.
module BlueJohtoLighthouseClimb
  SAVE_KEY = "olivine_lighthouse_climb_battles_v1".freeze
  TRAINERS = {
    2 => [:SAILOR, "Bento do Cais".freeze].freeze,
    3 => [:BIRDKEEPER, "Lia do Convés".freeze].freeze,
    4 => [:LASS, "Nina da Vigia".freeze].freeze,
    5 => [:GENTLEMAN, "Raul do Farol".freeze].freeze
  }.freeze

  def self.progress(room, level)
    return nil unless TRAINERS.key?(level) && room.is_a?(Integer) && $game_map &&
                      $game_map.map_id == room && defined?(BlueJohtoOlivineLighthouse)
    flags = BlueJohtoOlivineLighthouse.progress
    return nil unless flags.is_a?(Hash)
    wins = flags[SAVE_KEY]
    if flags.key?(SAVE_KEY)
      return nil unless wins.is_a?(Hash)
      valid_keys = TRAINERS.keys.map(&:to_s)
      return nil unless wins.all? { |key, value| valid_keys.include?(key) && value == true }
    end
    flags
  end

  def self.battle(room, level)
    flags = progress(room, level)
    return false unless flags
    if flags[SAVE_KEY] && flags[SAVE_KEY][level.to_s]
      pbMessage(_INTL("Treinador: A escada para o piso acima está liberada."))
      return true
    end
    type, name = TRAINERS.fetch(level)
    unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(type, name, 0) && defined?(TrainerBattle) &&
           TrainerBattle.respond_to?(:start) && $player &&
           $player.party.any? { |member| member && member.respond_to?(:able?) && member.able? }
      pbMessage(_INTL("Treinador: Volte quando sua equipe estiver pronta para a batalha."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Batalhar para liberar a escada?"))
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless TrainerBattle.start(type, name, 0) == true
    flags = progress(room, level)
    return false unless flags
    (flags[SAVE_KEY] ||= {})[level.to_s] = true
    pbMessage(_INTL("Treinador: Você pode seguir para o andar acima."))
    true
  end

  def self.ascend(room, level, target, x, y)
    flags = progress(room, level)
    return false unless flags
    unless flags[SAVE_KEY] && flags[SAVE_KEY][level.to_s]
      pbMessage(_INTL("A escada só fica livre depois da batalha neste andar. A descida continua aberta."))
      return false
    end
    return false unless [target, x, y].all? { |n| n.is_a?(Integer) } &&
                        (1..999).cover?(target) && target != room && x >= 0 && y >= 0 &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, 8]) }
    !!($game_map && $game_map.map_id == target)
  end
end
