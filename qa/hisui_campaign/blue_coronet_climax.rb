# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueCoronetClimax
    MISSION = 17
    TRAINERS = {
      "beni" => ["stone-portal", "Beni", "beni_trial", "beni_final",
                 [["MISMAGIUS", 59], ["SNEASLER", 59], ["GARDEVOIR", 60], ["GALLADE", 60]]],
      "kamado" => ["temple-of-sinnoh", "Kamado", "kamado_trial", "kamado_temple",
                   [["BRAVIARY_HISUI", 61], ["GOLEM", 61], ["CLEFABLE", 61], ["SNORLAX", 62]]]
    }.freeze
    BRANCHES = {
      "diamond" => ["dialga_adaman", "ADAMAN", "DIALGA"],
      "pearl" => ["palkia_irida", "IRIDA", "PALKIA"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, inventory:, live:, reviewed:, recite_chain_scene:, verify_chain_scene:)
      @port, @battles, @inventory, @live, @reviewed = port, battles, inventory, live, reviewed
      @recite_chain_scene, @verify_chain_scene = recite_chain_scene, verify_chain_scene
    end

    def story_handlers(fallback)
      fallback.merge(
        "battle" => lambda do |args|
          if args[:mission] == MISSION && TRAINERS.key?(args[:key])
            battle_step(args)
          else
            fallback["battle"]&.call(args)
          end
        end,
        "capture" => lambda do |args|
          if args[:mission] == MISSION && args[:key] == "first"
            catch_first(args, fallback["capture"])
          else
            fallback["capture"]&.call(args)
          end
        end
      ).freeze
    end

    private

    def story_ready?
      [14, 15, 16].all? { |id| @port.progress.completed.include?(id) } &&
        @port.progress.fact?("jubilife_readmitted") && @port.progress.fact?("red_chain") &&
        BRANCHES.key?(@port.progress.clan)
    end

    def battle_step(args)
      return nil unless story_ready? && @inventory.has_all_story_items?(["red_chain"])
      step = args[:key].dup.freeze
      place, actor, logical, native, team = TRAINERS.fetch(step)
      return nil if step == "kamado" && !@port.progress.fact?("beni_trial")
      return nil unless args[:battle_key] == logical
      site = trainer_site(args, step, place, actor, logical)
      return nil unless site
      clan = @port.progress.clan.to_s.dup.freeze
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "trainer", "kind", "mission") ==
                        [native, actor, "trainer", MISSION] &&
                        fight["teams"] == [team.map { |species, level| {"species" => species, "level" => level} }]
      return nil unless @battles.launch_trainer(fight) == :win
      # Winning a native battle must not unlock passage in a reloaded save
      # or an event instance other than the one that started the battle.
      return nil unless trainer_site(args, step, place, actor, logical) == site &&
                        story_ready? && @port.progress.clan.to_s == clan
      return nil if step == "kamado" && !@port.progress.fact?("beni_trial")
      {"battle" => logical, "outcome" => "win"}.freeze
    end

    def trainer_site(args, step, place, actor, logical)
      map_id, event_id = args.values_at(:map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :battle_key, :map_id, :event_id]
      identity = [MISSION, step, place, actor, logical, map_id, event_id]
      return nil unless args.values_at(*keys) == identity
      digest = @port.bind(map_id)&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA)
      digest = digest.dup.freeze
      return nil unless reviewed?(args, place, actor, step) && args.values_at(*keys) == identity &&
                        @port.bind(map_id)&.fetch("map_sha256", nil) == digest
      [map_id, event_id, digest].freeze
    end

    def catch_first(args, previous)
      return nil unless previous && story_ready? && @port.progress.fact?("kamado_trial") &&
                        args[:battle_key] == "first_legend" &&
                        reviewed?(args, "temple-of-sinnoh", nil, "first_legend")
      clan = @port.progress.clan
      map_sha = @port.bind(args[:map_id])&.fetch("map_sha256", nil)
      return nil unless map_sha.is_a?(String) && map_sha.match?(SHA)
      map_sha = map_sha.dup.freeze
      native, ally, species = BRANCHES.fetch(clan)
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) &&
                        fight.values_at("key", "kind", "branch", "mission") == [native, "legendary", ally, MISSION] &&
                        fight["teams"] == [[{"species" => species, "level" => 65}]] && @battles.species_for(species)
      # Same durable debit on every retry. A lost, fled or interrupted capture
      # reuses the first summoning; it never charges another Red Chain.
      return nil unless summoning_current?(args, map_sha, clan)
      used = @inventory.use_red_chain_once(args)
      return nil unless %i[applied already_applied].include?(used) &&
                        summoning_current?(args, map_sha, clan)
      stamp = "hisui:mission:17:chain_break"
      scene = @recite_chain_scene.call(args, species, stamp)
      return nil unless scene.is_a?(Hash) && scene["stamp"] == stamp && scene["species"] == species &&
                        scene["chain_broken"] == true && scene["proof"].to_s.match?(SHA) &&
                        @verify_chain_scene.call(args, scene) == true &&
                        summoning_current?(args, map_sha, clan)
      result = previous.call(args)
      return nil unless result.is_a?(Hash) && result["battle"] == "first_legend" &&
                        result["capture_confirmed"] == true && result["species"] == [species]
      result
    end

    def summoning_current?(args, map_sha, clan)
      reviewed?(args, "temple-of-sinnoh", nil, "first_legend") &&
        @port.bind(args[:map_id])&.fetch("map_sha256", nil) == map_sha &&
        @port.progress.clan == clan
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
