# Authored Burned Tower chapter, separate from future roaming/capture logic.
module BlueJohtoBurnedTower
  RIVAL = :BLUE_JOHTO_BURNED_AUTHORED_RIVAL
  BEAST_NAMES = %w[JH_BURNED_AUTHORED_RAIKOU JH_BURNED_AUTHORED_ENTEI JH_BURNED_AUTHORED_SUICUNE].freeze

  def self.context(map_id)
    return nil unless defined?(BlueJohtoEcruteak) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoEcruteak.progress
    flags if flags && flags["ecruteak_visited"] == true && BlueJohtoEcruteak.earned?("PLAIN")
  end

  def self.transfer(source, target, x, y, direction)
    return false unless context(source) && source != target
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless [target, x, y, direction].all? { |v| v.is_a?(Integer) } &&
                        (1..999).cover?(target) && x >= 0 && y >= 0 && [2, 4, 6, 8].include?(direction)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    $game_map && $game_map.map_id == target
  end

  def self.enter(source, target, x, y, direction)
    return false unless transfer(source, target, x, y, direction)
    BlueJohtoEcruteak.burned_tower
    true
  end

  def self.rival(map_id)
    flags = context(map_id)
    return false unless flags && flags["burned_tower_entered"] == true
    if flags["burned_tower_rival_defeated"] == true
      pbMessage(_INTL("Rival: Pode ir ao porão. Eu vou continuar meu treino."))
      return false
    end
    return false unless defined?(BlueJohtoPilot) && BlueJohtoPilot.starter
    version = BlueJohtoPilot.rival_version
    unless version.is_a?(Integer) && [0, 1, 2].include?(version) && defined?(GameData::Trainer) &&
           GameData::Trainer.respond_to?(:exists?) && GameData::Trainer.exists?(RIVAL, "Rival", version) &&
           defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) && $player &&
           $player.party.any? { |p| p && p.respond_to?(:able?) && p.able? }
      pbMessage(_INTL("Rival: Volte com uma equipe pronta para enfrentar a minha."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Enfrentar o rival da Torre Queimada?"))
    return false unless TrainerBattle.start(RIVAL, "Rival", version) == true && context(map_id).equal?(flags)
    flags["burned_tower_rival_defeated"] = true
    pbMessage(_INTL("Rival: O caminho ao porão é seu. Ainda vou superar você."))
    true
  end

  def self.eusine(map_id)
    flags = context(map_id)
    return false unless flags
    if flags["burned_tower_beasts_awakened"] == true
      pbMessage(_INTL("Eusine: Suicune me viu por um instante antes de desaparecer!"))
    elsif flags["burned_tower_rival_defeated"] == true
      pbMessage(_INTL("Eusine: Desça a escada e observe os três Pokémon no porão."))
    else
      pbMessage(_INTL("Eusine: Estou seguindo pistas de Suicune. A escada passa atrás do seu rival."))
    end
    flags["burned_tower_eusine_met"] = true
    true
  end

  def self.descend(source, target, x, y, direction)
    flags = context(source)
    return false unless flags
    unless flags["burned_tower_rival_defeated"] == true
      pbMessage(_INTL("Enfrente seu rival antes de descer ao porão."))
      return false
    end
    transfer(source, target, x, y, direction)
  end

  def self.awaken(map_id)
    flags = context(map_id)
    return false unless flags && flags["burned_tower_rival_defeated"] == true && $game_self_switches &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    events = $game_map.events.select { |_id, event| BEAST_NAMES.include?(event.name) }
    return false unless events.size == BEAST_NAMES.size && events.values.map(&:name).sort == BEAST_NAMES.sort
    faced = $game_player.pbFacingEvent(true)
    return false unless events.values.any? { |event| event.equal?(faced) } &&
                        (($game_player.x - faced.x).abs + ($game_player.y - faced.y).abs == 1)
    unless flags["burned_tower_beasts_awakened"] == true
      pbMessage(_INTL("Raikou, Entei e Suicune despertam. Por um instante, Suicune observa você."))
      pbMessage(_INTL("As três feras saltam para fora da torre!"))
    end
    events.each do |id, event|
      switch = [map_id, id, "A"]
      next if $game_self_switches[switch] == true
      $game_self_switches[switch] = true
      event.refresh
    end
    flags["burned_tower_beasts_awakened"] = true
    true
  end
end
