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
        return nil unless @port.progress.fact?("survey_rank:3") && args[:battle_key] == "irida_glaceon_eevee" &&
                          reviewed?(args, "beachside-camp", "Irida", "irida")
        party = [{"species" => "GLACEON", "level" => 30}, {"species" => "EEVEE", "level" => 15}]
        fight = args[:fight]
        return nil unless roster?(fight, "irida_coast", "Irida", party)
        @battles.launch_trainer(fight) == :win ? {"battle" => "irida_glaceon_eevee", "outcome" => "win"}.freeze : nil
      when ["capture", "dusclops"]
        return nil unless args[:battle_key] == "dusclops" && reviewed?(args, "deadwood-haunt", nil, "dusclops")
        result = previous&.call(args)
        return nil unless result.is_a?(Hash) && result["battle"] == "dusclops" && result["time"] == "night" &&
                          result["capture_confirmed"] == true && result["species"] == ["DUSCLOPS"]
        result
      when ["ride", "cross"]
        crossing(args)
      when ["battle", "rescue"]
        rescue_firespit(args)
      when ["noble", "quell"]
        return nil unless args[:battle_key] == "noble_arcanine" &&
                          %w[firespit_sisters balm:arcanine].all? { |k| @port.progress.fact?(k) } &&
                          reviewed?(args, "molten-arena", "Arcanine", "quell-arcanine") && @balms_ready.call(args) == true
        previous&.call(args)
      end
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
      return nil unless row.is_a?(Hash) && row["ride"] == "basculegion" && row["passed_water"] == true &&
                        row["arrived_on_land"] == true && row["return_ready"] == true &&
                        row["proof"].to_s.match?(SHA) && @verify_crossing.call(args, row) == true
      {"confirmed" => true}.freeze
    end

    def rescue_firespit(args)
      rows = args[:fight]
      return nil unless args[:battle_key] == "firespit_sisters" && rows.is_a?(Array) && rows.length == TRIO.length &&
                        reviewed?(args, "firespit-island", "Miss Fortune sisters", "rescue_firespit")
      return nil unless TRIO.each_with_index.all? { |(key, name, party), i| roster?(rows[i], key, name, party) }
      results = []
      rows.each do |row|
        return nil unless reviewed?(args, "firespit-island", "Miss Fortune sisters", "rescue_firespit") &&
                          @battles.launch_trainer(row) == :win
        results << row.fetch("key")
      end
      {"battle" => "firespit_sisters", "outcome" => "win", "rounds" => results.freeze}.freeze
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
