# frozen_string_literal: true
require_relative "blue_battles"

module Hisui
  class BlueStoryCaptures
    # Tutorial and Dusclops are authored as named species, not as ordinary
    # encounter pools or invented levels. The native placement supplies level.
    LOCAL = {"bidoof" => ["BIDOOF", "direct"], "starly" => ["STARLY", "stealth"],
             "shinx" => ["SHINX", "battle"], "dusclops" => ["DUSCLOPS", nil]}.freeze
    CAPTURES = %w[bidoof starly shinx dusclops first_legend mesprit azelf uxie heatran cresselia regigigas].freeze
    ALPHAS = %w[alpha_kricketune alpha_hisuian_goodra alpha_overqwil alpha_hisuian_zoroark alpha_vespiquen].freeze

    def initialize(port:, battles:, owned:, allocation:, receipt_for:, verify_receipt:, launch_capture:)
      @port, @battles, @owned, @allocation = port, battles, owned, allocation
      @receipt_for, @verify_receipt, @launch_capture = receipt_for, verify_receipt, launch_capture
      @busy = false
    end

    def encounter(args, mode = :capture, allow_new: true)
      key = args[:battle_key]
      return nil if @busy || !(CAPTURES.include?(key) || ALPHAS.include?(key) || key == "counterpart_origin")
      return nil unless @port.bind(args[:map_id]) && args[:event_id].is_a?(Integer)
      place = @allocation.call(args)
      return nil unless place.is_a?(Hash) && place[:map_id] == args[:map_id] &&
                        place[:event_id] == args[:event_id] && place[:key] == key &&
                        place[:proof].to_s.match?(/\A[0-9a-f]{64}\z/)
      entry = resolve_entry(args, place)
      return nil unless entry
      species, level, method = entry
      return nil unless level.is_a?(Integer) && level.between?(1, 100) && @battles.species_for(species)
      # The species and level do not establish that a native placement is an
      # Alpha. Do not launch or credit ordinary variants in the lake trials.
      if ALPHAS.include?(key)
        return nil unless mode == :alpha && place[:alpha] == true
        return nil if key == "alpha_kricketune" && (species != "KRICKETUNE" || level != 12)
        return nil if key == "alpha_vespiquen" && (species != "VESPIQUEN" || level != 60)
      end

      @busy = true
      begin
        # A stored receipt permits retrying a scene after a capture, without
        # manufacturing a new opponent or crediting an existing Pokémon.
        result = @receipt_for.call(args, species)
        unless result
          return nil unless allow_new
          # Check the live clock only before launching a new Dusclops
          # encounter. The verified native capture receipt can be resumed
          # after dawn without launching another battle.
          if key == "dusclops" && !%w[night deep_night].include?(place[:current_time].to_s)
            return nil
          end
          before = owned_ids
          return nil unless before
          result = @launch_capture.call(args, species, level, method, mode, before)
          if result.is_a?(Hash) && result[:decision] == :captured
            return nil if before.include?(result[:personal_id])
          end
        end
        acknowledge(args, species, method, mode, result)
      ensure
        @busy = false
      end
    end

    def story_handlers(fallback)
      fallback.merge(
        "capture" => lambda { |args| CAPTURES.include?(args[:battle_key]) ? encounter(args) : fallback["capture"]&.call(args) },
        "battle-or-capture" => lambda do |args|
          ALPHAS.include?(args[:battle_key]) ? encounter(args, :alpha) : fallback["battle-or-capture"]&.call(args)
        end
      ).freeze
    end

    private

    def resolve_entry(args, location)
      key = args[:battle_key]
      if LOCAL.key?(key)
        species, method = LOCAL.fetch(key)
        return nil unless location[:species] == species && (method.nil? || location[:method] == method)
        return [species, location[:level], method]
      end
      row = args[:fight]
      return nil unless row.is_a?(Hash)
      entry = row["species"] ? row : row.dig("teams", 0, 0)
      return nil unless entry.is_a?(Hash)
      expected = case key
                 when "first_legend" then @port.progress.origin_pair&.first
                 when "counterpart_origin" then @port.progress.origin_pair&.last
                 else entry["species"]
                 end
      return nil unless expected && entry["species"] == expected
      [expected, entry["level"], nil]
    end

    def owned_ids
      owned = @owned.call
      return nil unless owned.is_a?(Array) && owned.all? { |m| m.respond_to?(:personalID) }
      owned.map(&:personalID).freeze
    end

    def acknowledge(args, species, method, mode, result)
      return nil unless result.is_a?(Hash) && result[:species] == species && @verify_receipt.call(args, result) == true
      key = args[:battle_key]
      if result[:decision] == :win && mode == :alpha
        return {"battle" => key, "outcome" => "win"}.freeze
      end
      return nil unless result[:decision] == :captured && result[:personal_id].is_a?(Integer)
      return nil unless method.nil? || result[:method] == method
      return nil if mode == :origin && result[:ball_key] != "origin_ball"
      expected = @battles.species_for(species)
      snapshot = @owned.call
      return nil unless expected && snapshot.is_a?(Array)
      matches = snapshot.select { |mon| mon.respond_to?(:personalID) && mon.personalID == result[:personal_id] }
      return nil unless matches.size == 1 && matches.first.species == expected["base"] &&
                        matches.first.form == expected["form"]
      evidence = {"battle" => key, "species" => mode == :origin ? species : [species],
                  "capture_confirmed" => true, "mode" => method}
      evidence["time"] = "night" if key == "dusclops"
      evidence.freeze
    end
  end
end
