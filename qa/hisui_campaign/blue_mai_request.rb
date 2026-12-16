# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueMaiRequest
    TRAINERS = {
      "training" => ["training-grounds", "Rei/Akari", "rei_akari_pikachu", "rival_training", "Rei ou Akari", "PIKACHU", 9],
      "mai-test" => ["deertrack-path", "Mai", "mai_munchlax", "mai_request", "Mai", "MUNCHLAX", 10]
    }.freeze

    def initialize(port:, battles:, live:, reviewed:, play_scene:)
      @port, @battles, @live, @reviewed, @play_scene = port, battles, live, reviewed, play_scene
    end

    def story_handlers(fallback)
      fallback.merge(
        "battle" => lambda do |args|
          if args[:mission] == 5 && TRAINERS.key?(args[:key])
            trainer_evidence(args)
          else
            fallback["battle"]&.call(args)
          end
        end,
        "battle-or-capture" => lambda do |args|
          if args[:mission] == 5 && args[:key] == "alpha"
            args[:battle_key] == "alpha_kricketune" && @port.progress.fact?("mai_munchlax") &&
              reviewed?(args, "deertrack-heights", "Mai", "alpha") ? fallback["battle-or-capture"]&.call(args) : nil
          else
            fallback["battle-or-capture"]&.call(args)
          end
        end,
        "scene" => lambda do |args|
          if args[:mission] == 5 && args[:key] == "wyrdeer-appears"
            @port.progress.fact?("alpha_kricketune") ?
              scene_evidence(args, "deertrack-heights", "Wyrdeer", "wyrdeer-appears") : nil
          else
            fallback["scene"]&.call(args)
          end
        end,
        "dialogue" => lambda do |args|
          if args[:mission] == 6 && args[:key] == "briefing"
            @port.progress.completed.include?(5) ?
              scene_evidence(args, "galaxy-hall-3f", "Kamado", "kamado-summons") : nil
          else
            fallback["dialogue"]&.call(args)
          end
        end
      ).freeze
    end

    private

    def trainer_evidence(args)
      place, actor, script_key, native_key, name, species, level = TRAINERS.fetch(args[:key])
      # The regional trainer binding resolves which rival to instantiate based
      # on the player, rather than showing the composite label as a name.
      return nil unless @port.progress.fact?("survey_rank:1") &&
                        (args[:key] != "mai-test" || @port.progress.fact?("rei_akari_pikachu")) &&
                        args[:battle_key] == script_key && reviewed?(args, place, actor, args[:key])
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) &&
                        fight.values_at("key", "kind", "trainer", "mission") == [native_key, "trainer", name, 5] &&
                        fight["teams"] == [[{"species" => species, "level" => level}]]
      @battles.launch_trainer(fight) == :win ? {"outcome" => "win", "battle" => script_key}.freeze : nil
    end

    def scene_evidence(args, place, actor, scene)
      return nil unless reviewed?(args, place, actor, scene)
      @play_scene.call(scene, args) == true ? {"confirmed" => true}.freeze : nil
    end

    def reviewed?(args, place, actor, action)
      context = @port.bind(args[:map_id])
      context && Array(context["places"]).include?(place) && args[:place] == place && args[:actor] == actor &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
