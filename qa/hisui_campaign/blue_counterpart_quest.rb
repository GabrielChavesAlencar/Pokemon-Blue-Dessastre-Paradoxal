# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueCounterpartQuest
    MISSION = 18
    ORE_TEAM = [[{"species" => "RHYDON", "level" => 61}, {"species" => "GENGAR", "level" => 62}]].freeze
    ORIGINS = {
      "diamond" => ["DIALGA", "palkia_origin_adaman", "PALKIA_ORIGIN", "ADAMAN"],
      "pearl" => ["PALKIA", "dialga_origin_irida", "DIALGA_ORIGIN", "IRIDA"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, climax:, live:, reviewed:, read_ore_win:, persist_ore_win:,
                   verify_ore_win:, gather_ore:, verify_gathering:, first_legend_in_party:)
      @port, @battles, @climax, @live, @reviewed = port, battles, climax, live, reviewed
      @read_ore_win, @persist_ore_win, @verify_ore_win = read_ore_win, persist_ore_win, verify_ore_win
      @gather_ore, @verify_gathering, @first_legend_in_party = gather_ore, verify_gathering, first_legend_in_party
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[battle craft origin-noble].each do |kind|
        routes[kind] = lambda do |args|
          args[:mission] == MISSION ? play(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def play(args, kind, previous)
      return nil unless @port.progress.completed.include?(17) && @port.progress.fact?("red_chain_broken")
      assignment = ORIGINS[@port.progress.clan]
      return nil unless assignment && @port.progress.fact?("caught:#{assignment.first.downcase}")
      case [kind, args[:key]]
      when ["battle", "ore"]
        ore(args)
      when ["craft", "laventon"]
        return nil unless @port.progress.fact?("origin_ore") && reviewed?(args, "galaxy-hall-1f", "Laventon", "craft_origin_ball")
        previous&.call(args)
      when ["origin-noble", "counterpart"]
        counterpart(args, assignment)
      end
    end

    def ore(args)
      site = ore_site(args)
      return nil unless site
      row = args[:fight]
      return nil unless row.is_a?(Hash) && row.values_at("key", "trainer", "kind", "mission") ==
                        ["charm_grotto", "Charm", "trainer", MISSION] && row["teams"] == ORE_TEAM
      stamp = "hisui:mission:18:charm_grotto"
      win = @read_ore_win.call(args, stamp)
      unless win
        return nil unless ore_site(args) == site && args[:fight] == row
        return nil unless @battles.launch_trainer(row) == :win
        # Retain the valid victory if the gathering menu cannot open yet,
        # but don't attach it to different event arguments after a callback.
        return nil unless args.values_at(:map_id, :event_id) == site.first(2)
        win = @persist_ore_win.call(args, stamp, "charm_grotto")
      end
      return nil unless win.is_a?(Hash) && win["stamp"] == stamp && win["battle"] == "charm_grotto" &&
                        win["outcome"] == "win" && win["proof"].to_s.match?(SHA) && @verify_ore_win.call(args, win) == true
      # This is proof that Lian's gathering scene completed. The existing
      # reward queue, not the scene itself, is responsible for the bag write.
      return nil unless ore_site(args) == site
      pickup = @gather_ore.call(args, "hisui:mission:18:origin_ore")
      return nil unless pickup.is_a?(Hash) && pickup["item"] == "origin_ore" && pickup["gathered"] == true &&
                        pickup["proof"].to_s.match?(SHA) && @verify_gathering.call(args, pickup) == true
      return nil unless ore_site(args) == site
      {"battle" => "charm_trial", "outcome" => "win"}.freeze
    end

    def ore_site(args)
      map_id, event_id = args.values_at(:map_id, :event_id)
      identity = [MISSION, "ore", "charm_trial", "primeval-grotto", "Charm", map_id, event_id]
      keys = [:mission, :key, :battle_key, :place, :actor, :map_id, :event_id]
      return nil unless args.values_at(*keys) == identity
      row = @port.bind(map_id)
      sha = row && row["map_sha256"]
      return nil unless sha.is_a?(String) && sha.match?(SHA)
      sha = sha.dup.freeze
      return nil unless reviewed?(args, "primeval-grotto", "Charm", "charm_ore") &&
                        args.values_at(*keys) == identity && @port.bind(map_id)&.fetch("map_sha256", nil) == sha
      [map_id, event_id, sha].freeze
    end

    def counterpart(args, assignment)
      first, native, origin, branch = assignment
      return nil unless args[:battle_key] == "counterpart_origin" && @port.progress.fact?("origin_ball") &&
                        reviewed?(args, "temple-of-sinnoh", nil, "origin_noble")
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "kind", "branch", "mission") ==
                        [native, "legendary_boss", branch, MISSION] &&
                        fight["teams"] == [[{"species" => origin, "level" => 65}]]
      # The host must compare with the original capture's personal ID, not
      # simply find a matching species in a box. Credits can resume later.
      party_ready = @first_legend_in_party.call(args, first) == true
      @climax.counterpart(args, allow_new: party_ready)
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
