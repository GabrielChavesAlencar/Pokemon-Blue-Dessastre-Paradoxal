# J16.2. Scoped proof of native Ice, moved boulders and one Waterfall HM.
# No preview flags, Waterfall field authorization, or external east exit.
module BlueJohtoIceDepths
  KEY = "ice_depths_authored_v1".freeze
  PREFIX = "JH_J16_ICE_DEPTHS_".freeze
  ROCK_Y = [3, 6, 9, 12].freeze
  START_X = 6
  PIT_X = 11
  STRIPS = [[7, 9].freeze, [13, 6].freeze].freeze
  SAFE = [3, 15, 8].freeze
  HM_KEYS = [:HM07, :HMWATERFALL].freeze
  FIELDS = ["first", "strips", "rocks", "pits", "bottom", "hm"].freeze

  def self.point?(p)
    p.is_a?(Array) && p.size == 2 && p.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.mid?(id)
    id.is_a?(Integer) && (1..999).cover?(id) && !(600..699).cover?(id)
  end

  def self.event_ids?(ids)
    ids.is_a?(Array) && ids.uniq.size == ids.size && ids.all? { |i| i.is_a?(Integer) && i.positive? }
  end

  def self.register(stairs, rocks, pits, reset, item, waterfall_key)
    return false unless stairs.is_a?(Array) && stairs.size == 3 && stairs.all? { |link|
      link.is_a?(Array) && link.size == 4 && mid?(link[0]) &&
        event_ids?([link[1]]) && point?(link[2]) && link[3].is_a?(Array) && link[3].size == 4 &&
        mid?(link[3][0]) && point?(link[3][1, 2]) && [2, 4, 6, 8].include?(link[3][3])
    }
    path = [stairs[0][0], *stairs.map { |link| link[3][0] }]
    return false unless path.uniq.size == 4 && stairs.map(&:first) == path.first(3) &&
                        rocks.is_a?(Array) && pits.is_a?(Array) && rocks.size == 4 && pits.size == 4 &&
                        event_ids?(rocks + pits + [reset, stairs[2][1]]) && event_ids?([item])
    return false unless waterfall_key.is_a?(String) && HM_KEYS.map(&:to_s).include?(waterfall_key) &&
                        defined?(BlueJohtoRoute44Ice) && defined?(BlueJohtoBlackthorn) &&
                        defined?(pbRgssExists?) && path.all? { |i| pbRgssExists?(format("Data/Map%03d.rxdata", i)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    links = stairs.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    proposal = [path.freeze, links, rocks.dup.freeze, pits.dup.freeze, reset, item, waterfall_key.to_sym].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_step_taken, :blue_johto_ice_depths_proof, proc { |event| note_slide(event) })
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_ice_depths_sync, proc { |_scene, _change| sync })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoRoute44Ice.ice_mouth_reached?)
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoBlackthorn)
    data = BlueJohtoBlackthorn.progress
    data if data.is_a?(Hash)
  end

  def self.receipt(local)
    return nil unless local
    return {} unless local.key?(KEY)
    data = local[KEY]
    return nil unless data.is_a?(Hash) && data.keys.all? { |k| FIELDS.include?(k) } && data["first"] == true
    strips = data.fetch("strips", [])
    rocks = data.fetch("rocks", [START_X] * 4)
    pits = data.fetch("pits", false)
    return nil unless strips.is_a?(Array) && [[], [0], [0, 1]].include?(strips)
    return nil unless rocks.is_a?(Array) && rocks.size == 4 &&
                      rocks.all? { |x| x.is_a?(Integer) && (START_X..PIT_X).cover?(x) }
    return nil if data.key?("rocks") && pits != true
    return nil if data.key?("pits") && (pits != true || strips != [0, 1])
    return nil if data.key?("bottom") && (data["bottom"] != true || !pits || rocks.any? { |x| x != PIT_X })
    return nil if data.key?("hm") && (data["hm"] != true || !data["bottom"])
    data
  end

  def self.floor?(i)
    !!(@binding && $game_map && $game_map.map_id == @binding[0][i])
  end

  def self.actor(index, name, id)
    return nil unless floor?(index)
    event = $game_map.events[id]
    event if event && event.respond_to?(:name) && event.name == PREFIX + name
  end

  def self.player_at?(point)
    !!($game_player && [$game_player.x, $game_player.y] == point)
  end

  def self.facing?(event)
    return false unless event && $game_player
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == [event.x, event.y]
  end

  def self.dark_shortcut?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.note_slide(event)
    return false unless active? && floor?(1) && event.equal?($game_player) && $PokemonGlobal &&
                        $PokemonGlobal.ice_sliding == true && !dark_shortcut? &&
                        $game_player.respond_to?(:pbTerrainTag) && $game_player.pbTerrainTag.ice
    part = STRIPS.index([$game_player.x, $game_player.y])
    return false unless part && $game_player.direction == [6, 8][part]
    local = flags
    data = receipt(local)
    return false unless data && data["first"] && !local.frozen?
    seen = data.fetch("strips", [])
    return false unless seen == [0, 1].first(part)
    local[KEY] = data.merge("strips" => seen + [part])
    true
  end

  def self.step_allowed?(data, num)
    return true if num == 0
    return data["first"] && data["strips"] == [0, 1] if num == 1
    data["pits"] && data["rocks"] == [PIT_X] * 4
  end

  def self.down(num)
    return false unless active? && num.is_a?(Integer) && (0..2).cover?(num) && !@moving
    origin, eid, trigger, dest = @binding[1][num]
    gate = actor(num, "DOWN#{num}", eid)
    local = flags
    data = receipt(local)
    return false unless gate && [gate.x, gate.y] == trigger && player_at?(trigger) &&
                        data && !local.frozen? && !dark_shortcut?
    unless step_allowed?(data, num)
      pbMessage(_INTL("Ainda falta completar o caminho de gelo ou os quatro poços. A escada de volta está livre."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    reached = false
    @moving = true
    begin
      pbFadeOutIn do
        next unless active? && floor?(num) && player_at?(trigger) && flags.equal?(local)
        BlueRegionTravel.move_to(dest)
        next unless floor?(num + 1) && player_at?(dest[1, 2]) && active? && flags.equal?(local)
        now = receipt(local)
        next unless now && !local.frozen? && step_allowed?(now, num)
        key = ["first", "pits", "bottom"][num]
        local[KEY] = now.merge(key => true) unless now[key]
        reached = true
      end
    ensure
      @moving = false
    end
    reached
  end

  def self.render(event, want)
    return false unless event && $game_self_switches
    key = [$game_map.map_id, event.id, "A"]
    return true if !!$game_self_switches[key] == want
    $game_self_switches[key] = want
    event.refresh if event.respond_to?(:refresh)
    true
  end

  def self.sync
    return false unless @binding && (floor?(2) || floor?(3))
    data = receipt(flags)
    return false unless data
    if floor?(2)
      xs = data.fetch("rocks", [START_X] * 4)
      ROCK_Y.each_with_index do |y, n|
        rock = actor(2, "ROCK#{n}", @binding[2][n])
        pit = actor(2, "PIT#{n}", @binding[3][n])
        next unless rock && pit
        filled = xs[n] == PIT_X
        # A filled pit and its disappeared boulder are two visual/collision
        # pages driven by the same durable physical movement receipt.
        render(rock, filled)
        render(pit, filled)
        next if filled || player_at?([xs[n], y])
        rock.moveto(xs[n], y) unless [rock.x, rock.y] == [xs[n], y]
      end
    else
      render(actor(3, "HM", @binding[5]), !!data["hm"])
    end
    true
  end

  def self.strength_member?(pokemon)
    pokemon && pokemon.respond_to?(:able?) && pokemon.able? &&
      pokemon.respond_to?(:hasMove?) && pokemon.hasMove?(:STRENGTH)
  end

  def self.strength_ready?(rock, local, data)
    return false unless active? && floor?(2) && $player && $PokemonMap &&
                        facing?(rock) && flags.equal?(local) && receipt(local).equal?(data) &&
                        !local.frozen? && BlueJohtoBlackthorn.strength_allowed?(true) && !dark_shortcut?
    player, field = $player, $PokemonMap
    # Trainer#get_pokemon_with_move in v21.1 does not skip fainted mons.
    # Pass the exact eligible member to the native field API instead of
    # calling pbStrength, which would pick the first matching mon again.
    helper = player.party.find { |pokemon| strength_member?(pokemon) }
    return false unless helper
    return true if field.strengthUsed == true
    return false unless respond_to?(:pbCanUseHiddenMove?, true) && respond_to?(:pbUseHiddenMove, true) &&
                        pbCanUseHiddenMove?(helper, :STRENGTH, false)
    return false unless pbConfirmMessage(_INTL("Usar Strength para mover as pedras deste piso?"))
    return false unless active? && floor?(2) && $player.equal?(player) && $PokemonMap.equal?(field) &&
                        player.party.any? { |pokemon| pokemon.equal?(helper) } &&
                        strength_member?(helper) && BlueJohtoBlackthorn.strength_allowed?(true) &&
                        facing?(rock) && flags.equal?(local) && receipt(local).equal?(data) &&
                        !local.frozen? && !dark_shortcut?
    return true if field.strengthUsed == true
    return false unless pbCanUseHiddenMove?(helper, :STRENGTH, false)
    pbUseHiddenMove(helper, :STRENGTH) == true && $PokemonMap.equal?(field) && field.strengthUsed == true
  end

  def self.push(n)
    return false unless active? && floor?(2) && n.is_a?(Integer) && (0..3).cover?(n)
    local = flags
    data = receipt(local)
    return false unless data && data["pits"] && !data["bottom"] && !local.frozen?
    xs = data.fetch("rocks", [START_X] * 4)
    x, y = xs[n], ROCK_Y[n]
    rock = actor(2, "ROCK#{n}", @binding[2][n])
    hole = actor(2, "PIT#{n}", @binding[3][n])
    return false unless rock && hole && [hole.x, hole.y] == [PIT_X, y] && x < PIT_X &&
                        [rock.x, rock.y] == [x, y] && facing?(rock) && $game_player.direction == 6
    unless strength_ready?(rock, local, data)
      pbMessage(_INTL("Use a técnica Strength com um Pokémon apto para empurrar a rocha até o poço."))
      return false
    end
    return false unless active? && floor?(2) && facing?(rock) && $game_player.direction == 6 &&
                        flags.equal?(local) && receipt(local).equal?(data) && !local.frozen? &&
                        $PokemonMap.strengthUsed == true && rock.respond_to?(:move_generic) &&
                        rock.respond_to?(:can_move_in_direction?) && rock.can_move_in_direction?(6)
    rock.move_generic(6)
    return false unless [rock.x, rock.y] == [x + 1, y]
    next_xs = xs.dup
    next_xs[n] = x + 1
    local[KEY] = data.merge("rocks" => next_xs)
    sync if next_xs[n] == PIT_X
    true
  end

  def self.pit(n)
    return false unless floor?(2) && n.is_a?(Integer) && (0..3).cover?(n) && !@moving
    hole = actor(2, "PIT#{n}", @binding[3][n])
    return false unless hole && player_at?([PIT_X, ROCK_Y[n]]) && [hole.x, hole.y] == [PIT_X, ROCK_Y[n]]
    data = receipt(flags)
    return false if data && data.fetch("rocks", [START_X] * 4)[n] == PIT_X
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    @moving = true
    begin
      pbFadeOutIn { BlueRegionTravel.move_to([@binding[0][2], *SAFE]) }
    ensure
      @moving = false
    end
    true
  end

  def self.reset
    return false unless active? && floor?(2) && facing?(actor(2, "RESET", @binding[4]))
    local = flags
    data = receipt(local)
    return false unless data && data["pits"] && !local.frozen?
    return false if data["bottom"] # never revoke permanent completion or a consumed reward
    return false unless pbConfirmMessage(_INTL("Recolocar as quatro pedras na posição original?"))
    return false unless active? && floor?(2) && facing?(actor(2, "RESET", @binding[4])) &&
                        flags.equal?(local) && receipt(local).equal?(data) && !local.frozen?
    local[KEY] = data.merge("rocks" => [START_X] * 4)
    sync
    true
  end

  def self.native_hm
    return nil unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    candidates = HM_KEYS.map { |key| GameData::Item.try_get(key) }.compact.select do |item|
      item.respond_to?(:move) && item.move == :WATERFALL && item.respond_to?(:is_HM?) && item.is_HM?
    end
    candidates.size == 1 && candidates[0].id == @binding[6] ? candidates[0] : nil
  end

  def self.award(local, data)
    item, bag = native_hm, $bag
    return false unless item && item.respond_to?(:pocket) && bag &&
                        bag.respond_to?(:pockets) && bag.respond_to?(:quantity) && bag.respond_to?(:add_all)
    amount = bag.quantity(item.id)
    if amount == 1
      local[KEY] = data.merge("hm" => true)
      return true
    end
    return false unless amount == 0
    pockets, target = bag.pockets, item.pocket
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    return false unless target.is_a?(Integer) && target > 0
    return false if pockets.is_a?(Array) && target >= pockets.length
    slot = pockets[target]
    return false unless slot.is_a?(Array) && !slot.frozen? && slot.all? { |entry|
      entry.nil? || entry.is_a?(Array) && entry.size == 2 && entry[0].is_a?(Symbol) && entry[1].is_a?(Integer)
    }
    snapshot = slot.map { |entry| entry.nil? ? nil : entry.dup }
    committed = false
    begin
      return false unless bag.add_all(item.id, 1) == true && bag.quantity(item.id) == 1 &&
                          $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[target].equal?(slot)
      order = proc { |entry| [entry[0].to_s, entry[1]] }
      return false unless snapshot.compact.sort_by(&order) ==
                          slot.compact.reject { |entry| entry[0] == item.id }.sort_by(&order)
      local[KEY] = data.merge("hm" => true)
      committed = true
    ensure
      unless committed
        slot.replace(snapshot)
        pockets[target] = slot unless pockets[target].equal?(slot)
      end
    end
  rescue StandardError
    false
  end

  def self.claim
    return false unless active? && floor?(3) && facing?(actor(3, "HM", @binding[5])) && !dark_shortcut?
    local = flags
    data = receipt(local)
    return false unless data && data["bottom"] && !data["hm"] && !local.frozen?
    unless award(local, data)
      pbMessage(_INTL("A HM continua aqui. Confira o espaço na Bolsa."))
      return false
    end
    sync
    pbMessage(_INTL("Você encontrou a HM Waterfall na câmara do Ice Path."))
    true
  end

  def self.depths_completed?
    return false unless active?
    data = receipt(flags)
    !!(data && data["bottom"])
  end
end
