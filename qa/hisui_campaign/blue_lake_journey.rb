# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueLakeJourney
    LAKES = {
      14 => ["verity", "lake-verity", "verity-cavern", "alpha_hisuian_goodra", "mesprits_plume"],
      15 => ["valor", "lake-valor", "valor-cavern", "alpha_overqwil", "azelfs_fang"],
      16 => ["acuity", "lake-acuity", "acuity-cavern", "alpha_hisuian_zoroark", "uxies_claw"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, inventory:, live:, reviewed:, open_by_arc_phone:, verify_pair_and_opening:)
      @port, @inventory, @live, @reviewed = port, inventory, live, reviewed
      @open_by_arc_phone, @verify_pair_and_opening = open_by_arc_phone, verify_pair_and_opening
      @claim_in_progress = false
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[scene battle-or-capture trial].each do |kind|
        routes[kind] = lambda do |args|
          m = args[:mission]
          if LAKES.key?(m)
            step(args, kind, fallback[kind])
          elsif m == 17 && args[:key] == "forge" && kind == "scene"
            forge(args, fallback[kind])
          else
            fallback[kind]&.call(args)
          end
        end
      end
      routes.freeze
    end

    # This only gates the inward route for a verified pair. It never schedules
    # a transfer or gates a physically reviewed return from the cave.
    def enter?(mission:, map_id:, event_id:)
      profile = LAKES[mission]
      return false unless profile
      lake, shore, cave = profile.first(3)
      action = "lake_entry:#{lake}"
      sha = reviewed_revision(map_id, event_id, shore, action)
      return false unless sha
      access = "lake_open:#{lake}"
      @port.progress.completed.include?(13) && @port.progress.fact?(access) &&
        @verify_pair_and_opening.call(mission, shore, cave, nil) == true &&
        reviewed_revision(map_id, event_id, shore, action) == sha &&
        @port.progress.completed.include?(13) && @port.progress.fact?(access)
    end

    # If the reward was earned with a full bag, retry the one item at its
    # reviewed source, not every pending item in the entire campaign.
    def claim(source:, map_id:, event_id:)
      return nil if @claim_in_progress || !source.is_a?(String)
      source = source.dup.freeze
      row = LAKES.find { |_, profile| profile.last == source }
      return nil unless source == "red_chain" || row
      place = row ? row[1][2] : "shrouded-ruins"
      @claim_in_progress = true
      begin
        action = "claim:#{source}"
        sha = reviewed_revision(map_id, event_id, place, action)
        return nil unless sha
        if row
          return nil unless @port.progress.completed.include?(row[0])
        else
          return nil unless gifts_complete?
        end
        return nil unless reviewed_revision(map_id, event_id, place, action) == sha &&
                          @port.progress.fact?(source)
        @inventory.flush_rewards(labels: [source].freeze)
      ensure
        @claim_in_progress = false
      end
    end

    private

    def step(args, kind, previous)
      return nil unless @port.progress.completed.include?(13) && @port.progress.fact?("clan_ally") && @port.progress.clan
      mission = args[:mission]
      lake, shore, cave, alpha = LAKES.fetch(mission)
      map, event = args.values_at(:map_id, :event_id)
      if kind == "scene" && args[:key] == "arrive"
        action = "open_lake:#{lake}"
        return nil unless args[:place] == shore && @port.progress.fact?("arc_phone")
        sha = reviewed_revision(map, event, shore, action)
        return nil unless sha
        clan = @port.progress.clan.to_s.dup.freeze
        stamp = "hisui:mission:#{mission}:open_lake"
        receipt = @open_by_arc_phone.call(args, @port.progress.clan, stamp)
        return nil unless receipt.is_a?(Hash) && receipt["stamp"] == stamp && receipt["lake"] == lake &&
                          receipt["source"] == "arc_phone" && receipt["opened"] == true && receipt["proof"].to_s.match?(SHA) &&
                          @verify_pair_and_opening.call(mission, shore, cave, receipt) == true &&
                          reviewed_revision(map, event, shore, action) == sha
        # A reload in the native scene must not apply an opening to a different
        # lake event or a save whose ally and Arc Phone were not established.
        return nil unless args.values_at(:mission, :key, :place, :map_id, :event_id) ==
                          [mission, "arrive", shore, map, event]
        progress = @port.progress
        return nil unless progress.clan.to_s == clan && progress.completed.include?(13) &&
                          progress.fact?("clan_ally") && progress.fact?("arc_phone")
        {"confirmed" => true}.freeze
      elsif args[:place] == cave && @port.progress.fact?("lake_open:#{lake}") &&
            reviewed?(map, event, cave, "lake_#{kind}:#{lake}")
        if kind == "battle-or-capture" && args[:key] == "alpha" && args[:battle_key] == alpha
          action = "lake_battle-or-capture:#{lake}"
          sha = reviewed_revision(map, event, cave, action)
          return nil unless sha
          progress = @port.progress
          clan = progress.clan
          return nil unless clan && progress.completed.include?(13) && progress.fact?("clan_ally") &&
                            progress.fact?("lake_open:#{lake}")
          clan = clan.to_s.dup.freeze
          result = previous&.call(args)
          # Keep the battle receipt at its original lake and save branch. The
          # next event must not unlock if a native callback replaced either.
          return nil unless result && reviewed_revision(map, event, cave, action) == sha &&
                            args.values_at(:mission, :key, :place, :map_id, :event_id, :battle_key) ==
                              [mission, "alpha", cave, map, event, alpha]
          progress = @port.progress
          return nil unless progress.clan.to_s == clan && progress.completed.include?(13) &&
                            progress.fact?("clan_ally") && progress.fact?("lake_open:#{lake}")
          result
        elsif kind == "trial" && args[:key] == "trial" && @port.progress.fact?("resolved:#{alpha}")
          previous&.call(args)
        end
      end
    end

    def forge(args, previous)
      return nil unless args[:place] == "shrouded-ruins" && args[:actor] == "Cogita" &&
                        gifts_complete? && reviewed?(args[:map_id], args[:event_id], "shrouded-ruins", "forge_red_chain")
      previous&.call(args)
    end

    def gifts_complete?
      LAKES.all? { |id, profile| @port.progress.completed.include?(id) && @port.progress.fact?(profile.last) }
    end

    # Opening and entry may invoke native scene callbacks. Their evidence
    # cannot unlock an entrance standing on a different map revision.
    def reviewed_revision(map_id, event_id, place, action)
      return nil unless reviewed?(map_id, event_id, place, action)
      row = @port.bind(map_id)
      sha = row && row["map_sha256"]
      sha.dup.freeze if sha.is_a?(String) && sha.match?(SHA)
    end

    def reviewed?(map_id, event_id, place, action)
      row = @port.bind(map_id)
      row && Array(row["places"]).include?(place) && @live.call(map_id, event_id) == true &&
        @reviewed.call(map_id, event_id, place, action) == true
    end
  end
end
