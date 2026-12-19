# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # Three native events of Mission 3. A line of dialogue alone cannot issue
  # the recipe, fabricate a Poké Ball, or unlock the regional Pokédex.
  class BlueCraftingLesson
    PLAN = {
      "craftworks" => ["dialogue", "Rei/Akari", "learn_poke_ball_recipe"],
      "craft" => ["craft", "Rei/Akari", "craft_first_poke_ball"],
      "dex" => ["item", "Laventon", "receive_hisui_pokedex"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, witness:, deliver:, verify_delivery:, recipe_known:, pokedex_available:)
      @port, @witness, @deliver, @verify_delivery = port, witness, deliver, verify_delivery
      @recipe_known, @pokedex_available = recipe_known, pokedex_available
      @lesson_busy = false
    end

    def story_handlers(fallback)
      routes = fallback.dup
      PLAN.each do |step, (kind, actor, action)|
        routes[kind] = lambda do |args|
          if args[:mission] == 3 && args[:key] == step
            perform(args, actor, action, fallback[kind])
          else
            fallback[kind]&.call(args)
          end
        end
      end
      routes.freeze
    end

    private

    def perform(args, actor, action, craft)
      return nil if @lesson_busy
      @lesson_busy = true
      begin
        site = lesson_site(args, actor)
        return nil unless site
        case action
        when "learn_poke_ball_recipe"
          return nil unless deliver_once(args, action) && @recipe_known.call("poke_ball") == true &&
                            lesson_site(args, actor) == site
          {"confirmed" => true}.freeze
        when "craft_first_poke_ball"
          return nil unless @port.progress.fact?("poke_ball_recipe") && @recipe_known.call("poke_ball") == true &&
                            lesson_site(args, actor) == site
          evidence = craft&.call(args)
          return nil unless evidence.is_a?(Hash) && evidence["crafted"] == true &&
                            evidence["bag"] == {"apricorn" => 1, "tumblestone" => 1} &&
                            lesson_site(args, actor) == site
          evidence
        when "receive_hisui_pokedex"
          return nil unless @port.progress.fact?("craft_poke_ball_validated")
          return nil unless deliver_once(args, action) && @pokedex_available.call(REGION) == true &&
                            lesson_site(args, actor) == site
          {"item_received" => true}.freeze
        end
      ensure
        @lesson_busy = false
      end
    end

    # The native recipe, crafting and Pokédex screens may yield. Do not close
    # the story step after a transfer, event replacement or revision change.
    # A completed native transaction remains recoverable from its receipt.
    def lesson_site(args, actor)
      map, event, place, name, mission, step = args.values_at(:map_id, :event_id, :place, :actor, :mission, :key)
      return nil unless place == "craftworks" && name == actor && mission == 3 && PLAN.key?(step) &&
                        @port.progress.completed.include?(2)
      row = @port.bind(map)
      digest = row&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA) && Array(row["places"]).include?(place)
      identity = [map, event, place.dup.freeze, name.dup.freeze, mission, step.dup.freeze, digest.dup.freeze].freeze
      return nil unless @witness.call(args) == true &&
                        args.values_at(:map_id, :event_id, :place, :actor, :mission, :key) == identity.first(6) &&
                        @port.bind(map)&.fetch("map_sha256", nil) == identity.last
      identity
    end

    def deliver_once(args, action)
      # Native adapters must keep the same durable receipt on a replay. No
      # logical flag substitutes for actual recipe registration or Pokédex access.
      stamp = "hisui:mission:3:#{args[:key]}"
      receipt = @deliver.call(action, args, stamp)
      receipt.is_a?(Hash) && receipt["stamp"] == stamp && receipt["action"] == action &&
        %w[applied already_applied].include?(receipt["status"]) && receipt["proof"].to_s.match?(SHA) &&
        @verify_delivery.call(args, receipt) == true
    end
  end
end
