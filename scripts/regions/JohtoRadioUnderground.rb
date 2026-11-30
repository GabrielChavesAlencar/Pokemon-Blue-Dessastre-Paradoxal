# J15.4: the real Director, rescue puzzle and one genuine native Card Key.
# No restoration or Tower access is installed by this module itself.
module BlueJohtoRadioUnderground
  KEY = "goldenrod_radio_underground_authored_v1".freeze
  CARD_KEY = :CARDKEY
  TRAINER = :BLUE_JOHTO_RADIO_SILVER_AUTHORED
  PREFIX = "JH_J15_RADIO_RESCUE_".freeze
  ACTORS = [:DOOR, :SILVER, :RED, :GREEN, :BLUE, :GATE1, :GATE2, :GATE3, :DIRECTOR].freeze
  ORDER = [:RED, :GREEN, :BLUE].freeze
  GATES = [:DOOR, :SILVER, :GATE1, :GATE2, :GATE3].freeze
  FIELDS = ["door", "silver", "step", "director", "card_key"].freeze

  def self.register(mid, events)
    return false unless mid.is_a?(Integer) && (1..999).cover?(mid) && !(600..699).cover?(mid)
    return false unless events.is_a?(Hash) && events.size == ACTORS.size &&
                        events.keys.all? { |key| key.is_a?(String) || key.is_a?(Symbol) }
    ids = {}
    events.each { |name, id| ids[name.to_sym] = id }
    return false unless ids.keys.sort == ACTORS.sort && ids.values.uniq.size == ACTORS.size &&
                        ids.values.all? { |id| id.is_a?(Integer) && id.positive? }
    return false unless defined?(BlueJohtoRadioTowerClimb) && defined?(BlueJohtoPilot) &&
                        defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", mid)) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    candidate = [mid, ids.freeze].freeze
    return @binding == candidate if @binding
    @binding = candidate
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_radio_rescue_gates,
                      proc { |_scene, _changed| refresh })
    true
  end

  def self.active?
    !!(@binding && defined?(BlueJohtoRadioTowerClimb) &&
       BlueJohtoRadioTowerClimb.basement_key_earned?)
  end

  def self.room?
    !!(@binding && $game_map && $game_map.map_id == @binding[0])
  end

  def self.receipt(create = false)
    return nil unless @binding && defined?(BlueJohtoPilot)
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    unless flags.key?(KEY)
      return {} unless create
      return nil unless active? && room? && !flags.frozen?
      flags[KEY] = {}
    end
    data = flags[KEY]
    return nil unless data.is_a?(Hash) && data.keys.all? { |key| FIELDS.include?(key) }
    return nil unless data.all? { |key, value| key == "step" ? value.is_a?(Integer) && (0..3).cover?(value) : value == true }
    return nil if data["silver"] && !data["door"]
    return nil if data.fetch("step", 0).positive? && !data["silver"]
    return nil if data["director"] && data["step"] != 3
    return nil if data["card_key"] && !data["director"]
    data
  end

  def self.actor(name)
    return nil unless room? && ACTORS.include?(name)
    event = $game_map.events[@binding[1][name]]
    event if event && event.respond_to?(:name) && event.name == PREFIX + name.to_s
  end

  def self.near?(name)
    target = actor(name)
    return false unless target && $game_player
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == [target.x, target.y]
  end

  def self.refresh
    return false unless room? && $game_self_switches
    data = receipt
    return false unless GATES.all? { |name| actor(name) }
    stage = data ? data.fetch("step", 0) : 0
    opened = [data && data["door"], data && data["silver"], stage >= 1, stage >= 2, stage >= 3]
    GATES.zip(opened).each do |name, passed|
      event = actor(name)
      key = [@binding[0], @binding[1][name], "A"]
      next if !!$game_self_switches[key] == !!passed
      $game_self_switches[key] = !!passed
      event.refresh if event.respond_to?(:refresh)
    end
    true
  end

  def self.native_card
    return nil unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(CARD_KEY)
    return nil unless item && item.respond_to?(:is_key_item?) && item.is_key_item? &&
                      item.respond_to?(:pocket) && item.respond_to?(:price) && item.price == 0
    return nil if item.respond_to?(:field_use) && item.field_use != 0
    return nil if item.respond_to?(:battle_use) && item.battle_use != 0
    item
  end

  def self.card_key_earned?
    return false unless active?
    data = receipt
    !!(data && data["director"] && data["card_key"] && native_card && $bag &&
       $bag.respond_to?(:quantity) && $bag.quantity(CARD_KEY) == 1)
  end

  def self.grant_card(data)
    item, bag = native_card, $bag
    return false unless data["director"] && !data["card_key"] && !data.frozen? && item && bag &&
                        bag.respond_to?(:pockets) && bag.respond_to?(:quantity) && bag.respond_to?(:add_all)
    before = bag.quantity(CARD_KEY)
    # A compatible key already owned may be legitimized only by this real
    # rescue; do not duplicate it or silently normalize an ambiguous count.
    if before == 1
      data["card_key"] = true
      return true
    end
    return false unless before == 0
    pockets, position = bag.pockets, item.pocket
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    return false unless position.is_a?(Integer) && position > 0
    return false if pockets.is_a?(Array) && position >= pockets.length
    slot = pockets[position]
    return false unless slot.is_a?(Array) && !slot.frozen? && slot.all? { |entry|
      entry.nil? || entry.is_a?(Array) && entry.size == 2 && entry[0].is_a?(Symbol) && entry[1].is_a?(Integer)
    }
    backup = slot.map { |entry| entry.nil? ? nil : entry.dup }
    committed = false
    begin
      return false unless bag.add_all(CARD_KEY, 1) == true && bag.quantity(CARD_KEY) == 1 &&
                          $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[position].equal?(slot)
      order = proc { |entry| [entry[0].to_s, entry[1]] }
      return false unless backup.compact.sort_by(&order) ==
                          slot.compact.reject { |entry| entry[0] == CARD_KEY }.sort_by(&order)
      data["card_key"] = true
      committed = true
    ensure
      unless committed
        slot.replace(backup)
        pockets[position] = slot unless pockets[position].equal?(slot)
        data.delete("card_key")
      end
    end
  rescue StandardError
    false
  end

  def self.silver(data)
    return false unless data["door"] && !data["silver"]
    version = BlueJohtoPilot.rival_version
    return false unless [0, 1, 2].include?(version)
    version += 3 if defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(TRAINER, "Silver", version) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
                        $player && $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Silver bloqueia o corredor. Enfrentá-lo?"))
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless active? && near?(:SILVER) && receipt.equal?(data) &&
                        TrainerBattle.start(TRAINER, "Silver", version) == true
    return false unless active? && near?(:SILVER) && receipt.equal?(data) && !data.frozen?
    data["silver"] = true
    refresh
    pbMessage(_INTL("Silver: A saída lateral está livre. O quadro de disjuntores é contigo."))
    true
  end

  def self.panel(data, name)
    return false unless data["silver"] && !data.frozen?
    step = data.fetch("step", 0)
    if step == 3
      pbMessage(_INTL("Os três portões já estão abertos."))
      return true
    end
    if ORDER[step] == name
      step += 1
      data["step"] = step
      refresh
      pbMessage(_INTL("Disjuntor aceito. Portões abertos: {1} de 3.", step))
      return true
    end
    data["step"] = name == :RED ? 1 : 0
    refresh
    pbMessage(_INTL("A sequência foi reiniciada. Leia as etiquetas: vermelho, verde, azul."))
    false
  end

  def self.director(data)
    return false unless data["step"] == 3 && !data.frozen?
    first = !data["director"]
    data["director"] = true if first
    if data["card_key"]
      pbMessage(_INTL("Diretor: A credencial já foi entregue. Há uma passagem de serviço ao sul."))
      return card_key_earned?
    end
    if grant_card(data)
      pbMessage(_INTL("Diretor: Obrigado pelo resgate. Pegue o Cartão de Acesso da Rádio. A saída de serviço devolve você ao camarim."))
      return true
    end
    pbMessage(_INTL("Diretor: Guardei o Cartão de Acesso para você. A saída está livre; volte quando puder recebê-lo."))
    false
  end

  def self.interact(mid, who)
    return false unless room? && mid == @binding[0] && near?(who)
    unless active?
      pbMessage(_INTL("A passagem de serviço exige a chave da Rádio.")) if who == :DOOR
      return false
    end
    data = receipt(who == :DOOR)
    return false unless data && !data.frozen?
    case who
    when :DOOR
      return false if data["door"]
      data["door"] = true
      refresh
      pbMessage(_INTL("A Chave do Subsolo abriu a porta. Você a mantém na Bolsa."))
      true
    when :SILVER then silver(data)
    when :RED, :GREEN, :BLUE then panel(data, who)
    when :DIRECTOR then director(data)
    when :GATE1, :GATE2, :GATE3
      pbMessage(_INTL("Portão travado pelo quadro de disjuntores."))
      false
    else false
    end
  end
end
