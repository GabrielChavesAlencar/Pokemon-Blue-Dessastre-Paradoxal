# J15.3. Petrel is the disguised actor, not the real Director.
# The only reward here is a single native Basement Key.
module BlueJohtoRadioTowerClimb
  KEY = "goldenrod_radio_petrel_authored_v1".freeze
  BASEMENT_KEY = :BASEMENTKEY
  PETREL = :BLUE_JOHTO_RADIO_PETREL_AUTHORED
  GUARD = "JH_J15_RADIO_OCCUPATION_UPPER_GUARD".freeze
  BOSS = "JH_J15_RADIO_TOWER_PETREL".freeze

  def self.point?(value)
    value.is_a?(Array) && value.size == 2 && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(lobby, guard, guard_at, floors, landings, petrel)
    return false unless floors.is_a?(Array) && floors.size == 4 && ([lobby] + floors).uniq.size == 5 &&
                        ([lobby] + floors).all? { |mid| mid.is_a?(Integer) && (1..999).cover?(mid) &&
                                                         !(600..699).cover?(mid) }
    return false unless [guard, petrel].all? { |id| id.is_a?(Integer) && id.positive? } &&
                        point?(guard_at) && landings.is_a?(Array) && landings.size == 4 &&
                        landings.all? { |pt| point?(pt) }
    return false unless defined?(BlueJohtoRadioDisguise) && defined?(pbRgssExists?) &&
                        ([lobby] + floors).all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    proposal = [lobby, guard, guard_at.dup.freeze, floors.dup.freeze,
                landings.map { |pt| pt.dup.freeze }.freeze, petrel].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_petrel_appearance,
                      proc { |_scene, _changed| refresh_boss })
    true
  end

  def self.active?
    !!(@binding && defined?(BlueJohtoRadioDisguise) && BlueJohtoRadioDisguise.access_earned?)
  end

  def self.progress(make = false)
    return nil unless active? && defined?(BlueJohtoPilot)
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    return make ? (flags[KEY] = {}) : {} unless flags.key?(KEY)
    receipt = flags[KEY]
    return nil unless receipt.is_a?(Hash) && receipt.all? { |field, value| ["won", "key"].include?(field) && value == true }
    return nil if receipt["key"] && !receipt["won"]
    receipt
  end

  def self.actor(id, name)
    return nil unless $game_map
    actual = $game_map.events[id]
    actual if actual && actual.respond_to?(:name) && actual.name == name
  end

  def self.facing?(actor)
    return false unless actor && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [actor.x, actor.y]
  end

  def self.up(room, index, target, x, y)
    return false unless active? && index.is_a?(Integer) && (-1..2).cover?(index) &&
                        $game_map && $game_map.map_id == room && $game_player
    if index == -1
      return false unless room == @binding[0] && [$game_player.x, $game_player.y] == @binding[2] &&
                          actor(@binding[1], GUARD) && $game_self_switches &&
                          $game_self_switches[[room, @binding[1], "B"]] == true
    else
      return false unless room == @binding[3][index]
    end
    next_floor = index + 1
    return false unless target == @binding[3][next_floor] && [x, y] == @binding[4][next_floor] &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, 8]) }
    !!($game_map && $game_map.map_id == target && [$game_player.x, $game_player.y] == [x, y])
  end

  def self.sign(room, index)
    return false unless @binding && index.is_a?(Integer) && (0..3).cover?(index) &&
                        $game_map && $game_map.map_id == room && @binding[3][index] == room
    case index
    when 0 then pbMessage(_INTL("Arquivo: as escadas de volta ficam ao sul."))
    when 1 then pbMessage(_INTL("Sala de transmissão: o boletim de Goldenrod continua fora do ar."))
    when 2 then pbMessage(_INTL("Estúdio: o gabinete está acima deste andar."))
    when 3 then pbMessage(_INTL("Gabinete: as escadas ao sul continuam livres até a rua."))
    end
    true
  end

  def self.refresh_boss
    return false unless @binding && $game_map && $game_map.map_id == @binding[3].last && $game_self_switches
    current = actor(@binding[5], BOSS)
    return false unless current
    receipt = progress
    exposed = !!(receipt && receipt["won"])
    key = [$game_map.map_id, @binding[5], "A"]
    return true if !!$game_self_switches[key] == exposed
    $game_self_switches[key] = exposed
    current.refresh if current.respond_to?(:refresh)
    true
  end

  def self.native_key
    return nil unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(BASEMENT_KEY)
    return nil unless item && item.respond_to?(:is_key_item?) && item.is_key_item? &&
                      item.respond_to?(:pocket) && item.respond_to?(:price) && item.price == 0
    return nil if item.respond_to?(:field_use) && item.field_use != 0
    return nil if item.respond_to?(:battle_use) && item.battle_use != 0
    item
  end

  def self.basement_key_earned?
    receipt = progress
    !!(receipt && receipt["won"] && receipt["key"] && native_key && $bag &&
       $bag.respond_to?(:has?) && $bag.has?(BASEMENT_KEY))
  end

  def self.grant_key(receipt)
    data, bag = native_key, $bag
    return false unless receipt["won"] && !receipt["key"] && !receipt.frozen? && data && bag &&
                        bag.respond_to?(:pockets) && bag.respond_to?(:quantity) && bag.respond_to?(:add_all)
    before = bag.quantity(BASEMENT_KEY)
    return false unless before.is_a?(Integer) && before >= 0
    if before.positive?
      # Only after real local victory; retain an already owned identical
      # native key without adding a second copy.
      receipt["key"] = true
      return true
    end
    pockets = bag.pockets
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    pos = data.pocket
    return false unless pos.is_a?(Integer) && pos > 0
    return false if pockets.is_a?(Array) && pos >= pockets.length
    slot = pockets[pos]
    return false unless slot.is_a?(Array) && !slot.frozen? && slot.all? { |entry|
      entry.nil? || entry.is_a?(Array) && entry.size == 2 && entry[0].is_a?(Symbol) && entry[1].is_a?(Integer)
    }
    snapshot = slot.map { |entry| entry.nil? ? nil : entry.dup }
    committed = false
    begin
      return false unless bag.add_all(BASEMENT_KEY, 1) == true && bag.quantity(BASEMENT_KEY) == 1 &&
                          $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[pos].equal?(slot)
      sort_key = proc { |entry| [entry[0].to_s, entry[1]] }
      return false unless snapshot.compact.sort_by(&sort_key) ==
                          slot.compact.reject { |entry| entry[0] == BASEMENT_KEY }.sort_by(&sort_key)
      receipt["key"] = true
      committed = true
    ensure
      unless committed
        slot.replace(snapshot)
        pockets[pos] = slot unless pockets[pos].equal?(slot)
        receipt.delete("key")
      end
    end
  rescue StandardError
    false
  end

  def self.petrel(room)
    return false unless active? && room == @binding[3].last && $game_map && $game_map.map_id == room &&
                        facing?(actor(@binding[5], BOSS))
    receipt = progress
    return false unless receipt
    if !receipt["won"]
      version = defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 1 : 0
      return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                          GameData::Trainer.exists?(PETREL, "Petrel", version) &&
                          defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
                          $player && $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
      return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
      return false unless pbConfirmMessage(_INTL("O suposto diretor impede sua passagem. Desafiá-lo?"))
      return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
      return false unless active? && $game_map && $game_map.map_id == room &&
                          facing?(actor(@binding[5], BOSS)) && TrainerBattle.start(PETREL, "Petrel", version) == true
      return false unless active? && $game_map && $game_map.map_id == room
      receipt = progress(true)
      return false unless receipt && !receipt["won"]
      receipt["won"] = true
      refresh_boss
      pbMessage(_INTL("Petrel: Você venceu. Claro que não sou o diretor!"))
    end
    if receipt["key"]
      pbMessage(_INTL("Petrel: A Chave do Subsolo que eu entreguei é a sua próxima pista."))
      return true
    end
    unless grant_key(receipt)
      pbMessage(_INTL("A Chave do Subsolo ficou reservada. Volte com espaço na Bolsa."))
      return false
    end
    pbMessage(_INTL("Você recebeu a Chave do Subsolo. A escada de volta continua livre."))
    true
  end
end
