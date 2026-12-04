# Kalos-only event handlers. A future caller must have compiled the PBS,
# installed the actual maps and written the dedicated readiness marker.
module BlueKalosOpeningBattle
  REGION = "KALOS".freeze
  BADGE = "BUG".freeze
  READY_FILE = "Data/blue-kalos-opening-battle-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_OPENING_BATTLE_V1_READY".freeze
  VIOLA_TYPE = :BLUE_KALOS_VIOLA
  TRAINER_TYPE = :BLUE_KALOS_OPENING_TRAINER
  TRAINERS = {
    Austin: "Austin", Joey: "Joey", Anna: "Anna", Lise: "Lise",
    Oliver: "Oliver", Ella: "Ella", Bridget: "Bridget", Brighton: "Brighton",
    David: "David", Zachary: "Zachary", Charlotte: "Charlotte"
  }.freeze

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.can_fight?
    defined?(BlueKalosOpening) && BlueKalosOpening.flags && BlueKalosOpening.route2_open?
  end

  def self.trainer(key)
    return false unless can_fight? && ready?
    name = TRAINERS[key]
    return false unless name
    flags = BlueKalosOpening.flags
    defeats = flags["trainer_wins"]
    return false unless defeats.nil? || defeats.is_a?(Hash)
    if defeats && defeats[key.to_s] == true
      pbMessage(_INTL("Quero treinar para a nossa próxima batalha!"))
      return false
    end
    return false unless TrainerBattle.start(TRAINER_TYPE, name, 0) == true
    flags["trainer_wins"] ||= {}
    flags["trainer_wins"][key.to_s] = true
    true
  end

  # The Santalune Gym role is fixed in MapID Lab. Older builds may assign
  # a local alias, but still need the actual authored action page and actor.
  VIOLA_CONTACT = [5010, 211, "KALOS_VIOLA", 11, 2].freeze

  def self.viola_contact
    return nil unless ready? && can_fight?
    state, local = BlueKalosOpening.regional_state, BlueKalosOpening.flags
    map, actor, player = $game_map, $game_player, $player
    return nil unless state && local && map && map.respond_to?(:map_id) &&
                      map.respond_to?(:events) && actor && actor.respond_to?(:pbFacingEvent)
    high_id, number, name, x, y = VIOLA_CONTACT
    id = map.map_id
    return nil unless id.is_a?(Integer) && (id.between?(1, 999) || id == high_id)
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[number]
    return nil unless event && event.id == number && event.map_id == id && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    commands = event.list.map { |command| [command.code, command.parameters] }
    return nil unless commands == [[355, ["BlueKalosOpeningBattle.viola"]], [0, []]]
    [state, local, map, actor, player, event]
  end

  def self.same_viola_contact?(original)
    live = viola_contact
    live && live.zip(original).all? { |now, first| now.equal?(first) }
  end

  def self.infestation_reward(context)
    state, flags, _, _, player = context
    return false if flags["viola_tm83_received"] == true
    return false unless same_viola_contact?(context)
    item = GameData::Item.try_get(:TM83)
    unless item && item.respond_to?(:move) && item.move == :INFESTATION
      pbMessage(_INTL("A TM de Infestation ainda não está disponível nesta edição."))
      return false
    end
    unless pbReceiveItem(:TM83)
      pbMessage(_INTL("Volte quando houver espaço para receber a TM."))
      return false
    end
    # The native grant has already succeeded. Record it for the same player
    # in the same save even if its success dialog moved their map position.
    return false unless BlueKalosOpening.regional_state.equal?(state) &&
                        BlueKalosOpening.flags.equal?(flags) && $player.equal?(player)
    flags["viola_tm83_received"] = true
    true
  end
  private_class_method :infestation_reward

  def self.viola
    return false if @fighting_viola
    context = viola_contact
    return false unless context && defined?(BlueRegions)
    state, flags = context
    return false unless BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION)
    return false unless state["achievements"].is_a?(Hash)
    prior = state["achievements"][REGION]
    return false unless prior.nil? || prior.is_a?(Array)
    @fighting_viola = true
    begin
      if BlueRegions.local_achievements(state, REGION).include?(BADGE)
        return infestation_reward(context) if flags["viola_defeated"] == true &&
                                              flags["viola_tm83_received"] != true
        pbMessage(_INTL("Viola: A Insígnia Inseto já marca sua vitória em Santalune."))
        return false
      end
      pbMessage(_INTL("Viola: Vamos guardar uma imagem desta batalha!"))
      return false unless same_viola_contact?(context)
      return false unless TrainerBattle.start(VIOLA_TYPE, "Viola", 0) == true &&
                          same_viola_contact?(context)
      # The original regional achievement still performs crystal accounting.
      return false unless BlueRegions.award(state, REGION, BADGE) == true
      flags["viola_defeated"] = true
      pbMessage(_INTL("Viola: Fantástico! Você conquistou a Insígnia Inseto."))
      infestation_reward(context)
      true
    ensure
      @fighting_viola = false
    end
  end
end
