# frozen_string_literal: true
require_relative "runtime_story"

module Hisui
  # Read-only eligibility and narrow HS27 handlers for StoryRuntime. The
  # location source is never the draft SVG or authoring coordinates.
  class OriginRuntime
    TEMPLE = "temple-of-sinnoh"
    HALL = "hall-of-origin"
    FLUTE = :azure_flute # symbolic; the host resolves the installed item

    def initialize(port:, temple_id:, hall_id:, bag_has:, dex_complete:, prompt_phone:,
                   run_ascent:, start_balm_session:, play_challenge:, end_balm_session:,
                   map_installed:, verify_hall_pair:, verify_ascent:)
      @port, @temple_id, @hall_id = port, temple_id, hall_id
      @bag_has, @dex_complete, @prompt_phone = bag_has, dex_complete, prompt_phone
      @run_ascent, @verify_ascent = run_ascent, verify_ascent
      @map_installed, @verify_hall_pair = map_installed, verify_hall_pair
      @start_balm_session, @play_challenge, @end_balm_session =
        start_balm_session, play_challenge, end_balm_session
      @in_challenge = false
    end

    def ready?(args, _progress)
      return false unless args[:mission] == 27 && @port.progress.completed.include?(26)
      case args[:key]
      when "seek-all"
        temple?(args)
      when "flute"
        temple?(args) && hall_verified? && flute_and_dex?
      when "arceus"
        args[:map_id] == @hall_id && args[:place] == HALL && hall_verified? && flute_and_dex? &&
          args[:battle_key] == "arceus_challenge" && !args[:fight].nil?
      else
        false
      end
    end

    def dex_receipt(args)
      return nil unless ready?(args, @port.progress) && args[:key] == "seek-all"
      unless @dex_complete.call(REGION, :all_non_mythicals_caught) == true
        @prompt_phone.call(:seek_remaining_hisui_species)
        return nil
      end
      { "confirmed" => true, "hisui_dex_all_non_mythicals" => true }
    end

    def flute_receipt(args)
      return nil unless args[:key] == "flute" && ready?(args, @port.progress)
      maps = ascent_map_proofs
      return nil unless maps
      # Host must prove both maps, scoped transfer and safe arrival/return before
      # animating the stairway or producing this receipt. The host must enqueue
      # the next event until StoryRuntime finishes recording the flute stage.
      receipt = @run_ascent.call(@temple_id, @hall_id)
      return nil unless receipt.is_a?(Hash) && receipt["source"] == @temple_id && receipt["destination"] == @hall_id &&
                        receipt["arrived"] == true && receipt["return_verified"] == true &&
                        receipt["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) && @verify_ascent.call(receipt) == true
      # Arrival legitimately leaves the Temple; only recheck the installed
      # pair and unlocks here, not the player's pre-ascent position.
      return nil unless @port.progress.completed.include?(26) && hall_verified? && flute_and_dex?
      return nil unless ascent_map_proofs == maps
      { "confirmed" => true, "hisui_dex_all_non_mythicals" => true }
    end

    def noble_receipt(args)
      return nil unless args[:key] == "arceus" && ready?(args, @port.progress) && !@in_challenge
      @in_challenge = true
      token = nil
      begin
        # The special balm counter belongs only to this arena session;
        # it never removes the permanent Arc Phone or changes the shared bag.
        token = @start_balm_session.call(@hall_id, :mysterious_balm_overlay)
        return nil if token.nil? || token == false
        result = @play_challenge.call(args.fetch(:fight), token)
        return nil unless result == :noble_cleared
        { "battle" => "arceus_challenge", "noble_cleared" => true }
      ensure
        begin
          @end_balm_session.call(token) if token && token != false
        ensure
          @in_challenge = false
        end
      end
    end

    private

    def temple?(args)
      args[:map_id] == @temple_id && args[:place] == TEMPLE && @map_installed.call(@temple_id) == true &&
        Array(@port.bind(@temple_id)&.fetch("places", [])).include?(TEMPLE)
    end

    def ascent_map_proofs
      temple = @port.bind(@temple_id)
      hall = @port.bind(@hall_id)
      return nil unless temple && hall
      [temple, hall].map { |map| [map["proof"].dup.freeze, map["map_sha256"]&.dup&.freeze].freeze }.freeze
    end

    def hall_verified?
      return false unless @hall_id.is_a?(Integer) && @hall_id != @temple_id &&
                          @map_installed.call(@temple_id) == true && @map_installed.call(@hall_id) == true
      Array(@port.bind(@hall_id)&.fetch("places", [])).include?(HALL) &&
        @verify_hall_pair.call(@temple_id, @hall_id) == true
    end

    def flute_and_dex?
      @bag_has.call(FLUTE) == true &&
        @dex_complete.call(REGION, :all_non_mythicals_caught) == true
    end
  end
end
