# frozen_string_literal: true
require_relative "runtime_rewards"
require_relative "world_port"

module Hisui
  class BlueStoryInventory
    MATERIALS = %w[apricorn tumblestone wood].freeze
    SOURCE = /\Amission:(\d+):\d+:([a-z0-9_-]+):([a-z0-9_-]+(?::[a-z0-9_-]+)?)\z/
    PICKUP = /\A[a-z0-9_-]+\z/
    PLATES = %w[fist_plate sky_plate toxic_plate earth_plate stone_plate insect_plate flame_plate
                splash_plate meadow_plate zap_plate mind_plate icicle_plate draco_plate dread_plate
                iron_plate pixie_plate blank_plate].freeze

    def initialize(port:, catalog:, routes:, bindings:, pickups:, current_map:, verify_pickup:,
                   epoch:, quantity:, inventory_exchange:)
      @port, @catalog, @routes, @bindings, @pickups = port, catalog, routes, bindings, pickups
      @current_map, @verify_pickup, @epoch = current_map, verify_pickup, epoch
      @quantity, @inventory_exchange = quantity, inventory_exchange
      @rewards = RewardRuntime.new(progress: port.progress, routes: routes,
        resolve_item: method(:item_id), apply_once: method(:issue_reward))
      @busy = false
    end

    # Called after a real regional story event. Unclaimed rewards remain
    # in Progress across a retry; the native receipt must live with the bag.
    def flush_rewards(labels: nil)
      return {}.freeze if @reward_origin
      origin = inventory_origin
      return {}.freeze unless origin
      @reward_origin = origin
      begin
        @rewards.deliver(labels: labels)
      ensure
        @reward_origin = nil
      end
    end

    def after_commit(_args, _result)
      flush_rewards
    end

    def has_all_story_items?(keys)
      return false unless @port.bind(@current_map.call) && keys.is_a?(Array) && !keys.empty?
      ids = keys.map { |key| item_id(key) }
      ids.all? { |id| id && owned?(id, 1) } && ids.uniq.size == keys.size
    end

    def owned_plate_keys
      return [] unless @port.bind(@current_map.call)
      available = PLATES.to_h { |key| [key, item_id(key)] }
      counts = available.values.compact.tally
      available.filter_map do |key, id|
        key if id && counts[id] == 1 && owned?(id, 1)
      end
    end

    def collect(map_id:, event_id:)
      return :busy if @busy
      @busy = true
      begin
        slot = [map_id, event_id].freeze
        row = @pickups[slot]
        placement = pickup_identity(slot, row)
        origin = inventory_origin(map_id)
        return :blocked unless placement && origin && @verify_pickup.call(row) == true
        key, item, cadence, count = placement.values_at("key", "item", "cadence", "count")
        id = item_id(item)
        return :unbound_item unless id && count.is_a?(Integer) && count.between?(1, 20)
        generation = cadence == "once" ? 0 : @epoch.call(row)
        return :cycle_unverified unless generation.is_a?(Integer) && generation >= 0

        # An animation can outlive a field cycle or the reviewed event. Do not
        # issue a receipt from a different placement, item binding or cycle.
        live_row = @pickups[slot]
        return :blocked unless pickup_identity(slot, live_row) == placement &&
                               @verify_pickup.call(live_row) == true && item_id(item) == id
        return :cycle_unverified if cadence == "cycle" && @epoch.call(live_row) != generation
        return :blocked unless pickup_identity(slot, @pickups[slot]) == placement
        outcome = exchange("pickup:#{key}:#{generation}", {}, {id => count}, origin: origin)
        [:applied, :already_applied, :bag_full].include?(outcome) ? outcome : :unavailable
      ensure
        @busy = false
      end
    end

    # One inventory debit, retriable after an interrupted wall restoration.
    def return_wall_fragment(args)
      return :unavailable unless args[:mission] == 8 && args[:key] == "restore-wall" &&
                                 args[:place] == "solaceon-ruins" && args[:actor] == "Calaba" &&
                                 @current_map.call == args[:map_id] && @port.bind(args[:map_id]) &&
                                 @port.progress.fact?("wall_fragment")
      origin = inventory_origin(args[:map_id])
      return :unavailable unless origin
      id = item_id("wall_fragment")
      return :unbound_item unless id
      exchange("story:8:restore-wall:fragment-return", {id => 1}, {}, origin: origin)
    end

    def use_red_chain_once(args)
      return :unavailable unless args[:mission] == 17 && args[:key] == "first" &&
                                 args[:place] == "temple-of-sinnoh" && args[:battle_key] == "first_legend" &&
                                 @current_map.call == args[:map_id] && @port.bind(args[:map_id]) &&
                                 @port.progress.fact?("red_chain")
      origin = inventory_origin(args[:map_id])
      return :unavailable unless origin
      id = item_id("red_chain")
      return :unbound_item unless id
      exchange("story:17:first:red_chain", {id => 1}, {}, origin: origin)
    end

    def cogita_wood(args)
      return nil unless args[:mission] == 26 && args[:key] == "wood" && args[:place] == "cogita-tent" &&
                        @current_map.call == args[:map_id] && @port.bind(args[:map_id])
      origin = inventory_origin(args[:map_id])
      return nil unless origin
      wood, plate = item_id("wood"), item_id("pixie_plate")
      return nil unless wood && plate && wood != plate
      # The Pixie Plate is excluded from automatic rewards. Retrying this
      # transaction uses the same receipt rather than charging wood twice.
      result = exchange("story:26:wood:pixie_plate", {wood => 3}, {plate => 1}, origin: origin)
      return nil unless [:applied, :already_applied].include?(result)
      {"bag" => {"wood" => 3}.freeze, "trade_confirmed" => true}.freeze
    end

    def story_handlers(fallback)
      fallback.merge("trade" => lambda do |args|
        args[:mission] == 26 && args[:key] == "wood" ? cogita_wood(args) : fallback["trade"]&.call(args)
      end).freeze
    end

    private

    def pickup_identity(slot, row)
      map_id, event_id = slot
      return nil unless @current_map.call == map_id
      context = @port.bind(map_id)
      digest = context && context["map_sha256"]
      return nil unless digest.is_a?(String) && digest.match?(/\A[0-9a-f]{64}\z/) &&
                        row.is_a?(Hash) && row["owner"] == REGION &&
                        row["map_id"] == map_id && row["event_id"] == event_id &&
                        row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                        Array(context["places"]).include?(row["place"]) &&
                        row["key"].is_a?(String) && row["key"].match?(PICKUP) &&
                        MATERIALS.include?(row["item"]) &&
                        %w[tree ore pickup].include?(row["method"]) &&
                        %w[once cycle].include?(row["cadence"])
      # Receipts are keyed by logical point, so two different events must not
      # silently share one receipt and block one another's collection.
      return nil if @pickups.any? { |other_slot, other| other_slot != slot &&
                    other.is_a?(Hash) && other["key"] == row["key"] }
      %w[place proof key item method cadence count].to_h do |field|
        value = row[field]
        [field, value.is_a?(String) ? value.dup.freeze : value]
      end.merge("map_sha256" => digest.dup.freeze).freeze
    end

    def issue_reward(owner, stamp, item, count)
      return :unavailable unless owner == REGION && @reward_origin && inventory_origin == @reward_origin
      # HS01 handoff and normal starter scene are alternative routes to the
      # same reward. Their receipts intentionally canonicalize to one key.
      return issue_reward(owner, "mission:2:0:starter:poke_ball:20", item, count) if stamp == "mission:2:hs01-reward:poke_ball:20"
      matched = SOURCE.match(stamp)
      return :unavailable unless matched
      mission, key, label = matched[1].to_i, matched[2], matched[3]
      route = @routes[label]
      expected = route && route["source"]
      return :unavailable unless expected && expected["mission"] == mission && expected["step"] == key
      source = @catalog.missions.dig(mission, "steps")
      step = source && source.find { |row| row["key"] == key }
      return :unavailable unless step && Array(step["grant"]).include?(label) && @port.progress.fact?(label)
      # Cogita's exchange must spend wood, not act as a fallback free payment.
      return :unavailable if label == "pixie_plate"
      # Laventon's native Mission 3 handoff may have already put the single
      # regional Pokédex in the bag under its own receipt. On older hosts that
      # only unlock the interface, the normal reward still supplies the item.
      if label == "hisui_pokedex" && mission == 3 && key == "dex" && count == 1
        return :already_applied if owned?(item, 1)
      end
      exchange("story:#{mission}:#{key}:#{label}", {}, {item => count}, origin: @reward_origin)
    end

    def item_id(key)
      row = @bindings[key]
      return nil unless row.is_a?(Hash) && row["logical"] == key && row["verified"] == true &&
                        row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                        row["id"].is_a?(Symbol) && defined?(GameData::Item)
      id = row.fetch("id")
      GameData::Item.get(id)&.id == id ? id : nil
    rescue KeyError, ArgumentError
      nil
    end

    def owned?(item, count)
      amount = @quantity.call(item)
      amount.is_a?(Integer) && amount >= count
    end

    def inventory_origin(required_id = nil)
      id = @current_map.call
      return nil if required_id && id != required_id
      row = @port.bind(id)
      sha = row&.fetch("map_sha256", nil)
      [id, sha.dup.freeze].freeze if sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/)
    end

    def exchange(receipt, take, give, origin:)
      # Item resolution and reward verification may outlive a reload or
      # transfer. Leave the original receipt pending rather than touch a
      # different map's inventory context.
      return :unavailable unless origin && inventory_origin(origin.first) == origin
      @inventory_exchange.call(region: REGION, receipt: receipt, take: take.freeze, give: give.freeze)
    end
  end
end
