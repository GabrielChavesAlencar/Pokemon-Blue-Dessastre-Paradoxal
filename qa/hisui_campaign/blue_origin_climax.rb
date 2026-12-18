# frozen_string_literal: true
require_relative "blue_story_captures"

module Hisui
  class BlueOriginClimax
    def initialize(port:, captures:, verify_place:, exchange_once:, arena_clear:, credits_once:, bag_has:)
      @port, @captures, @verify_place = port, captures, verify_place
      @exchange_once, @arena_clear, @credits_once, @bag_has = exchange_once, arena_clear, credits_once, bag_has
      @busy = false
    end

    def craft(args)
      site = craft_site(args)
      return nil unless site && @port.progress.fact?("origin_ore")
      result = @exchange_once.call(args, "mission:18:origin_ball", {"origin_ore" => 1}, {"origin_ball" => 1})
      return nil unless [:applied, :already_applied].include?(result) && @bag_has.call("origin_ball") == true
      # The one-shot exchange remains recoverable if its callback changes
      # the active event. Only the original reviewed event gets story credit.
      return nil unless craft_site(args) == site && @port.progress.fact?("origin_ore")
      {"crafted" => true}.freeze
    end

    def counterpart(args, allow_new: true)
      return nil if @busy
      site = counterpart_site(args)
      pair = @port.progress.origin_pair
      return nil unless site && pair
      pair = pair.map { |species| species.dup.freeze }.freeze
      return nil unless counterpart_progress?(pair)
      @busy = true
      begin
        # arena_clear must recognize a previously committed native capture,
        # so a credits retry does not require another Origin Ball.
        can_start = allow_new == true && @bag_has.call("origin_ball") == true
        arena = @arena_clear.call(args, pair.last, can_start)
        return nil unless [:cleared_with_ball, :already_captured].include?(arena)
        start_capture = arena == :cleared_with_ball
        # The arena cutscene must leave the player at the reviewed temple
        # event with the actual unused ball before starting a new capture.
        return nil unless counterpart_site(args) == site && counterpart_progress?(pair)
        return nil if start_capture && (!can_start || @bag_has.call("origin_ball") != true)
        # A capture already committed in the bag/party receipt is only a
        # credits retry: it cannot launch a second opponent or need new ore.
        receipt = @captures.encounter(args, :origin, allow_new: start_capture)
        return nil unless receipt && receipt["species"] == pair.last
        return nil unless counterpart_site(args) == site && counterpart_progress?(pair)
        return nil unless [:played, :already_played].include?(@credits_once.call(args))
        # The credits may leave the temple; check the story branch rather
        # than requiring the player to remain in the arena after the scene.
        return nil unless counterpart_progress?(pair)
        receipt.merge("noble_cleared" => true, "credits_confirmed" => true).freeze
      ensure
        @busy = false
      end
    end

    def story_handlers(fallback)
      fallback.merge(
        "craft" => lambda do |args|
          args[:mission] == 18 && args[:key] == "laventon" ? craft(args) : fallback["craft"]&.call(args)
        end,
        "origin-noble" => lambda do |args|
          args[:battle_key] == "counterpart_origin" ? counterpart(args) : fallback["origin-noble"]&.call(args)
        end
      ).freeze
    end

    private

    def craft_site(args)
      origin_site(args, "laventon", "galaxy-hall-1f")
    end

    def counterpart_site(args)
      origin_site(args, "counterpart", "temple-of-sinnoh", "counterpart_origin")
    end

    def origin_site(args, step, place, battle = nil)
      map_id, event_id = args.values_at(:map_id, :event_id)
      identity = [18, step, place, map_id, event_id]
      keys = [:mission, :key, :place, :map_id, :event_id]
      if battle
        identity.push(battle)
        keys.push(:battle_key)
      end
      return nil unless args.values_at(*keys) == identity
      row = @port.bind(map_id)
      return nil unless row
      proof = row.fetch("proof").to_s.dup.freeze
      return nil unless @verify_place.call(args) == true && args.values_at(*keys) == identity
      live = @port.bind(map_id)
      return nil unless live && live["proof"].to_s == proof
      [map_id, event_id, proof].freeze
    end

    def counterpart_progress?(pair)
      progress = @port.progress
      progress.origin_pair == pair && progress.fact?("caught:#{pair.first.downcase}") &&
        progress.fact?("origin_ball")
    end
  end
end
