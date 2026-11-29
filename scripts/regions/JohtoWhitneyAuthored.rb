# The authored Goldenrod Gym does not replace older Goldenrod event handlers.
module BlueJohtoWhitneyAuthored
  WHITNEY = :BLUE_JOHTO_WHITNEY_AUTHORED
  ORDER = [0, 1, 2].freeze # Center, left, right.
  ATTRACT_TMS = [:TM45, :TM045].freeze

  def self.context(map_id)
    return nil unless defined?(BlueJohtoGoldenrod) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"]
  end

  def self.radio(map_id)
    return false unless context(map_id)
    BlueJohtoGoldenrod.radio_quiz
  end

  def self.clue(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Placas do ginásio: comece no centro; depois esquerda, depois direita."))
    true
  end

  def self.gate(map_id, event_id)
    flags = context(map_id)
    return false unless flags
    gate = $game_map.events[event_id]
    return false unless gate && gate.name == "JH_GOLDENROD_GYM_GATE" && $game_self_switches
    unless flags["goldenrod_gym_pads_done"]
      pbMessage(_INTL("O portão abre quando as três placas são ativadas na ordem certa."))
      return false
    end
    $game_self_switches[[map_id, event_id, "A"]] = true
    gate.refresh
    true
  end

  def self.pad(map_id, gate_id, index)
    flags = context(map_id)
    return false unless flags && flags["goldenrod_radio_quiz"] && ORDER.include?(index)
    return gate(map_id, gate_id) if flags["goldenrod_gym_pads_done"]
    step = flags["goldenrod_gym_pad_step"]
    step = 0 unless step.is_a?(Integer) && step >= 0 && step < ORDER.length
    if index != ORDER[step]
      flags["goldenrod_gym_pad_step"] = (index == ORDER[0] ? 1 : 0)
      pbMessage(_INTL("A sequência reiniciou. Consulte a placa na entrada."))
      return false
    end
    step += 1
    flags["goldenrod_gym_pad_step"] = step
    return true unless step == ORDER.length
    flags["goldenrod_gym_pads_done"] = true
    pbMessage(_INTL("O portão para Whitney abriu!"))
    gate(map_id, gate_id)
  end

  def self.tm(flags)
    return false unless BlueJohtoGoldenrod.plain_earned? && !flags["goldenrod_whitney_attract_given"]
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = ATTRACT_TMS.find do |key|
      entry = GameData::Item.try_get(key)
      entry && entry.respond_to?(:move) && entry.move == :ATTRACT
    end
    return false unless item
    unless pbReceiveItem(item)
      pbMessage(_INTL("Whitney: Volte com espaço na Bolsa para buscar a TM de Attract."))
      return false
    end
    flags["goldenrod_whitney_attract_given"] = true
    true
  end

  def self.battle(map_id)
    flags = context(map_id)
    return false unless flags
    if BlueJohtoGoldenrod.plain_earned?
      return tm(flags)
    end
    if flags["goldenrod_whitney_won"]
      return false unless BlueJohtoGoldenrod.whitney_badge
      tm(flags)
      return true
    end
    unless BlueJohtoGoldenrod.earned?("HIVE") && flags["goldenrod_radio_quiz"] &&
           flags["goldenrod_gym_pads_done"]
      pbMessage(_INTL("Whitney: Termine o quiz do rádio e o desafio das placas antes de me enfrentar!"))
      return false
    end
    version = (defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3) ? 1 : 0
    unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(WHITNEY, "Whitney", version) &&
           defined?(TrainerBattle) && TrainerBattle.respond_to?(:start)
      pbMessage(_INTL("Whitney: Minha equipe ainda não chegou. Volte mais tarde."))
      return false
    end
    return false unless TrainerBattle.start(WHITNEY, "Whitney", version) == true
    flags["goldenrod_whitney_won"] = true
    pbMessage(_INTL("Whitney: Só um instante... Fale comigo outra vez para pegar sua insígnia."))
    true
  end
end
