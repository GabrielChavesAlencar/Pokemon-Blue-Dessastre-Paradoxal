# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueArezuQuest
    MISSION = 8
    SCENES = {
      "briefing" => ["galaxy-hall-3f", "Kamado", "crimson_orders", nil],
      "meet-calaba" => ["solaceon-ruins", "Calaba", "inspect_wall", "survey_rank:2"],
      "report" => ["galaxy-hall-3f", "Kamado", "ursaluna_report", "ursaluna"],
      "prepare-balms" => ["brava-arena", "Arezu", "prepare_lilligant_balms", "arezu_found"],
      "report-end" => ["galaxy-hall-3f", "Kamado", "lilligant_report", "noble_lilligant"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, inventory:, live:, reviewed:, scene:, verify_scene:,
                   duel:, verify_duel:, scent_verified:, balms_ready:,
                   scent_trail: nil, verify_scent_step: nil, player_pose: nil)
      @port, @battles, @inventory, @live, @reviewed = port, battles, inventory, live, reviewed
      @scene, @verify_scene, @duel, @verify_duel = scene, verify_scene, duel, verify_duel
      @scent_verified, @balms_ready = scent_verified, balms_ready
      @scent_trail, @verify_scent_step, @player_pose = scent_trail, verify_scent_step, player_pose
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[dialogue rank battle item ride scene noble].each do |kind|
        routes[kind] = lambda do |args|
          args[:mission] == MISSION ? local(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def local(args, kind, existing)
      return nil unless @port.progress.completed.include?(7)
      if SCENES.key?(args[:key]) && %w[dialogue scene].include?(kind)
        place, actor, action, fact = SCENES.fetch(args[:key])
        step = args[:key].dup.freeze
        site = event_site(args, step, place, actor, action)
        return nil unless site
        return nil if fact && !@port.progress.fact?(fact)
        return nil unless confirmed_scene(args, place, actor, action)
        return nil if action == "prepare_lilligant_balms" && @balms_ready.call(args) != true
        return nil unless event_site(args, step, place, actor, action) == site && @port.progress.completed.include?(7)
        return nil if fact && !@port.progress.fact?(fact)
        return {"confirmed" => true}.freeze
      end
      case [kind, args[:key]]
      when ["rank", "rank-two"]
        return nil unless reviewed?(args, "galaxy-hall-1f", "Cyllene", "rank-two")
        result = existing&.call(args)
        return nil unless result.is_a?(Hash) && result["rank"] == 2 &&
                          result["research_points"].is_a?(Integer) && result["research_points"] >= 1800
        confirmed_scene(args, "galaxy-hall-1f", "Cyllene", "award_second_star") ? result : nil
      when ["battle", "recover-fragment"]
        coin(args)
      when ["item", "restore-wall"]
        restore_wall(args)
      when ["battle", "calm-ursaluna"]
        calm_ursaluna(args)
      when ["ride", "find-arezu"]
        site = arezu_site(args)
        return nil unless site && @port.progress.abilities.include?("ride:ursaluna") &&
                          reached_arezu_by_scent?(args) && arezu_site(args) == site
        return nil unless confirmed_scene(args, "crimson-mirelands", "Arezu", "find-arezu") &&
                          arezu_site(args) == site && @port.progress.abilities.include?("ride:ursaluna")
        {"confirmed" => true}.freeze
      when ["noble", "quell"]
        site = lilligant_site(args)
        return nil unless site && lilligant_ready? && @balms_ready.call(args) == true && lilligant_site(args) == site
        result = existing&.call(args)
        return nil unless result && lilligant_site(args) == site && lilligant_ready?
        result
      end
    end

    def arezu_site(args)
      event_site(args, "find-arezu", "crimson-mirelands", "Arezu", "find-arezu")
    end

    def lilligant_site(args)
      event_site(args, "quell", "brava-arena", "Lilligant", "quell-lilligant", "noble_lilligant")
    end

    def lilligant_ready?
      progress = @port.progress
      progress.completed.include?(7) && %w[arezu_found balm:lilligant].all? { |flag| progress.fact?(flag) }
    end

    # The host supplies the verified trace from the active Ursaluna search,
    # not a path inferred from the art. Its verifier checks native movement,
    # mount, passability and observation against the reviewed course.
    def reached_arezu_by_scent?(args)
      return false unless [@scent_trail, @verify_scent_step, @player_pose].all? { |source| source.respond_to?(:call) }
      map_id = args[:map_id]
      map = @port.bind(map_id)
      return false unless map && map["map_region"] == "crimson" && map["map_sha256"].to_s.match?(SHA)
      map_sha = map["map_sha256"].dup.freeze
      record = @scent_trail.call(args)
      return false unless record.is_a?(Hash) &&
                          record.values_at("map_id", "event_id", "map_sha256", "ride", "discoverable") ==
                            [map_id, args[:event_id], map_sha, "ursaluna", "arezu"] &&
                          record["proof"].to_s.match?(SHA)
      steps = record["steps"]
      return false unless steps.is_a?(Array) && steps.size.between?(2, 4096)
      previous = last_pose = last_tick = nil
      used_proofs = {}
      # Keep the measured poses separate from the native step records being
      # reviewed so callbacks cannot alter the continuity check retroactively.
      steps.dup.each_with_index do |step, index|
        return false unless step.is_a?(Hash) && step["proof"].is_a?(String) && step["proof"].match?(SHA)
        proof = step["proof"].dup.freeze
        return false if used_proofs[proof]
        used_proofs[proof] = true
        pose, tick = step.values_at("pose", "tick")
        return false unless pose.is_a?(Array) && pose.length == 4 && pose[0] == map_id &&
                            pose[1, 2].all? { |n| n.is_a?(Integer) && n >= 0 } &&
                            [2, 4, 6, 8].include?(pose[3]) && tick.is_a?(Integer) && tick >= 0
        pose = pose.dup.freeze
        if last_pose
          px, py = last_pose.values_at(1, 2)
          return false unless tick > last_tick && (pose[1] - px).abs + (pose[2] - py).abs == 1
        end
        return false unless @verify_scent_step.call(args, record, step, previous, index) == true
        previous = step
        last_pose, last_tick = pose, tick
      end
      @player_pose.call == last_pose && @scent_verified.call(args) == true &&
        @player_pose.call == last_pose && @port.bind(map_id)&.fetch("map_sha256", nil) == map_sha
    end

    def coin(args)
      site = coin_site(args)
      return nil unless site && @port.progress.fact?("survey_rank:2")
      fight = args[:fight]
      return nil unless roster?(fight, "coin_ruins", "trainer", "Coin", "TOXICROAK", 23)
      return nil unless @battles.launch_trainer(fight) == :win
      return nil unless coin_site(args) == site && @port.progress.completed.include?(7) &&
                        @port.progress.fact?("survey_rank:2")
      {"battle" => "coin_toxicroak", "outcome" => "win"}.freeze
    end

    def coin_site(args)
      event_site(args, "recover-fragment", "crimson-bandit-camp", "Coin", "recover-fragment", "coin_toxicroak")
    end

    def restore_wall(args)
      site = event_site(args, "restore-wall", "solaceon-ruins", "Calaba", "restore-wall")
      return nil unless site && @port.progress.fact?("wall_fragment")
      result = @inventory.return_wall_fragment(args)
      return nil unless %i[applied already_applied].include?(result) &&
                        event_site(args, "restore-wall", "solaceon-ruins", "Calaba", "restore-wall") == site &&
                        confirmed_scene(args, "solaceon-ruins", "Calaba", "restore-wall") &&
                        event_site(args, "restore-wall", "solaceon-ruins", "Calaba", "restore-wall") == site
      {"item_received" => true}.freeze
    end

    def calm_ursaluna(args)
      site = event_site(args, "calm-ursaluna", "sludge-mound", "Ursaluna", "calm-ursaluna", "ursaluna")
      return nil unless site && roster?(args[:fight], "ursaluna_warden", "wild_story", "Ursaluna", "URSALUNA", 26)
      species = @battles.species_for("URSALUNA")
      return nil unless species &&
                        event_site(args, "calm-ursaluna", "sludge-mound", "Ursaluna", "calm-ursaluna", "ursaluna") == site
      result = @duel.call(args, species, 26, capture_allowed: false)
      return nil unless result.is_a?(Hash) && result["policy"] == "no_capture" &&
                        result["outcome"] == "win" && result["species"] == "URSALUNA" &&
                        result["proof"].to_s.match?(SHA) && @verify_duel.call(args, result) == true &&
                        event_site(args, "calm-ursaluna", "sludge-mound", "Ursaluna", "calm-ursaluna", "ursaluna") == site &&
                        @port.progress.completed.include?(7)
      {"battle" => "ursaluna", "outcome" => "win"}.freeze
    end

    def event_site(args, key, place, actor, action, battle = nil)
      map, event = args.values_at(:map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :map_id, :event_id]
      identity = [MISSION, key, place, actor, map, event]
      if battle
        keys.push(:battle_key)
        identity.push(battle)
      end
      return nil unless args.values_at(*keys) == identity
      digest = @port.bind(map)&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA)
      digest = digest.dup.freeze
      return nil unless reviewed?(args, place, actor, action) && args.values_at(*keys) == identity &&
                        @port.bind(map)&.fetch("map_sha256", nil) == digest
      [map, event, digest].freeze
    end

    def roster?(row, key, kind, name, species, level)
      row.is_a?(Hash) && row.values_at("key", "kind", "trainer", "mission") == [key, kind, name, MISSION] &&
        row["teams"] == [[{"species" => species, "level" => level}]]
    end

    def confirmed_scene(args, place, actor, action)
      return false unless reviewed?(args, place, actor, action)
      tag = "hisui:mission:8:#{action}"
      result = @scene.call(action, args, tag)
      result.is_a?(Hash) && result["action"] == action && result["stamp"] == tag && result["confirmed"] == true &&
        result["proof"].to_s.match?(SHA) && @verify_scene.call(args, result) == true
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
