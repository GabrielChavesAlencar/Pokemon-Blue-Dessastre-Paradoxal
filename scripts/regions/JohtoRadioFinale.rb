# J15.5. An authored native executive sequence; never treats a preview marker
# or arbitrary legacy win/receipt as proof. No Wings or side-arc rewards.
module BlueJohtoRadioFinale
  KEY = "goldenrod_radio_finale_authored_v1".freeze
  PREFIX = "JH_J15_RADIO_FINALE_".freeze
  ORDER = ["card_checked", "proton", "ariana", "archer", "restored"].freeze
  ACTORS = [:READER, :PROTON, :ARIANA, :ARCHER].freeze
  TRAINERS = {
    :PROTON => [:BLUE_JOHTO_RADIO_PROTON_AUTHORED, "Proton", "proton"].freeze,
    :ARIANA => [:BLUE_JOHTO_RADIO_ARIANA_AUTHORED, "Ariana", "ariana"].freeze,
    :ARCHER => [:BLUE_JOHTO_RADIO_ARCHER_AUTHORED, "Archer", "archer"].freeze
  }.freeze

  def self.register(mid, events)
    return false unless mid.is_a?(Integer) && (1..999).cover?(mid) && !(600..699).cover?(mid)
    return false unless events.is_a?(Hash) && events.size == ACTORS.size &&
                        events.keys.all? { |key| key.is_a?(String) || key.is_a?(Symbol) }
    ids = {}
    events.each { |name, id| ids[name.to_sym] = id }
    return false unless ids.keys.sort == ACTORS.sort && ids.values.uniq.size == ACTORS.size &&
                        ids.values.all? { |id| id.is_a?(Integer) && id.positive? }
    return false unless defined?(BlueJohtoRadioOccupation) && defined?(BlueJohtoRadioUnderground) &&
                        defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", mid)) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    proposal = [mid, ids.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_radio_finale,
                      proc { |_scene, _changed| refresh })
    true
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoRadioOccupation)
    flags = BlueJohtoRadioOccupation.flags
    flags if flags.is_a?(Hash)
  end

  def self.receipt(flags)
    return nil unless flags
    return {} unless flags.key?(KEY)
    data = flags[KEY]
    return nil unless data.is_a?(Hash) && data.values.all? { |value| value == true } &&
                      data.keys.sort_by(&:to_s) == ORDER.first(data.size).sort
    return nil unless !!data["archer"] == !!data["restored"]
    return nil if data["restored"] && flags[BlueJohtoRadioOccupation::CLEARED] != true
    data
  end

  def self.active?
    !!(@binding && BlueJohtoRadioOccupation.active? && BlueJohtoRadioUnderground.card_key_earned?)
  end

  def self.restored?
    data = receipt(flags)
    !!(data && data["restored"])
  end

  def self.room?
    !!(@binding && $game_map && $game_map.map_id == @binding[0])
  end

  def self.actor(name)
    return nil unless room? && ACTORS.include?(name)
    object = $game_map.events[@binding[1][name]]
    object if object && object.respond_to?(:name) && object.name == PREFIX + name.to_s
  end

  def self.facing?(name)
    event = actor(name)
    return false unless event && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [event.x, event.y]
  end

  def self.refresh
    return false unless room? && $game_self_switches && ACTORS.all? { |name| actor(name) }
    data = receipt(flags)
    # During occupation, all new gates fail closed until the real Card Key
    # can be proved again. Each pocket has an independent native outward exit.
    visible = data && (data["restored"] || active?)
    ACTORS.each_with_index do |name, index|
      open = !!(visible && data[ORDER[index]])
      sw = [@binding[0], @binding[1][name], "A"]
      next if !!$game_self_switches[sw] == open
      $game_self_switches[sw] = open
      event = actor(name)
      event.refresh if event.respond_to?(:refresh)
    end
    true
  end

  def self.win_local_battle(name, local, before)
    battle = TRAINERS[name]
    return false unless battle && local[KEY].equal?(before) && !@in_flight
    index = ORDER.index(battle[2])
    return false unless index && before.size == index && ORDER.first(index).all? { |key| before[key] }
    version = defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 1 : 0
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(battle[0], battle[1], version) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
                        $player && $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
    @in_flight = true
    begin
      return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
      return false unless pbConfirmMessage(_INTL("Enfrentar {1} na sala de transmissão?", battle[1]))
      return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
      return false unless active? && facing?(name) && flags.equal?(local) && receipt(local).equal?(before)
      return false unless TrainerBattle.start(battle[0], battle[1], version) == true
      return false unless active? && facing?(name) && flags.equal?(local) && receipt(local).equal?(before) &&
                          !local.frozen?
      after = before.merge(battle[2] => true)
      if name == :ARCHER
        # Commit encoded narrative proof and the existing regional clearance
        # flag as a pair, without dialogue or scene changes between them.
        clear = BlueJohtoRadioOccupation::CLEARED
        previous = local[clear]
        had_clear = local.key?(clear)
        return false unless previous.nil? || previous == false
        after["restored"] = true
        committed = false
        begin
          local[KEY] = after
          local[clear] = true
          committed = true
        ensure
          unless committed
            local[KEY] = before
            had_clear ? local[clear] = previous : local.delete(clear)
          end
        end
        refresh
        # The registered occupation/disguise callbacks use the restored
        # flag when the player returns to the lobby or Goldenrod. They
        # restore existing event pages, not copies or replacement rewards.
        pbMessage(_INTL("Archer se retirou. A Torre de Rádio de Goldenrod voltou à sua programação normal."))
      else
        local[KEY] = after
        refresh
        pbMessage(_INTL("{1} saiu do caminho. A rota de saída continua livre.", battle[1]))
      end
      true
    ensure
      @in_flight = false
    end
  end
  private_class_method :win_local_battle

  def self.interact(mid, name)
    return false unless room? && @binding[0] == mid && facing?(name)
    unless active?
      if name == :READER && !restored?
        pbMessage(_INTL("O leitor exige a credencial entregue pelo diretor verdadeiro."))
      end
      return false
    end
    local = flags
    data = receipt(local)
    return false unless data && !local.frozen?
    if name == :READER
      return false unless data.empty?
      local[KEY] = { "card_checked" => true }
      refresh
      pbMessage(_INTL("Credencial reconhecida. O acesso ao setor de transmissão abriu."))
      return true
    end
    win_local_battle(name, local, data)
  end
end
