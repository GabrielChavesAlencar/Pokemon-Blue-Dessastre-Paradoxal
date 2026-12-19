# frozen_string_literal: true
require_relative "origin_runtime"
require_relative "blue_story_inventory"

module Hisui
  class BlueFinale
    SHA = /\A[0-9a-f]{64}\z/
    ARCEUS_RECEIPT = "hisui:mission:27:arceus_joins".freeze

    def initialize(port:, inventory:, origin:, live:, reviewed:, plaza_scene:, verify_plaza:,
                   read_challenge_win:, record_challenge_win:, verify_challenge_win:,
                   grant_arceus_once:, verify_gift:)
      @port, @inventory, @origin, @live, @reviewed = port, inventory, origin, live, reviewed
      @plaza_scene, @verify_plaza = plaza_scene, verify_plaza
      @read_challenge_win, @record_challenge_win, @verify_challenge_win =
        read_challenge_win, record_challenge_win, verify_challenge_win
      @grant_arceus_once, @verify_gift = grant_arceus_once, verify_gift
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[trade dialogue battle battle-sequence dex scene noble].each do |kind|
        routes[kind] = lambda do |args|
          case args[:mission]
          when 26 then remaining_plates(args, kind, fallback[kind])
          when 27 then challenge(args, kind)
          else fallback[kind]&.call(args)
          end
        end
      end
      routes.freeze
    end

    private

    def remaining_plates(args, kind, previous)
      return nil unless [21, 22, 23, 24, 25].all? { |id| @port.progress.completed.include?(id) }
      case [kind, args[:key]]
      when ["trade", "wood"]
        required_before_pixie = BlueStoryInventory::PLATES - ["pixie_plate"]
        site = reviewed_site(args, "cogita-tent", "Cogita", "pixie_trade")
        return nil unless site && @inventory.has_all_story_items?(required_before_pixie)
        return nil unless reviewed_site(args, "cogita-tent", "Cogita", "pixie_trade") == site
        result = previous&.call(args)
        return nil unless result.is_a?(Hash) && result["trade_confirmed"] == true
        # If the native exchange was applied before interruption, retry its
        # existing receipt. Advance only with the Plate in the actual bag.
        return nil unless @inventory.has_all_story_items?(BlueStoryInventory::PLATES) &&
                          reviewed_site(args, "cogita-tent", "Cogita", "pixie_trade") == site
        result
      when ["dialogue", "plaza"]
        site = reviewed_site(args, "sacred-plaza", "Volo", "volo_plaza")
        return nil unless site
        plates = @inventory.owned_plate_keys
        return nil unless @port.progress.hisui_plates_ready?(plates) &&
                          reviewed_site(args, "sacred-plaza", "Volo", "volo_plaza") == site
        receipt = @plaza_scene.call(args, "hisui:mission:26:plaza")
        return nil unless receipt.is_a?(Hash) && receipt["scene"] == "volo_plaza" &&
                          receipt["confirmed"] == true && receipt["proof"].to_s.match?(SHA)
        return nil unless reviewed_site(args, "sacred-plaza", "Volo", "volo_plaza") == site &&
                          @verify_plaza.call(args, receipt) == true
        # Commit with the plates currently owned, not a pre-dialogue snapshot.
        owned = @inventory.owned_plate_keys
        return nil unless @port.progress.hisui_plates_ready?(owned) &&
                          reviewed_site(args, "sacred-plaza", "Volo", "volo_plaza") == site
        {"confirmed" => true, "plate_ids" => owned.freeze}.freeze
      when ["battle", "volo"]
        return nil unless reviewed?(args, "temple-of-sinnoh", "Volo", "volo_chain")
        previous&.call(args)
      # Giratina cannot be resumed as a separate event. The existing progress
      # handler commits both steps only from one uninterrupted Volo chain.
      end
    end

    def challenge(args, kind)
      return nil unless @origin && @port.progress.completed.include?(26)
      case [kind, args[:key]]
      when ["dex", "seek-all"]
        return nil unless reviewed?(args, "temple-of-sinnoh", nil, "seek_hisui_dex")
        @origin.dex_receipt(args)
      when ["scene", "flute"]
        return nil unless reviewed?(args, "temple-of-sinnoh", nil, "azure_flute_ascent")
        @origin.flute_receipt(args)
      when ["noble", "arceus"]
        receive_arceus(args)
      end
    end

    def receive_arceus(args)
      site = reviewed_site(args, "hall-of-origin", "Arceus", "arceus_challenge")
      return nil unless site && @origin.ready?(args, @port.progress)
      return nil unless reviewed_site(args, "hall-of-origin", "Arceus", "arceus_challenge") == site
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "kind", "mission") ==
                        ["arceus_final", "legendary_boss", 27] &&
                        fight["teams"] == [[{"species" => "ARCEUS", "level" => 75}]]
      win = @read_challenge_win.call(args, ARCEUS_RECEIPT)
      unless win
        return nil unless reviewed_site(args, "hall-of-origin", "Arceus", "arceus_challenge") == site
        result = @origin.noble_receipt(args)
        return nil unless result.is_a?(Hash) && result["noble_cleared"] == true
        win = @record_challenge_win.call(args, ARCEUS_RECEIPT, result)
      end
      return nil unless win.is_a?(Hash) && win["stamp"] == ARCEUS_RECEIPT && win["cleared"] == true &&
                        win["proof"].to_s.match?(SHA) && @verify_challenge_win.call(args, win) == true
      # The win receipt stays available if the battle or reward dialog
      # moved the player out of the Hall. Return to the reviewed event to
      # receive Arceus; never restart the challenge only to pay the reward.
      return nil unless reviewed_site(args, "hall-of-origin", "Arceus", "arceus_challenge") == site &&
                        @origin.ready?(args, @port.progress)
      return nil unless reviewed_site(args, "hall-of-origin", "Arceus", "arceus_challenge") == site
      receipt = @grant_arceus_once.call(args, ARCEUS_RECEIPT)
      return nil unless receipt.is_a?(Hash) && receipt["stamp"] == ARCEUS_RECEIPT &&
                        receipt["species"] == "ARCEUS" && receipt["personal_id"].is_a?(Integer) &&
                        %w[applied already_applied].include?(receipt["status"]) &&
                        receipt["proof"].to_s.match?(SHA) && @verify_gift.call(args, receipt) == true &&
                        reviewed_site(args, "hall-of-origin", "Arceus", "arceus_challenge") == site
      {"battle" => "arceus_challenge", "noble_cleared" => true}.freeze
    end

    def reviewed_site(args, place, actor, action)
      mission, step, map_id, event_id = args.values_at(:mission, :key, :map_id, :event_id)
      map = @port.bind(map_id)
      digest = map && map["map_sha256"]
      return nil unless digest.is_a?(String) && digest.match?(SHA) && step.is_a?(String)
      site = [mission, step.dup.freeze, map_id, event_id, digest.dup.freeze].freeze
      site if reviewed?(args, place, actor, action)
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
