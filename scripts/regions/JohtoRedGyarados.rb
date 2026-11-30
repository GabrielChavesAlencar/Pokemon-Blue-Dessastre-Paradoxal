# One native authored encounter; no HQ door, later milestone, or global handler.
module BlueJohtoRedGyarados
  LAKE = 653
  LEVEL = 30
  ITEM = :REDSCALE
  KEY = "lake_red_gyarados_story_v1".freeze
  TAG = :@blue_johto_lake_red_origin_v1
  OUTCOMES = ["caught", "defeated"].freeze
  EVENT_NAMES = ["JH_J14_RED_LAKE_GYARADOS", "JH_J14_RED_LAKE_LANCE"].freeze

  def self.register(map, fish, lance)
    return false unless map == LAKE && [fish, lance].all? { |id| id.is_a?(Integer) && id.positive? } &&
                        fish != lance && defined?(pbRgssExists?) &&
                        pbRgssExists?(format("Data/Map%03d.rxdata", map)) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    proposed = [fish, lance].freeze
    return @binding == proposed if @binding
    @binding = proposed
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_red_lake_display,
                      proc { |_scene, _changed| sync_current_map })
    true
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    progress = BlueJohtoPilot.progress
    progress if progress.is_a?(Hash)
  end

  def self.tag?(value)
    value.is_a?(Array) && value.length == 2 && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.progress(create = false)
    state = flags
    return nil unless state
    unless state.key?(KEY)
      return create ? (state[KEY] = {}) : {}
    end
    entry = state[KEY]
    return nil unless entry.is_a?(Hash) && (entry.keys - ["attempt", "outcome", "scale", "lance"]).empty?
    return nil if entry.key?("attempt") && (!tag?(entry["attempt"]) || entry.key?("outcome"))
    return nil if entry.key?("outcome") && !OUTCOMES.include?(entry["outcome"])
    return nil if entry.key?("scale") && (entry["scale"] != true || !entry["outcome"])
    return nil if entry.key?("lance") && (entry["lance"] != true || !entry["scale"])
    entry
  end

  def self.resolved?
    entry = progress
    !!(entry && OUTCOMES.include?(entry["outcome"]))
  end

  def self.lance_briefed?
    entry = progress
    !!(entry && entry["lance"] == true)
  end

  def self.actor(index)
    return nil unless @binding && $game_map && $game_map.map_id == LAKE
    event = $game_map.events[@binding[index]]
    event if event && event.respond_to?(:name) && event.name == EVENT_NAMES[index]
  end

  def self.facing?(event)
    return false unless event && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [event.x, event.y]
  end

  def self.owned_origin(token)
    return :unknown unless tag?(token) && $player && $PokemonStorage && defined?(pbEachPokemon)
    found = false
    pbEachPokemon do |mon, _box|
      next unless mon && mon.respond_to?(:species) && mon.species == :GYARADOS &&
                  mon.respond_to?(:shiny?) && mon.shiny?
      found = true if mon.instance_variable_get(TAG) == token
    end
    found ? :caught : :absent
  rescue StandardError
    :unknown
  end

  def self.adopt_pending_capture
    entry = progress
    return false unless entry && entry["attempt"] && !@busy
    return false unless owned_origin(entry["attempt"]) == :caught
    entry.delete("attempt")
    entry["outcome"] = "caught"
    true
  end

  def self.sync_current_map
    return false unless flags && $game_map && $game_map.map_id == LAKE && $game_self_switches
    adopt_pending_capture
    # A pre-authoring legacy completion must not spawn a second fish. It does
    # not award a new scale or masquerade as an authored receipt.
    recorded = resolved?
    legacy = flags["lake_red_gyarados_resolved"] == true
    [recorded || legacy, recorded].each_with_index do |value, index|
      target = actor(index)
      next unless target
      id = @binding[index]
      key = [LAKE, id, "A"]
      next if !!$game_self_switches[key] == value
      $game_self_switches[key] = value
      target.refresh if target.respond_to?(:refresh)
    end
    true
  end

  def self.native_outcome(value)
    if defined?(Battle::Outcome::WIN) && defined?(Battle::Outcome::CATCH)
      return "defeated" if value.eql?(Battle::Outcome::WIN)
      return "caught" if value.eql?(Battle::Outcome::CATCH)
    elsif value.is_a?(Integer)
      return "defeated" if value == 1
      return "caught" if value == 4
    end
    nil
  end

  def self.ready_to_battle?(event)
    state = BlueJohtoPilot.regional_state if defined?(BlueJohtoPilot)
    return false unless flags && state && facing?(event) &&
                        $PokemonGlobal && $PokemonGlobal.respond_to?(:surfing) && $PokemonGlobal.surfing
    return false unless defined?(BlueRegionalPolicy) && BlueRegionalPolicy.johto_lake_surf_scope? &&
                        BlueRegionalPolicy.johto_surf_result(state) == :allowed
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
      defined?(GameData::Species) && GameData::Species.respond_to?(:exists?) &&
      GameData::Species.exists?(:GYARADOS) && $player &&
      $player.respond_to?(:public_ID) && $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
  end

  def self.encounter(map, event)
    return false unless map == LAKE && @binding && event == @binding[0] && !@busy
    return false unless ready_to_battle?(actor(0))
    entry = progress
    return false unless entry
    if adopt_pending_capture || resolved? || flags["lake_red_gyarados_resolved"] == true
      sync_current_map
      return false
    end
    if entry["attempt"] && owned_origin(entry["attempt"]) != :absent
      # Never mint another unique foe when storage cannot settle a pending capture.
      return false
    end
    return false unless pbConfirmMessage(_INTL("Enfrentar o Gyarados vermelho?"))
    return false unless ready_to_battle?(actor(0))
    entry = progress(true)
    return false unless entry && !entry["outcome"]
    foe = Pokemon.new(:GYARADOS, LEVEL)
    return false unless foe.respond_to?(:shiny=) && foe.respond_to?(:shiny?) && foe.respond_to?(:personalID)
    token = [$player.public_ID, foe.personalID]
    return false unless tag?(token)
    foe.shiny = true
    return false unless foe.shiny?
    foe.instance_variable_set(TAG, token.dup.freeze)
    entry["attempt"] = token
    @busy = token
    begin
      answer = native_outcome(WildBattle.start_core(foe))
      after = progress
      return false unless after && after.equal?(entry) && after["attempt"] == token
      if answer.nil?
        # Flee/loss/unknown normally leave no instance. If an integration
        # reports a different result after an actual native catch, recover
        # only the exact owned tagged foe; otherwise keep retry available.
        proof = owned_origin(token)
        return false if proof == :unknown
        after.delete("attempt")
        return false unless proof == :caught
        answer = "caught"
      else
        after.delete("attempt")
      end
      after["outcome"] = answer
    ensure
      @busy = nil
    end
    sync_current_map
    if claim_scale(entry)
      pbMessage(_INTL("Você guardou a Escama Vermelha. Lance está esperando na margem."))
    else
      pbMessage(_INTL("A Escama Vermelha ficou reservada. Fale com Lance na margem."))
    end
    true
  end

  def self.item_record
    return nil unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(ITEM)
    return nil unless item && item.respond_to?(:is_key_item?) && item.is_key_item? &&
                      item.respond_to?(:price) && item.price == 0 && item.respond_to?(:pocket)
    return nil if item.respond_to?(:field_use) && item.field_use != 0
    return nil if item.respond_to?(:battle_use) && item.battle_use != 0
    item
  end

  def self.claim_scale(entry)
    return false unless entry && OUTCOMES.include?(entry["outcome"])
    return true if entry["scale"]
    data, bag = item_record, $bag
    return false unless data && bag && bag.respond_to?(:quantity) && bag.respond_to?(:add_all) &&
                        bag.respond_to?(:pockets) && !entry.frozen?
    before = bag.quantity(ITEM)
    return false unless before.is_a?(Integer) && before >= 0
    if before.positive?
      # Native key item already in this save: consume no item and create no copy.
      entry["scale"] = true
      return true
    end
    pockets = bag.pockets
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    position = data.pocket
    return false unless position.is_a?(Integer) && position > 0
    return false if pockets.is_a?(Array) && position >= pockets.length
    slot = pockets[position]
    return false unless slot.is_a?(Array) && !slot.frozen?
    return false unless slot.all? { |item| item.nil? || (item.is_a?(Array) && item.length == 2) }
    original = slot.map { |item| item.nil? ? nil : item.dup }
    committed = false
    begin
      return false unless bag.add_all(ITEM, 1) == true && bag.quantity(ITEM) == 1 &&
                          $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[position].equal?(slot)
      entry["scale"] = true
      committed = true
    ensure
      unless committed
        slot.replace(original)
        pockets[position] = slot unless pockets[position].equal?(slot)
        entry.delete("scale")
      end
    end
  rescue StandardError
    false
  end

  def self.speak(map, event)
    return false unless map == LAKE && @binding && event == @binding[1] && flags && facing?(actor(1))
    adopt_pending_capture
    entry = progress
    return false unless entry && OUTCOMES.include?(entry["outcome"])
    if entry["lance"]
      pbMessage(_INTL("Lance: A transmissão parecia vir de Mahogany. Por enquanto vamos observar a cidade."))
      return true
    end
    unless claim_scale(entry)
      pbMessage(_INTL("Lance: Ainda estou com a Escama Vermelha. Volte quando tiver espaço na Bolsa."))
      return false
    end
    entry["lance"] = true
    pbMessage(_INTL("Lance: O sinal estranho veio de Mahogany. Parece estar ligado ao que aconteceu neste lago."))
    pbMessage(_INTL("Lance: Guarde a Escama Vermelha; ela é uma pista. Conversaremos em Mahogany."))
    true
  end
end
