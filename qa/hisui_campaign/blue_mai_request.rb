# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueMaiRequest
    TRAINERS = {
      "training" => ["training-grounds", "Rei/Akari", "rei_akari_pikachu", "rival_training", "Rei ou Akari", "PIKACHU", 9],
      "mai-test" => ["deertrack-path", "Mai", "mai_munchlax", "mai_request", "Mai", "MUNCHLAX", 10]
    }.freeze

    SITE_REGIONS = {
      "training" => "jubilife", "mai-test" => "obsidian", "alpha" => "obsidian",
      "wyrdeer-appears" => "obsidian", "kamado-summons" => "jubilife"
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    # The same QA placement contract covers trainers and scenes; a reviewed
    # NPC on a different candidate or region cannot stand in for this event.
    def initialize(port:, battles:, live:, reviewed:, play_scene:, sites: nil)
      @port, @battles, @live, @reviewed, @play_scene = port, battles, live, reviewed, play_scene
      @sites = sites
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
      return false unless context && context["map_region"] == SITE_REGIONS.fetch(action) &&
                          Array(context["places"]).include?(place) &&
                          args[:place] == place && args[:actor] == actor
      return false unless @sites.is_a?(Hash) && (@sites.keys - SITE_REGIONS.keys).empty?
      slots = @sites.values.map do |row|
        return false unless row.is_a?(Hash)
        row.values_at("map_id", "event_id")
      end
      return false unless slots.uniq.size == slots.size
      row = @sites[action]
      return false unless row && row.values_at("owner", "mission", "step", "place", "actor", "map_id", "event_id") ==
        [REGION, args[:mission], args[:key], place, actor, args[:map_id], args[:event_id]]
      return false unless row["map_sha256"].to_s.match?(SHA) && row["map_sha256"] == context["map_sha256"] &&
                          row["proof"].to_s.match?(SHA)
      @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
