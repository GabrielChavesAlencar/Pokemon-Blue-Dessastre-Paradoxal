# No field HM, gym global hook, or other gym patches.
module BlueJohtoChuckGym
  SAVE_KEY = "cianwood_chuck_gym_v1".freeze
  LEADER = :BLUE_JOHTO_LEADER_CHUCK_AUTHORED
  CURTAIN = "JH_J12_CHUCK_GYM_CURTAIN".freeze
  VALVES = [:west, :east].freeze
  ENTRY_KEYS = ["west", "east", "won", "reward"].freeze

  def self.context(room, create = false)
    return nil unless room.is_a?(Integer) && $game_map && $game_map.map_id == room &&
                      defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    unless flags.key?(SAVE_KEY)
      return create ? (flags[SAVE_KEY] = {}) : {}
    end
    entry = flags[SAVE_KEY]
    return nil unless entry.is_a?(Hash) && entry.keys.all? { |key| ENTRY_KEYS.include?(key) }
    return nil unless entry.values.all? { |value| value == true }
    return nil if entry["won"] && !(entry["west"] && entry["east"])
    return nil if entry["reward"] && !entry["won"]
    entry
  end

  def self.guide(room)
    puzzle = context(room)
    return false unless puzzle
    if puzzle["west"] && puzzle["east"]
      pbMessage(_INTL("As duas válvulas estão fechadas. A água deixou a passagem livre."))
    else
      pbMessage(_INTL("A cortina d'água recebe água de dois canos. Feche uma válvula de cada lado."))
    end
    true
  end

  def self.gate_event(gate_id)
    return nil unless gate_id.is_a?(Integer) && gate_id.positive? && $game_map && $game_self_switches
    gate = $game_map.events[gate_id]
    gate if gate && gate.respond_to?(:refresh) && gate.respond_to?(:name) && gate.name == CURTAIN
  end

  def self.valve(room, gate_id, side)
    initial = context(room)
    gate = gate_event(gate_id)
    return false unless initial && gate && VALVES.include?(side)
    initial_flags = BlueJohtoPilot.progress
    mark = side.to_s
    if !initial[mark]
      direction = side == :west ? _INTL("oeste") : _INTL("leste")
      return false unless pbConfirmMessage(_INTL("Fechar a válvula do lado {1}?", direction))
    end
    return false unless context(room) && BlueJohtoPilot.progress.equal?(initial_flags) &&
                        gate_event(gate_id).equal?(gate)
    puzzle = context(room, true)
    return false unless puzzle
    changed = !puzzle[mark]
    puzzle[mark] = true
    if puzzle["west"] && puzzle["east"]
      key = [room, gate_id, "A"]
      unless $game_self_switches[key] == true
        $game_self_switches[key] = true
        gate.refresh
        pbMessage(_INTL("A cortina d'água parou. A passagem até Chuck está livre."))
        return true
      end
      pbMessage(_INTL("Os dois canos já estão fechados."))
    elsif changed
      pbMessage(_INTL("O fluxo diminuiu, mas ainda há água vindo do outro lado."))
    else
      pbMessage(_INTL("Esta válvula já está fechada."))
    end
    true
  end

  def self.valid_reward?(item_id)
    return false unless item_id.is_a?(Symbol) && defined?(GameData::Item) &&
                        GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(item_id)
    return false unless item
    return true if item_id == :BLACKBELT
    item_id.to_s.match?(/\ATM[A-Z0-9_]{1,35}\z/) &&
      item.respond_to?(:move) && item.move == :DYNAMICPUNCH
  end

  def self.finalize(puzzle, item)
    return false unless puzzle["won"] && defined?(BlueJohtoEcruteak) && defined?(BlueRegions)
    record = BlueJohtoPilot.regional_state
    return false unless record
    unless BlueJohtoEcruteak.earned?("STORM")
      # Regions.rb counts each milestone exactly once in crystal_total.
      # Verify the same non-mutating entitlement before awarding any badge;
      # never add an item or increment a second emerald balance.
      return false unless BlueRegions.respond_to?(:crystal_total)
      achievement = record["achievements"]
      return false unless achievement.is_a?(Hash)
      local = achievement.fetch("JOHTO", [])
      return false unless local.is_a?(Array) && !local.include?("STORM")
      prospective = record.merge("achievements" => achievement.merge("JOHTO" => local + ["STORM"]))
      return false unless BlueRegions.crystal_total(prospective, 0) == BlueRegions.crystal_total(record, 0) + 1
      return false unless BlueRegions.award(record, "JOHTO", "STORM") == true
      pbMessage(_INTL("Chuck: Você ganhou a Insígnia Storm de Johto e uma esmeralda!"))
    end
    if item.nil? || puzzle["reward"]
      pbMessage(_INTL("Chuck: Boa luta! Continue treinando."))
      return true
    end
    unless valid_reward?(item)
      pbMessage(_INTL("Chuck: Sua recompensa ficará aqui até estar disponível."))
      return false
    end
    unless pbReceiveItem(item, 1) == true
      pbMessage(_INTL("Chuck: Guardei sua recompensa. Volte com espaço na Bolsa."))
      return false
    end
    puzzle["reward"] = true
    true
  end

  def self.open_curtain?(room, gate_id, gate, puzzle)
    puzzle && puzzle["west"] && puzzle["east"] && gate &&
      gate_event(gate_id).equal?(gate) && $game_self_switches[[room, gate_id, "A"]] == true
  end
  private_class_method :open_curtain?

  def self.battle(room, gate_id, reward)
    puzzle = context(room)
    gate = gate_event(gate_id)
    return false unless puzzle && gate
    unless open_curtain?(room, gate_id, gate, puzzle)
      pbMessage(_INTL("Chuck: Primeiro, feche as duas válvulas para parar a cortina d'água."))
      return false
    end
    return finalize(puzzle, reward) if puzzle["won"]
    unless defined?(BlueJohtoEcruteak) && BlueJohtoEcruteak.fog_earned?
      pbMessage(_INTL("Chuck: Volte para o desafio depois de conquistar a Insígnia Fog em Johto."))
      return false
    end
    version = (defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3) ? 1 : 0
    unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(LEADER, "Chuck", version) && defined?(TrainerBattle) &&
           TrainerBattle.respond_to?(:start) && $player &&
           $player.party.any? { |pokemon| pokemon && pokemon.respond_to?(:able?) && pokemon.able? }
      pbMessage(_INTL("Chuck: Volte com sua equipe pronta para o desafio."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Desafiar Chuck?"))
    return false unless context(room).equal?(puzzle) && open_curtain?(room, gate_id, gate, puzzle)
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless TrainerBattle.start(LEADER, "Chuck", version) == true
    return false unless context(room).equal?(puzzle) && open_curtain?(room, gate_id, gate, puzzle)
    puzzle["won"] = true
    finalize(puzzle, reward)
  end
end
