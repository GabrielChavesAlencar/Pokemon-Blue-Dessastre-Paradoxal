# Route-only native trainer events. Does not move or relocate the player.
module BlueJohtoCoastalSurf
  SAVE_KEY = "johto_coastal_surf_wins_v1".freeze
  TRAINERS = {
    641 => [:SWIMMER_M, "Davi da Costa".freeze].freeze,
    643 => [:SWIMMER_F, "Sol das Ondas".freeze].freeze
  }.freeze

  def self.progress(map_id)
    return nil unless TRAINERS.key?(map_id) && $game_map && $game_map.map_id == map_id &&
                      defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    if flags.key?(SAVE_KEY)
      wins = flags[SAVE_KEY]
      keys = TRAINERS.keys.map(&:to_s)
      return nil unless wins.is_a?(Hash) && wins.all? { |id, value| keys.include?(id) && value == true }
    end
    flags
  end

  def self.challenge(map_id)
    flags = progress(map_id)
    return false unless flags
    if flags[SAVE_KEY] && flags[SAVE_KEY][map_id.to_s]
      pbMessage(_INTL("Nadador: A passagem do mar segue livre. Não se aproxime dos redemoinhos."))
      return true
    end
    type, name = TRAINERS.fetch(map_id)
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(type, name, 0) && defined?(TrainerBattle) &&
                        TrainerBattle.respond_to?(:start) && $player &&
                        $player.party.any? { |pokemon| pokemon && pokemon.respond_to?(:able?) && pokemon.able? }
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Aceitar o desafio do nadador?"))
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless TrainerBattle.start(type, name, 0) == true
    flags = progress(map_id)
    return false unless flags
    (flags[SAVE_KEY] ||= {})[map_id.to_s] = true
    true
  end
end
