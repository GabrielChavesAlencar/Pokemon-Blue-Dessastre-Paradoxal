# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueHighlandsQuest
    MISSION = 11
    SCENES = {
      "meet-ingo" => ["training-grounds", "Ingo", "meet_ingo"],
      "escort" => ["wayward-cave", "Ingo", "escort_wayward"],
      "quarry" => ["ancient-quarry", "Ingo", "cross_quarry"],
      "climb" => ["coronet-highlands", "Ingo", "sneasler_accepts"],
      "prepare-balms" => ["moonview-arena", "Melli", "prepare_electrode_balms"],
      "report" => ["galaxy-hall-3f", "Kamado", "electrode_report"]
    }.freeze
    FIGHTS = {
      "adaman-test" => ["galaxy-hall-approach", "Adaman", "adaman_test", "adaman_highlands", [["LEAFEON", 36], ["EEVEE", 18]]],
      "first-melli" => ["wayward-wood", "Melli", "melli_first", "melli_first", [["SKUNTANK", 40]]],
      "ingo-test" => ["coronet-highlands", "Ingo", "ingo_trial", "ingo_highlands", [["MACHOKE", 41], ["TANGELA", 41], ["GLISCOR", 42]]],
      "second-melli" => ["moonview-arena", "Melli", "melli_second", "melli_arena", [["SKUNTANK", 44], ["ZUBAT", 22], ["SKORUPI", 22]]]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, live:, reviewed:, scene:, verify_scene:, traverse_verified:,
                   three_on_one:, verify_three_on_one:, balms_ready:)
      @port, @battles, @live, @reviewed = port, battles, live, reviewed
      @scene, @verify_scene, @traverse_verified = scene, verify_scene, traverse_verified
      @three_on_one, @verify_three_on_one, @balms_ready = three_on_one, verify_three_on_one, balms_ready
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[dialogue scene rank battle ride noble].each do |kind|
        routes[kind] = lambda do |args|
          args[:mission] == MISSION ? play(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def play(args, kind, previous)
      return nil unless @port.progress.completed.include?(10)
      key = args[:key]
      return scene_step(args) if SCENES.key?(key) && %w[dialogue scene ride].include?(kind)
      return battle_step(args) if kind == "battle" && FIGHTS.key?(key)
      if kind == "rank" && key == "rank-four"
        return nil unless reviewed?(args, "galaxy-hall-1f", "Cyllene", "rank-four")
        result = previous&.call(args)
        if result.is_a?(Hash) && result["rank"] == 4 && result["research_points"].is_a?(Integer) &&
           result["research_points"] >= 6000 && confirmed_scene(args, "galaxy-hall-1f", "Cyllene", "award_fourth_star")
          return result
        end
      elsif kind == "noble" && key == "quell"
        return quell_electrode(args, previous)
      end
      nil
    end

    def quell_electrode(args, previous)
      site = electrode_site(args)
      return nil unless site && electrode_ready? && @balms_ready.call(args) == true && electrode_site(args) == site
      result = previous&.call(args)
      # The result is still interpreted by the noble runtime. A replaced
      # arena or lost progress must not release the Zap Plate/report.
      return nil unless result && electrode_site(args) == site && electrode_ready?
      result
    end

    def electrode_site(args)
      battle_site(args, "quell", "moonview-arena", "Electrode", "noble_electrode", "quell-electrode")
    end

    def electrode_ready?
      progress = @port.progress
      progress.completed.include?(10) &&
        %w[melli_second balm:electrode].all? { |fact| progress.fact?(fact) }
    end

    def scene_step(args)
      key = args[:key]
      place, actor, action = SCENES.fetch(key)
      return nil unless reviewed?(args, place, actor, action)
      case key
      when "escort"
        return nil unless @port.progress.fact?("survey_rank:4") && @traverse_verified.call(args, "wayward_cave_escort") == true
      when "quarry"
        return nil unless @port.progress.fact?("melli_first") && @traverse_verified.call(args, "ancient_quarry_walk") == true
      when "climb"
        # Sneasler is recruited here. Actual use comes later at the reviewed
        # cliff, so no climb is required before the ability can be awarded.
        return nil unless @port.progress.fact?("ingo_trial")
      when "prepare-balms"
        return nil unless @port.progress.fact?("melli_second")
      when "report"
        return nil unless @port.progress.fact?("noble_electrode")
      end
      return nil unless confirmed_scene(args, place, actor, action)
      return nil if key == "prepare-balms" && @balms_ready.call(args) != true
      {"confirmed" => true}.freeze
    end

    def battle_step(args)
      key = args[:key].dup.freeze
      place, actor, script, fight_key, party = FIGHTS.fetch(key)
      site = battle_site(args, key, place, actor, script)
      return nil unless site
      fight = args[:fight]
      teams = [party.map { |species, level| {"species" => species, "level" => level} }]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "trainer", "kind", "mission") ==
                        [fight_key, actor, "trainer", MISSION] && fight["teams"] == teams
      if key == "second-melli"
        return nil unless @port.progress.abilities.include?("ride:sneasler") &&
                          @traverse_verified.call(args, "sneasler_moonview_climb_and_return") == true &&
                          battle_site(args, key, place, actor, script) == site
        row = @three_on_one.call(args, fight)
        return nil unless row.is_a?(Hash) && row["format"] == "1v3" && row["battle"] == fight_key &&
                          row["outcome"] == "win" && row["proof"].to_s.match?(SHA) &&
                          @verify_three_on_one.call(args, row) == true &&
                          @port.progress.abilities.include?("ride:sneasler")
      else
        return nil unless @battles.launch_trainer(fight) == :win
      end
      return nil unless battle_site(args, key, place, actor, script) == site &&
                        @port.progress.completed.include?(10)
      {"battle" => script, "outcome" => "win"}.freeze
    end

    def battle_site(args, key, place, actor, script, action = key)
      map, event = args.values_at(:map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :battle_key, :map_id, :event_id]
      identity = [MISSION, key, place, actor, script, map, event]
      return nil unless args.values_at(*keys) == identity
      digest = @port.bind(map)&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA)
      digest = digest.dup.freeze
      return nil unless reviewed?(args, place, actor, action) && args.values_at(*keys) == identity &&
                        @port.bind(map)&.fetch("map_sha256", nil) == digest
      [map, event, digest].freeze
    end

    def confirmed_scene(args, place, actor, action)
      return false unless reviewed?(args, place, actor, action)
      stamp = "hisui:mission:11:#{action}"
      row = @scene.call(action, args, stamp)
      row.is_a?(Hash) && row["stamp"] == stamp && row["action"] == action && row["confirmed"] == true &&
        row["proof"].to_s.match?(SHA) && @verify_scene.call(args, row) == true
    end

    def reviewed?(args, place, actor, action)
      row = @port.bind(args[:map_id])
      row && args[:place] == place && args[:actor] == actor && Array(row["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
