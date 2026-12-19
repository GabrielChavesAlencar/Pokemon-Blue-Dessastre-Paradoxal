# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueIcelandsQuest
    MISSION = 12
    DOORS = [%w[rock steel ice], %w[ice rock steel rock ice], %w[steel ice rock ice steel rock]].map(&:freeze).freeze
    TRIALS = {
      "gaeric" => ["avaluggs-legacy", "Gaeric", "gaeric_trial", "gaeric_ice",
                    "1v2", [["GLALIE", 48], ["FROSLASS", 24]]],
      "trial" => ["snowpoint-temple-upper", "Sabi", "sabi_trial", "sabi_temple",
                   "1v3", [["RHYPERIOR", 50], ["MAGMORTAR", 30], ["ELECTIVIRE", 30]]]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, inventory:, battles:, live:, reviewed:, scene:, verify_scene:,
                   door_receipts:, verify_doors:, asymmetric_battle:, verify_battle:,
                   roof_duel:, glide_verified:, balms_ready:)
      @port, @inventory, @battles, @live, @reviewed = port, inventory, battles, live, reviewed
      @scene, @verify_scene = scene, verify_scene
      @door_receipts, @verify_doors = door_receipts, verify_doors
      @asymmetric_battle, @verify_battle, @roof_duel = asymmetric_battle, verify_battle, roof_duel
      @glide_verified, @balms_ready = glide_verified, balms_ready
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[rank battle scene puzzle item noble dialogue].each do |kind|
        routes[kind] = lambda do |args|
          args[:mission] == MISSION ? play(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def play(args, kind, previous)
      return nil unless @port.progress.completed.include?(11)
      key = args[:key]
      return trial(args) if kind == "battle" && TRIALS.key?(key)
      case [kind, key]
      when ["rank", "rank-five"]
        fifth_star(args, previous)
      when ["scene", "find-sabi"]
        return nil unless @port.progress.fact?("gaeric_trial")
        checked_scene(args, "alabaster-icelands", "Sabi", "find_sabi") ? {"confirmed" => true}.freeze : nil
      when ["puzzle", "doors"]
        open_temple(args)
      when ["battle", "roof"]
        braviary(args)
      when ["item", "eternal-ice"]
        action = "collect_eternal_ice"
        site = scene_site(args, "avaluggs-legacy", nil, action)
        return nil unless site && @port.progress.abilities.include?("ride:braviary") &&
                          @glide_verified.call(args, "snowpoint_roof_to_avaluggs_legacy_and_return") == true
        # The unique item is delivered through the existing reward queue,
        # after the landing and handover agree on the same installed site.
        return nil unless checked_scene(args, "avaluggs-legacy", nil, action, expected: site) &&
                          @port.progress.abilities.include?("ride:braviary")
        {"item_received" => true}.freeze
      when ["scene", "prepare-balms"]
        action = "prepare_avalugg_balms"
        site = scene_site(args, "icepeak-arena", "Gaeric", action)
        return nil unless site && @port.progress.fact?("eternal_ice") &&
                          @inventory.has_all_story_items?(["eternal_ice"]) &&
                          checked_scene(args, "icepeak-arena", "Gaeric", action, expected: site) &&
                          @balms_ready.call(args) == true &&
                          scene_site(args, "icepeak-arena", "Gaeric", action) == site
        {"confirmed" => true}.freeze
      when ["noble", "quell"]
        quell_avalugg(args, previous)
      when ["dialogue", "report"]
        return nil unless @port.progress.fact?("noble_avalugg")
        checked_scene(args, "galaxy-hall-3f", "Kamado", "avalugg_report") ? {"confirmed" => true}.freeze : nil
      end
    end

    def quell_avalugg(args, previous)
      return nil unless args[:battle_key] == "noble_avalugg"
      site = scene_site(args, "icepeak-arena", "Avalugg", "quell_avalugg")
      return nil unless site && avalugg_ready? && @balms_ready.call(args) == true &&
                        scene_site(args, "icepeak-arena", "Avalugg", "quell_avalugg") == site &&
                        args[:battle_key] == "noble_avalugg"
      result = previous&.call(args)
      # Let the noble runtime decide if the balm sequence finished, but
      # don't apply that result to a replacement arena or changed objective.
      return nil unless result && scene_site(args, "icepeak-arena", "Avalugg", "quell_avalugg") == site &&
                        args[:battle_key] == "noble_avalugg" && avalugg_ready?
      result
    end

    def avalugg_ready?
      progress = @port.progress
      progress.completed.include?(11) && %w[eternal_ice balm:avalugg].all? { |key| progress.fact?(key) }
    end

    def fifth_star(args, previous)
      return nil unless reviewed?(args, "galaxy-hall-1f", "Cyllene", "rank-five")
      row = previous&.call(args)
      return nil unless row.is_a?(Hash) && row["rank"] == 5 &&
                        row["research_points"].is_a?(Integer) && row["research_points"] >= 8500 &&
                        checked_scene(args, "galaxy-hall-1f", "Cyllene", "award_fifth_star")
      row
    end

    def open_temple(args)
      site = scene_site(args, "snowpoint-temple", "Sabi", "statue_doors")
      return nil unless site
      rows = @door_receipts.call(args)
      return nil unless rows.is_a?(Array) && rows.length == DOORS.length
      valid = rows.each_with_index.all? do |row, i|
        row.is_a?(Hash) && row["door"] == i + 1 && row["sequence"] == DOORS[i] &&
          row["opened"] == true && row["return_clear"] == true && row["proof"].to_s.match?(SHA)
      end
      # Each of the three statue doors must be observed independently.
      # These receipts never open the separately gated Regigigas basement.
      return nil unless valid && rows.map { |row| row.fetch("proof") }.uniq.length == DOORS.length &&
                        rows.none? { |row| row["regigigas_door_opened"] == true } &&
                        @verify_doors.call(args, rows) == true
      # Checking all three doors can leave the starting floor. Match the
      # original event arguments and installed revision without requiring live
      # presence at the entrance after a verified traversal.
      keys = [:mission, :key, :map_id, :event_id, :place, :actor]
      return nil unless args.values_at(*keys) == site.first(keys.length) && map_digest(args) == site.last &&
                        @port.progress.completed.include?(11)
      {"confirmed" => true}.freeze
    end

    def trial(args)
      key = args[:key]
      place, actor, logical, native, format, party = TRIALS.fetch(key)
      return nil unless @port.progress.fact?("survey_rank:5") && args[:battle_key] == logical &&
                        reviewed?(args, place, actor, key)
      fight = args[:fight]
      teams = [party.map { |species, level| {"species" => species, "level" => level} }]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "trainer", "kind", "mission") ==
                        [native, actor, "trainer", MISSION] && fight["teams"] == teams
      site = scene_site(args, place, actor, key)
      return nil unless site
      row = @asymmetric_battle.call(args, fight, format)
      return nil unless won?(args, row, native, format) && scene_site(args, place, actor, key) == site &&
                        args[:battle_key] == logical && @port.progress.fact?("survey_rank:5")
      {"battle" => logical, "outcome" => "win"}.freeze
    end

    def braviary(args)
      return nil unless args[:battle_key] == "braviary_trial" && @port.progress.fact?("sabi_trial") &&
                        reviewed?(args, "snowpoint-temple-roof", "Braviary", "roof_duel")
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "kind", "mission") ==
                        ["braviary_ride", "wild_story", MISSION] &&
                        fight["teams"] == [[{"species" => "BRAVIARY_HISUI", "level" => 54}]]
      site = scene_site(args, "snowpoint-temple-roof", "Braviary", "roof_duel")
      return nil unless site
      binding = @battles.species_for("BRAVIARY_HISUI")
      return nil unless binding && scene_site(args, "snowpoint-temple-roof", "Braviary", "roof_duel") == site
      row = @roof_duel.call(args, binding, 54, capture_allowed: false)
      return nil unless won?(args, row, "braviary_ride", "no_capture") &&
                        scene_site(args, "snowpoint-temple-roof", "Braviary", "roof_duel") == site &&
                        args[:battle_key] == "braviary_trial" && @port.progress.fact?("sabi_trial")
      {"battle" => "braviary_trial", "outcome" => "win"}.freeze
    end

    # Proof may outlive a floor change, but not a different installed map revision.
    def map_digest(args)
      sha = @port.bind(args[:map_id])&.fetch("map_sha256", nil)
      sha.dup.freeze if sha.is_a?(String) && sha.match?(SHA)
    end

    def won?(args, row, battle, format)
      row.is_a?(Hash) && row["battle"] == battle && row["format"] == format && row["outcome"] == "win" &&
        row["proof"].to_s.match?(SHA) && @verify_battle.call(args, row) == true
    end

    def scene_site(args, place, actor, action)
      mission, key, map_id, event_id = args.values_at(:mission, :key, :map_id, :event_id)
      return nil unless mission == MISSION && key.is_a?(String)
      keys = [:mission, :key, :map_id, :event_id, :place, :actor]
      identity = [mission, key.dup.freeze, map_id, event_id, place, actor]
      return nil unless args.values_at(*keys) == identity
      digest = map_digest(args)
      return nil unless digest && reviewed?(args, place, actor, action) &&
                        args.values_at(*keys) == identity && map_digest(args) == digest
      [*identity, digest].freeze
    end

    def checked_scene(args, place, actor, action, expected: nil)
      origin = scene_site(args, place, actor, action)
      return false unless origin && (!expected || origin == expected)
      stamp = "hisui:mission:12:#{action}"
      row = @scene.call(action, args, stamp)
      row.is_a?(Hash) && row["stamp"] == stamp && row["action"] == action && row["confirmed"] == true &&
        row["proof"].to_s.match?(SHA) && @verify_scene.call(args, row) == true &&
        scene_site(args, place, actor, action) == origin
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
