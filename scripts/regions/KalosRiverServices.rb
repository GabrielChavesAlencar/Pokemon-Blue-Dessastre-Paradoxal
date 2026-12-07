# Kalos-local Day Care and Berry Fields. No access to the global/Hoenn
# DayCare pointer; use an independent stock DayCare object in Kalos save.
module BlueKalosRiverServices
  CARE = "kalos_route7_day_care".freeze
  PLOTS = "kalos_route7_berry_plots".freeze
  BERRIES = [:ORANBERRY, :PECHABERRY].freeze
  DAY = 86_400
  WATER_INTERVAL = 21_600
  SLOT_COUNT = 36
  EGG_COUNTER = [5044, 1200, "KALOS_R07_DAYCARE_COUNTER", 8, 4].freeze

  def self.flags
    return nil unless defined?(BlueKalosRouteSeven) && BlueKalosRouteSeven.bridge_open?
    BlueKalosRouteSeven.flags
  end

  def self.native_day_care?
    defined?(DayCare) && [:slots, :gain_exp=, :share_egg_moves=, :update_on_step_taken,
      :reset_egg_counters, :generate_egg, :get_compatibility].all? do |name|
      DayCare.instance_methods.include?(name)
    end
  end

  def self.care(create = false)
    local = flags
    return nil unless local && native_day_care?
    return local[CARE].is_a?(DayCare) ? local[CARE] : nil if local.key?(CARE)
    return nil unless create
    entry = DayCare.new
    entry.gain_exp = true
    entry.share_egg_moves = false
    local[CARE] = entry
  end

  def self.select(title, names)
    choice = pbMessage(title, names + [_INTL("Voltar")], -1)
    return nil unless choice.is_a?(Integer) && choice.between?(0, names.length - 1)
    choice
  end

  def self.depositable?(mon, party)
    !!(mon && !mon.egg? && !mon.cannot_store &&
       !(defined?(BlueRegionalPolicy) && BlueRegionalPolicy.restricted?(mon)) &&
       party.any? { |other| other && !other.equal?(mon) && !other.egg? && !other.fainted? })
  end

  def self.deposit(deposit_box)
    return false unless care.equal?(deposit_box) && !deposit_box.egg_generated && $player
    player = $player
    party = player.party
    slot = deposit_box.slots.find { |entry| !entry.filled? }
    return false unless slot
    candidates = party.select { |mon| depositable?(mon, party) }
    if candidates.empty?
      pbMessage(_INTL("Deixe pelo menos um Pokémon capaz de batalhar na equipe."))
      return false
    end
    chosen = select(_INTL("Qual Pokémon ficará na creche?"), candidates.map(&:name))
    return false if chosen.nil?
    mon = candidates.fetch(chosen)
    return false unless $player.equal?(player) && player.party.equal?(party) &&
                        care.equal?(deposit_box) && !deposit_box.egg_generated &&
                        deposit_box.slots.any? { |entry| entry.equal?(slot) } && !slot.filled?
    index = party.index { |p| p.equal?(mon) }
    return false unless index && depositable?(mon, party)
    begin
      slot.deposit(mon)
      removed = party.delete_at(index)
      raise "Kalos Day Care transferred a different Pokemon" unless removed.equal?(mon)
    rescue StandardError
      slot.reset
      raise
    end
    deposit_box.reset_egg_counters
    true
  end

  def self.withdraw(deposit_box)
    return false unless care.equal?(deposit_box) && $player
    player = $player
    party = player.party
    if deposit_box.egg_generated
      pbMessage(_INTL("Retire primeiro o ovo que está esperando."))
      return false
    end
    slots = deposit_box.slots.select(&:filled?)
    if slots.empty?
      pbMessage(_INTL("Nenhum Pokémon está na creche."))
      return false
    end
    chosen = select(_INTL("Qual Pokémon você quer retirar?"), slots.map(&:choice_text))
    return false if chosen.nil?
    slot = slots.fetch(chosen)
    return false unless $player.equal?(player) && player.party.equal?(party) &&
                        care.equal?(deposit_box) && deposit_box.slots.any? { |entry| entry.equal?(slot) } &&
                        slot.filled? && !deposit_box.egg_generated
    mon = slot.pokemon
    cost = slot.cost
    return false unless cost.is_a?(Integer) && cost >= 100
    return false unless pbConfirmMessage(_INTL("Retirar {1} por $ {2}?", mon.name, cost))
    return false unless $player.equal?(player) && player.party.equal?(party) &&
                        care.equal?(deposit_box) && deposit_box.slots.any? { |entry| entry.equal?(slot) } &&
                        slot.pokemon.equal?(mon) && !deposit_box.egg_generated
    current_cost = slot.cost
    unless current_cost.is_a?(Integer) && current_cost == cost
      pbMessage(_INTL("O valor da retirada mudou. Confira o custo novamente antes de pagar."))
      return false
    end
    if player.party_full? || player.money < cost
      pbMessage(_INTL("É preciso ter espaço na equipe e dinheiro para a retirada."))
      return false
    end
    old_money = player.money
    player.money = old_money - cost
    begin
      party.push(mon)
      slot.reset
    rescue StandardError
      party.delete_if { |member| member.equal?(mon) }
      player.money = old_money
      raise
    end
    deposit_box.reset_egg_counters
    true
  end

  def self.egg_counter_contact?(map, actor, counter)
    id, slot, name, x, y = EGG_COUNTER
    return false unless map && $game_map.equal?(map) && map.map_id == id && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) && counter
    events = map.events
    !!(events.is_a?(Hash) && events[slot].equal?(counter) && counter.id == slot &&
       counter.map_id == id && counter.name == name && [counter.x, counter.y] == [x, y] &&
       actor.pbFacingEvent(true).equal?(counter))
  end

  def self.egg(deposit_box)
    return false if @collecting_egg
    local, player, map, actor = flags, $player, $game_map, $game_player
    events = map.events if map && map.respond_to?(:events)
    counter = events[EGG_COUNTER[1]] if events.is_a?(Hash)
    return false unless local && player && egg_counter_contact?(map, actor, counter) &&
                        care.equal?(deposit_box) && deposit_box.egg_generated == true &&
                        deposit_box.count == 2 && deposit_box.respond_to?(:step_counter=)
    party = player.party
    slots = deposit_box.slots.map { |slot| [slot, slot.pokemon] }
    return false unless slots.size == 2 && slots.all? { |slot, parent| slot.filled? && parent }
    if player.party_full?
      pbMessage(_INTL("Abra espaço na equipe antes de receber o ovo."))
      return false
    end

    @collecting_egg = true
    begin
      generated = deposit_box.generate_egg
      live_slots = deposit_box.slots
      return false unless generated && generated.egg? && flags.equal?(local) &&
                          $player.equal?(player) && player.party.equal?(party) && !player.party_full? &&
                          care.equal?(deposit_box) && deposit_box.egg_generated == true &&
                          egg_counter_contact?(map, actor, counter) && live_slots.size == slots.size &&
                          slots.each_with_index.all? { |(slot, parent), i|
                            live_slots[i].equal?(slot) && slot.pokemon.equal?(parent)
                          } && !party.any? { |mon| mon.equal?(generated) }
      steps = deposit_box.step_counter
      begin
        party.push(generated)
        deposit_box.reset_egg_counters
      rescue StandardError
        party.delete_if { |mon| mon.equal?(generated) }
        deposit_box.egg_generated = true
        deposit_box.step_counter = steps
        raise
      end
      pbMessage(_INTL("Você recebeu o ovo da Creche de Kalos."))
      true
    ensure
      @collecting_egg = false
    end
  end

  private_class_method :egg_counter_contact?

  def self.day_care_status(deposit_box)
    return false unless care.equal?(deposit_box)
    slots = deposit_box.slots
    return false unless slots.all? { |slot| slot.respond_to?(:level_gain) && slot.respond_to?(:cost) }
    lines = slots.each_with_index.map do |slot, index|
      if slot.filled?
        mon = slot.pokemon
        _INTL("Vaga {1}: {2}, nível {3}. Níveis ganhos: {4}. Retirada: $ {5}.",
              index + 1, mon.name, mon.level, slot.level_gain, slot.cost)
      else
        _INTL("Vaga {1}: livre.", index + 1)
      end
    end
    egg_ready = deposit_box.egg_generated
    lines.each { |line| pbMessage(line) }
    if egg_ready
      pbMessage(_INTL("Há um ovo à espera. Deixe espaço na equipe para recebê-lo."))
    else
      pbMessage(_INTL("Não há ovo à espera."))
    end
    true
  end

  def self.counter
    return false unless defined?($player) && $player
    deposit_box = care(true)
    return false unless deposit_box
    menu = [_INTL("Depositar"), _INTL("Retirar"), _INTL("Compatibilidade"), _INTL("Receber ovo"),
            _INTL("Consultar vagas e custos")]
    case select(_INTL("Como a Creche de Kalos pode ajudar?"), menu)
    when 0 then deposit(deposit_box)
    when 1 then withdraw(deposit_box)
    when 2
      options = [
        _INTL("Não são compatíveis."), _INTL("Não parecem se dar muito bem."),
        _INTL("Eles se dão bem."), _INTL("Eles se dão muito bem.")
      ]
      value = deposit_box.get_compatibility
      if deposit_box.count == 2 && value.is_a?(Integer) && value.between?(0, 3)
        pbMessage(options.fetch(value))
      else
        pbMessage(_INTL("Deixe dois Pokémon para saber a compatibilidade."))
      end
      true
    when 3 then egg(deposit_box)
    when 4 then day_care_status(deposit_box)
    else false
    end
  end

  def self.walked
    return unless defined?($bag) && $bag
    deposit_box = care
    deposit_box.update_on_step_taken if deposit_box && deposit_box.count > 0
  end

  def self.caretaker
    local = flags
    return false unless local && defined?($bag) && $bag && $bag.respond_to?(:add_all)
    pbMessage(_INTL("Aqui você planta Oran e Pecha. A terra leva um dia para dar frutos. A rega melhora a colheita."))
    BERRIES.each do |item|
      key = "r07_seed_gift_#{item}"
      next if local[key] == true || !GameData::Item.try_get(item)
      if $bag.add_all(item, 5)
        local[key] = true
        pbMessage(_INTL("Você recebeu cinco {1}.", GameData::Item.get(item).name))
      end
    end
    true
  end

  def self.plot(number)
    local = flags
    return false unless local && number.is_a?(Integer) && number.between?(1, SLOT_COUNT) &&
                        $bag && $bag.respond_to?(:add_all)
    local[PLOTS] = {} unless local.key?(PLOTS)
    beds = local[PLOTS]
    return false unless beds.is_a?(Hash)
    key = number.to_s
    soil = beds[key]
    now = pbGetTimeNow.to_i
    unless soil
      seeds = BERRIES.select { |item| GameData::Item.try_get(item) && $bag.has?(item) }
      if seeds.empty?
        pbMessage(_INTL("O canteiro está vazio. Traga uma Oran ou Pecha."))
        return false
      end
      chosen = select(_INTL("O que plantar?"), seeds.map { |item| GameData::Item.get(item).name })
      return false if chosen.nil?
      return false unless flags.equal?(local) && !beds.key?(key)
      item = seeds.fetch(chosen)
      return false unless $bag.remove(item, 1)
      beds[key] = {"seed"=>item.to_s, "planted_at"=>now, "waterings"=>0, "last_watered"=>nil}
      pbMessage(_INTL("A semente foi plantada."))
      return true
    end
    return false unless soil.is_a?(Hash) && soil["planted_at"].is_a?(Integer) &&
                        soil["waterings"].is_a?(Integer) && soil["waterings"].between?(0, 2)
    item = BERRIES.find { |berry| berry.to_s == soil["seed"] }
    return false unless item && GameData::Item.try_get(item)
    age = [now - soil["planted_at"], 0].max
    if age >= DAY
      yield_count = 4 + soil["waterings"]
      return false unless pbConfirmMessage(_INTL("Colher {1} frutos?", yield_count))
      return false unless flags.equal?(local) && beds[key].equal?(soil)
      unless $bag.add_all(item, yield_count)
        pbMessage(_INTL("Deixe espaço na Bolsa. Os frutos ficarão aqui."))
        return false
      end
      beds.delete(key)
      return true
    end
    last = soil["last_watered"]
    return false unless last.nil? || last.is_a?(Integer)
    if soil["waterings"] >= 2 || (last && now - last < WATER_INTERVAL)
      pbMessage(_INTL("A terra ainda está úmida."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Usar o regador do campo?"))
    return false unless flags.equal?(local) && beds[key].equal?(soil)
    soil["last_watered"] = now
    soil["waterings"] += 1
    true
  end
end

if defined?(EventHandlers)
  EventHandlers.add(:on_player_step_taken, :blue_kalos_day_care, proc { BlueKalosRiverServices.walked })
end
