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
      return nil unless args[:mission] == 18 && args[:key] == "laventon" &&
                        args[:place] == "galaxy-hall-1f" && @port.bind(args[:map_id]) &&
                        @port.progress.fact?("origin_ore") && @verify_place.call(args) == true
      result = @exchange_once.call(args, "mission:18:origin_ball", {"origin_ore" => 1}, {"origin_ball" => 1})
      return nil unless [:applied, :already_applied].include?(result) && @bag_has.call("origin_ball") == true
      {"crafted" => true}.freeze
    end

    def counterpart(args, allow_new: true)
      return nil if @busy || args[:mission] != 18 || args[:key] != "counterpart" ||
                    args[:place] != "temple-of-sinnoh" || args[:battle_key] != "counterpart_origin" ||
                    !@port.bind(args[:map_id]) || @verify_place.call(args) != true
      pair = @port.progress.origin_pair
      return nil unless pair && @port.progress.fact?("caught:#{pair.first.downcase}") &&
                        @port.progress.fact?("origin_ball")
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
        if start_capture
          return nil unless can_start && @verify_place.call(args) == true &&
                            @bag_has.call("origin_ball") == true
        end
        # A capture already committed in the bag/party receipt is only a
        # credits retry: it cannot launch a second opponent or need new ore.
        receipt = @captures.encounter(args, :origin, allow_new: start_capture)
        return nil unless receipt && receipt["species"] == pair.last
        return nil unless [:played, :already_played].include?(@credits_once.call(args))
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
  end
end
