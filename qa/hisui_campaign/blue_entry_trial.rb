# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueEntryTrial
    TRIAL_CATCHES = {
      "catch-bidoof" => ["bidoof", "BIDOOF", "direct"],
      "catch-starly" => ["starly", "STARLY", "stealth"],
      "catch-shinx" => ["shinx", "SHINX", "battle"]
    }.freeze
    FIELD_POINTS = {
      "reach-camp" => ["fieldlands-camp", "arrival", nil].freeze,
      "catch-bidoof" => ["aspiration-hill", "direct", "BIDOOF"].freeze,
      "catch-starly" => ["aspiration-hill", "stealth", "STARLY"].freeze,
      "catch-shinx" => ["aspiration-hill", "battle", "SHINX"].freeze
    }.freeze
    SCENES = {
      "report-trial" => ["galaxy-hall-1f", "Cyllene", "grant_uniform_once"],
      "outfit" => ["your-quarters", nil, "wear_survey_outfit"],
      "meet-kamado" => ["galaxy-hall-3f", "Kamado", "confirm_membership"]
    }.freeze
    UNIFORM = %w[survey_uniform survey_sandals].freeze
    SHA = /\A[0-9a-f]{64}\z/

    # Per-step points are supplied by the reviewed QA installation, never by
    # the story catalog. Missing or stale evidence keeps these events inert.
    def initialize(port:, witness:, scene:, confirm_scene:, outfit_owned:, outfit_worn:,
                   field_points: nil, verify_field_point: nil)
      @port, @witness, @scene, @confirm_scene = port, witness, scene, confirm_scene
      @outfit_owned, @outfit_worn = outfit_owned, outfit_worn
      @field_points, @verify_field_point = field_points, verify_field_point
    end

    def story_handlers(fallback)
      routes = fallback.dup
      routes["capture"] = lambda do |args|
        if args[:mission] == 2 && TRIAL_CATCHES.key?(args[:key])
          capture_evidence(args, fallback["capture"])
        else
          fallback["capture"]&.call(args)
        end
      end
      routes["expedition"] = lambda do |args|
        if args[:mission] == 2 && args[:key] == "reach-camp"
          camp_evidence(args, fallback["expedition"])
        else
          fallback["expedition"]&.call(args)
        end
      end
      %w[dialogue scene].each do |kind|
        routes[kind] = lambda do |args|
          if args[:mission] == 2 && SCENES.key?(args[:key])
            scene_evidence(args)
          else
            fallback[kind]&.call(args)
          end
        end
      end
      routes.freeze
    end

    private

    def camp_evidence(args, handler)
      return nil unless handler && @port.progress.fact?("volo-togepi")
      point = field_point(args)
      return nil unless point
      evidence = handler.call(args)
      return nil unless evidence.is_a?(Hash) && evidence["confirmed"] == true &&
                        evidence["expedition"] == "obsidian" && field_point(args) == point
      evidence
    end

    def capture_evidence(args, handler)
      key, species, method = TRIAL_CATCHES.fetch(args[:key])
      return nil unless args[:place] == "aspiration-hill" && args[:battle_key] == key && handler
      point = field_point(args)
      return nil unless point
      evidence = handler.call(args)
      return nil unless evidence.is_a?(Hash) && evidence["battle"] == key &&
                        evidence["capture_confirmed"] == true &&
                        evidence["species"] == [species] && evidence["mode"] == method &&
                        field_point(args) == point
      evidence
    end

    def field_point(args)
      step = args[:key]
      roles = FIELD_POINTS[step]
      return nil unless roles
      place, mode, species = roles
      return nil unless @field_points.is_a?(Hash) && @verify_field_point.respond_to?(:call) &&
                          @field_points.keys.sort == FIELD_POINTS.keys.sort
      slots = @field_points.values.map do |point|
        return nil unless point.is_a?(Hash)
        point.values_at("map_id", "event_id")
      end
      return nil unless slots.uniq.size == FIELD_POINTS.size
      row = @field_points.fetch(step)
      keys = %w[owner mission step place map_id event_id mode species map_sha256 proof].freeze
      fingerprint = snapshot(row.values_at(*keys))
      identity = snapshot(args.values_at(:map_id, :event_id, :key, :place, :battle_key))
      context = @port.bind(args[:map_id])
      return nil unless args[:place] == place && context && context["map_region"] == "obsidian" &&
                          row.values_at("owner", "mission", "step", "place", "map_id", "event_id", "mode", "species") ==
                            [REGION, 2, args[:key], place, args[:map_id], args[:event_id], mode, species] &&
                          row["map_sha256"].to_s.match?(SHA) && row["map_sha256"] == context["map_sha256"] &&
                          row["proof"].to_s.match?(SHA) && witnessed?(args)
      return nil unless @verify_field_point.call(args, row) == true &&
                        @field_points[step].is_a?(Hash) && @field_points[step].values_at(*keys) == fingerprint &&
                        args.values_at(:map_id, :event_id, :key, :place, :battle_key) == identity &&
                        @port.bind(identity.first)&.fetch("map_sha256", nil) == fingerprint[-2]
      [identity, fingerprint].freeze
    end

    def snapshot(values)
      values.map { |value| value.is_a?(String) ? value.dup.freeze : value }.freeze
    end

    def scene_evidence(args)
      route = SCENES[args[:key]]
      return nil unless route
      place, actor, action = route
      site = scene_site(args, place, actor)
      return nil unless site
      if action == "grant_uniform_once"
        return nil unless TRIAL_CATCHES.values.all? { |key, _, _| @port.progress.fact?("caught:#{key}") }
      else
        return nil unless @outfit_owned.call(UNIFORM) == true &&
                          UNIFORM.all? { |key| @port.progress.fact?(key) }
        return nil if action == "confirm_membership" && @outfit_worn.call(UNIFORM) != true
      end
      # The host grants both outfit components atomically using this same key
      # on retry. A cancelled message, partial receipt or failed equip is inert.
      return nil unless scene_site(args, place, actor) == site
      stamp = "hisui:mission:2:#{site[2]}"
      receipt = @scene.call(action, args, stamp)
      return nil unless receipt.is_a?(Hash) && receipt["action"] == action && receipt["stamp"] == stamp &&
                        receipt["completed"] == true && receipt["proof"].to_s.match?(SHA) &&
                        @confirm_scene.call(args, receipt) == true
      if action == "grant_uniform_once"
        return nil unless @outfit_owned.call(UNIFORM) == true
      else
        return nil unless @outfit_owned.call(UNIFORM) == true && @outfit_worn.call(UNIFORM) == true
      end
      return nil unless scene_site(args, place, actor) == site
      {"confirmed" => true}.freeze
    end

    def scene_site(args, place, actor)
      keys = [:map_id, :event_id, :key, :place, :actor, :mission].freeze
      map, event, step = args.values_at(:map_id, :event_id, :key)
      return nil unless map.is_a?(Integer) && event.is_a?(Integer) && event.positive? &&
                        SCENES.key?(step) && args[:mission] == 2 &&
                        args[:place] == place && args[:actor] == actor
      digest = @port.bind(map)&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA)
      site = snapshot(args.values_at(*keys) + [digest])
      return nil unless witnessed?(args) && args.values_at(*keys) == site.first(keys.length) &&
                        @port.bind(map)&.fetch("map_sha256", nil) == site.last
      site
    end

    def witnessed?(args)
      row = @port.bind(args[:map_id])
      row && Array(row["places"]).include?(args[:place]) && @witness.call(args) == true
    end
  end
end
