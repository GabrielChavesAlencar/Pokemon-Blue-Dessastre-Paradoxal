# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueEntryTrial
    TRIAL_CATCHES = {
      "catch-bidoof" => ["bidoof", "BIDOOF", "direct"],
      "catch-starly" => ["starly", "STARLY", "stealth"],
      "catch-shinx" => ["shinx", "SHINX", "battle"]
    }.freeze
    SCENES = {
      "report-trial" => ["galaxy-hall-1f", "Cyllene", "grant_uniform_once"],
      "outfit" => ["your-quarters", nil, "wear_survey_outfit"],
      "meet-kamado" => ["galaxy-hall-3f", "Kamado", "confirm_membership"]
    }.freeze
    UNIFORM = %w[survey_uniform survey_sandals].freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, witness:, scene:, confirm_scene:, outfit_owned:, outfit_worn:)
      @port, @witness, @scene, @confirm_scene = port, witness, scene, confirm_scene
      @outfit_owned, @outfit_worn = outfit_owned, outfit_worn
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

    def capture_evidence(args, handler)
      key, species, method = TRIAL_CATCHES.fetch(args[:key])
      return nil unless args[:place] == "aspiration-hill" && args[:battle_key] == key &&
                        witnessed?(args) && handler
      evidence = handler.call(args)
      return nil unless evidence.is_a?(Hash) && evidence["battle"] == key &&
                        evidence["capture_confirmed"] == true &&
                        evidence["species"] == [species] && evidence["mode"] == method
      evidence
    end

    def scene_evidence(args)
      place, actor, action = SCENES.fetch(args[:key])
      return nil unless args[:place] == place && args[:actor] == actor && witnessed?(args)
      if action == "grant_uniform_once"
        return nil unless TRIAL_CATCHES.values.all? { |key, _, _| @port.progress.fact?("caught:#{key}") }
      else
        return nil unless @outfit_owned.call(UNIFORM) == true &&
                          UNIFORM.all? { |key| @port.progress.fact?(key) }
        return nil if action == "confirm_membership" && @outfit_worn.call(UNIFORM) != true
      end
      # The host grants both outfit components atomically using this same key
      # on retry. A cancelled message, partial receipt or failed equip is inert.
      stamp = "hisui:mission:2:#{args[:key]}"
      receipt = @scene.call(action, args, stamp)
      return nil unless receipt.is_a?(Hash) && receipt["action"] == action && receipt["stamp"] == stamp &&
                        receipt["completed"] == true && receipt["proof"].to_s.match?(SHA) &&
                        @confirm_scene.call(args, receipt) == true
      if action == "grant_uniform_once"
        return nil unless @outfit_owned.call(UNIFORM) == true
      elsif action == "wear_survey_outfit"
        return nil unless @outfit_worn.call(UNIFORM) == true
      end
      {"confirmed" => true}.freeze
    end

    def witnessed?(args)
      row = @port.bind(args[:map_id])
      row && Array(row["places"]).include?(args[:place]) && @witness.call(args) == true
    end
  end
end
