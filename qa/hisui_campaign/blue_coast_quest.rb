# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueCoastQuest
    SCENES = {
      [9, "welcome"] => ["prelude-beach", "Kamado", "coast_new_arrival"],
      [9, "orders"] => ["galaxy-hall-3f", "Kamado", "coast_orders"],
      [10, "palina"] => ["veilstone-cape", "Palina", "palina_request"],
      [10, "iscan"] => ["aipom-hill", "Iscan", "iscan_request"],
      [10, "prepare-food"] => ["aipom-hill", "Iscan", "prepare_basculegion_food"],
      [10, "ride"] => ["ginkgo-landing", "Iscan", "basculegion_accepts"],
      [10, "prepare-balms"] => ["molten-arena", "Palina", "prepare_arcanine_balms"],
      [10, "report"] => ["galaxy-hall-3f", "Kamado", "arcanine_report"]
    }.freeze
    TRIO = [
      ["clover_firespit", "Clover", [{"species" => "ABOMASNOW", "level" => 35}]],
      ["coin_firespit", "Coin", [{"species" => "TOXICROAK", "level" => 34}]],
      ["charm_firespit", "Charm", [{"species" => "RHYDON", "level" => 34}, {"species" => "GENGAR", "level" => 35}]]
    ].freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, live:, reviewed:, scene:, verify_scene:, dark_pulse_from_capture:,
                   crossing_receipt:, verify_crossing:, balms_ready:)
      @port, @battles, @live, @reviewed = port, battles, live, reviewed
      @scene, @verify_scene, @dark_pulse_from_capture = scene, verify_scene, dark_pulse_from_capture
      @crossing_receipt, @verify_crossing, @balms_ready = crossing_receipt, verify_crossing, balms_ready
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[dialogue scene rank battle capture ride noble].each do |kind|
        routes[kind] = lambda do |args|
          [9, 10].include?(args[:mission]) ? play(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def play(args, kind, previous)
      m, key = args.values_at(:mission, :key)
      return nil unless @port.progress.completed.include?(m - 1)
      return planned_scene(args, key) if SCENES.key?([m, key]) && %w[dialogue scene ride].include?(kind)
      return nil unless m == 10
      case [kind, key]
      when ["rank", "rank-three"]
        return nil unless reviewed?(args, "galaxy-hall-1f", "Cyllene", "rank-three")
        result = previous&.call(args)
        return nil unless result.is_a?(Hash) && result["rank"] == 3 &&
                          result["research_points"].is_a?(Integer) && result["research_points"] >= 3500 &&
                          confirmed_scene(args, "galaxy-hall-1f", "Cyllene", "award_third_star")
        result
      when ["battle", "irida"]
        site = battle_site(args, "irida", "beachside-camp", "Irida", "irida_glaceon_eevee", "irida")
        return nil unless site && @port.progress.fact?("survey_rank:3")
        party = [{"species" => "GLACEON", "level" => 30}, {"species" => "EEVEE", "level" => 15}]
        fight = args[:fight]
        return nil unless roster?(fight, "irida_coast", "Irida", party)
        return nil unless @battles.launch_trainer(fight) == :win
        return nil unless battle_site(args, "irida", "beachside-camp", "Irida", "irida_glaceon_eevee", "irida") == site &&
                          @port.progress.fact?("survey_rank:3")
        {"battle" => "irida_glaceon_eevee", "outcome" => "win"}.freeze
      when ["capture", "dusclops"]
        site = battle_site(args, "dusclops", "deadwood-haunt", nil, "dusclops", "dusclops")
        return nil unless site
        result = previous&.call(args)
        return nil unless result.is_a?(Hash) && result["battle"] == "dusclops" && result["time"] == "night" &&
                          result["capture_confirmed"] == true && result["species"] == ["DUSCLOPS"]
        # Use the time in the capture receipt; an overnight retry of an
        # already-completed capture need not wait for night again.
        return nil unless battle_site(args, "dusclops", "deadwood-haunt", nil, "dusclops", "dusclops") == site &&
                          @port.progress.completed.include?(9)
        result
      when ["ride", "cross"]
        crossing(args)
      when ["battle", "rescue"]
        rescue_firespit(args)
      when ["noble", "quell"]
        quell_arcanine(args, previous)
      end
    end

    def quell_arcanine(args, previous)
      site = arcanine_site(args)
      return nil unless site && arcanine_ready? && @balms_ready.call(args) == true && arcanine_site(args) == site
      result = previous&.call(args)
      return nil unless result && arcanine_site(args) == site && arcanine_ready?
      result
    end

    def arcanine_site(args)
      battle_site(args, "quell", "molten-arena", "Arcanine", "noble_arcanine", "quell-arcanine")
    end

    def arcanine_ready?
      progress = @port.progress
      progress.completed.include?(9) && %w[firespit_sisters balm:arcanine].all? { |key| progress.fact?(key) }
    end

    def planned_scene(args, key)
      place, actor, action = SCENES.fetch([args[:mission], key])
      return nil unless reviewed?(args, place, actor, action)
      case key
      when "prepare-food"
        return nil unless @port.progress.fact?("caught:dusclops") && @dark_pulse_from_capture.call(args) == true
      when "ride"
        return nil unless @port.progress.fact?("basculegion_food")
      when "prepare-balms"
        return nil unless @port.progress.fact?("firespit_sisters")
      when "report"
        return nil unless @port.progress.fact?("noble_arcanine")
      end
      return nil unless confirmed_scene(args, place, actor, action)
      return nil if key == "prepare-balms" && @balms_ready.call(args) != true
      {"confirmed" => true}.freeze
    end

    def crossing(args)
      return nil unless @port.progress.abilities.include?("ride:basculegion") &&
                        reviewed?(args, "firespit-island", nil, "cross_firespit")
      row = @crossing_receipt.call(args)
      return nil unless crossing_ready?(args, row)
      return nil unless @verify_crossing.call(args, row) == true
      # Verification can span native scene work. An arrival no longer live
      # or a crossing tied to an earlier map version cannot advance the story.
      return nil unless reviewed?(args, "firespit-island", nil, "cross_firespit") &&
                        crossing_ready?(args, row)
      {"confirmed" => true}.freeze
    end

    def crossing_ready?(args, row)
      row.is_a?(Hash) && row["ride"] == "basculegion" && row["passed_water"] == true &&
        row["arrived_on_land"] == true && row["return_ready"] == true &&
        row["proof"].to_s.match?(SHA) && crossing_endpoints?(args, row)
    end

    # A crossing receipt describes distinct observed departure and arrival
    # positions and the independently reviewed return route. Its host verifier
    # still checks actual movement, surfs, native terrain, and the current event.
    def crossing_endpoints?(args, row)
      start, finish = row.values_at("departure", "disembark")
      return false unless coast_pose?(start) && coast_pose?(finish) &&
                          finish["pose"][0] == args[:map_id] && row["arrival_event_id"] == args[:event_id] &&
                          finish["place"] == "firespit-island" && start["place"] != "firespit-island" &&
                          start["pose"].first(3) != finish["pose"].first(3)
      reverse = row["return_route"]
      return false unless reverse.is_a?(Hash) && reverse["proof"].to_s.match?(SHA)
      from, to = reverse.values_at("departure", "disembark")
      coast_pose?(from) && coast_pose?(to) &&
        [placement_identity(from), placement_identity(to)] == [placement_identity(finish), placement_identity(start)]
    end

    def placement_identity(point)
      [point.fetch("pose").first(3), point.fetch("place"), point.fetch("map_sha256")]
    end

    def coast_pose?(point)
      return false unless point.is_a?(Hash) && point["dry_land"] == true && point["map_sha256"].to_s.match?(SHA)
      pose = point["pose"]
      return false unless pose.is_a?(Array) && pose.size == 4 &&
                          pose.first(3).all? { |n| n.is_a?(Integer) && n >= 0 } &&
                          [2, 4, 6, 8].include?(pose[3])
      map = @port.bind(pose[0])
      map && map["map_region"] == "cobalt" && map["map_sha256"] == point["map_sha256"] &&
        Array(map["places"]).include?(point["place"])
    end

    def rescue_firespit(args)
      rows = args[:fight]
      site = rescue_site(args)
      return nil unless site && rows.is_a?(Array) && rows.length == TRIO.length
      return nil unless TRIO.each_with_index.all? { |(key, name, party), i| roster?(rows[i], key, name, party) }
      results = []
      TRIO.each_with_index do |(key, name, party), i|
        # A native battle can return after a reload. Recheck the event
        # and canonical next roster instead of continuing a stale chain.
        return nil unless rescue_site(args) == site
        row = rows[i]
        return nil unless roster?(row, key, name, party) && @battles.launch_trainer(row) == :win
        results << key
      end
      return nil unless rescue_site(args) == site && @port.progress.completed.include?(9)
      {"battle" => "firespit_sisters", "outcome" => "win", "rounds" => results.freeze}.freeze
    end

    def rescue_site(args)
      battle_site(args, "rescue", "firespit-island", "Miss Fortune sisters", "firespit_sisters", "rescue_firespit")
    end

    def battle_site(args, key, place, actor, battle, action)
      map, event = args.values_at(:map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :battle_key, :map_id, :event_id]
      identity = [10, key, place, actor, battle, map, event]
      return nil unless args.values_at(*keys) == identity
      digest = @port.bind(map)&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA)
      digest = digest.dup.freeze
      return nil unless reviewed?(args, place, actor, action) && args.values_at(*keys) == identity &&
                        @port.bind(map)&.fetch("map_sha256", nil) == digest
      [map, event, digest].freeze
    end

    def roster?(row, key, name, team)
      row.is_a?(Hash) && row.values_at("key", "trainer", "kind", "mission") == [key, name, "trainer", 10] &&
        row["teams"] == [team]
    end

    def confirmed_scene(args, place, actor, action)
      return false unless reviewed?(args, place, actor, action)
      stamp = "hisui:mission:#{args[:mission]}:#{action}"
      row = @scene.call(action, args, stamp)
      row.is_a?(Hash) && row["stamp"] == stamp && row["action"] == action && row["confirmed"] == true &&
        row["proof"].to_s.match?(SHA) && @verify_scene.call(args, row) == true
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
