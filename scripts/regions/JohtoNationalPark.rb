# The reviewed Goldenrod–National Park corridor is independent of the contest.
module BlueJohtoNationalPark
  TRAINER = :BLUE_JOHTO_PARK_BUGCATCHER
  DIG_TMS = [:TM28, :TM028, :TM55, :TM055].freeze

  def self.context(map_id)
    return nil unless defined?(BlueJohtoGoldenrod) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"]
  end

  def self.forward(map_id, target, x, y, direction)
    return false unless context(map_id)
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless [target, x, y, direction].all? { |v| v.is_a?(Integer) } &&
                        target != map_id && (1..999).cover?(target) && x >= 0 && y >= 0 &&
                        [2, 4, 6, 8].include?(direction)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    $game_map && $game_map.map_id == target
  end

  def self.trainer(map_id)
    flags = context(map_id)
    return false unless flags
    if flags["national_park_rui_defeated"]
      pbMessage(_INTL("Rui: Hoje vim observar os insetos, sem pressa."))
      return false
    end
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
                        defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(TRAINER, "Rui", 0)
    pbMessage(_INTL("Rui: Quer treinar antes de continuar pelo parque?"))
    return false unless pbConfirmMessage(_INTL("Aceitar a batalha?")) &&
                        TrainerBattle.start(TRAINER, "Rui", 0) == true
    flags["national_park_rui_defeated"] = true
    true
  end

  # The optional authoring manifest appends this physical NPC only after
  # confirming the existing Park route and that no equivalent gift exists.
  def self.quick_claw(map_id, event_id, x, y)
    flags = context(map_id)
    return false unless flags && !flags.frozen? && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent)
    npc = $game_map.events[event_id]
    return false unless npc && npc.name == "JH_J10_PARK_QUICK_CLAW" &&
                        [npc.x, npc.y] == [x, y] &&
                        ($game_player.x - x).abs + ($game_player.y - y).abs == 1 &&
                        $game_player.pbFacingEvent(true).equal?(npc)
    if flags["national_park_quick_claw_received"] == true
      pbMessage(_INTL("Se um Pokémon segurar a Quick Claw, às vezes ele pode agir primeiro."))
      return false
    end
    return false if flags.key?("national_park_quick_claw_received")
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get) &&
                        $bag && $bag.respond_to?(:add_all)
    item = GameData::Item.try_get(:QUICKCLAW)
    return false unless item && item.id == :QUICKCLAW
    unless $bag.add_all(:QUICKCLAW, 1) == true
      pbMessage(_INTL("Sua Bolsa está cheia. Volte quando tiver espaço."))
      return false
    end
    # Commit before the first message/yield; item possession is not a receipt.
    flags["national_park_quick_claw_received"] = true
    pbMessage(_INTL("Você recebeu {1}!", item.name))
    true
  end

  def self.dig(map_id, event_id)
    flags = context(map_id)
    return false unless flags && $game_self_switches
    evt = $game_map.events[event_id]
    return false unless evt && evt.name == "JH_J10_PARK_DIG"
    unless flags["national_park_dig_received"]
      return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
      tm = DIG_TMS.find do |key|
        item = GameData::Item.try_get(key)
        item && item.respond_to?(:move) && item.move == :DIG
      end
      return false unless tm && pbReceiveItem(tm) == true
      flags["national_park_dig_received"] = true
    end
    $game_self_switches[[map_id, event_id, "A"]] = true
    evt.refresh
    true
  end
end
