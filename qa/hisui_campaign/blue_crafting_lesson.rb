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
      return nil unless args[:place] == "craftworks" && args[:actor] == actor && @port.progress.completed.include?(2)
      row = @port.bind(args[:map_id])
      return nil unless row && Array(row["places"]).include?("craftworks") && @witness.call(args) == true

      case action
      when "learn_poke_ball_recipe"
        return nil unless deliver_once(args, action) && @recipe_known.call("poke_ball") == true
        {"confirmed" => true}.freeze
      when "craft_first_poke_ball"
        return nil unless @port.progress.fact?("poke_ball_recipe") && @recipe_known.call("poke_ball") == true
        evidence = craft&.call(args)
        return nil unless evidence.is_a?(Hash) && evidence["crafted"] == true &&
                          evidence["bag"] == {"apricorn" => 1, "tumblestone" => 1}
        evidence
      when "receive_hisui_pokedex"
        return nil unless @port.progress.fact?("craft_poke_ball_validated")
        return nil unless deliver_once(args, action) && @pokedex_available.call(REGION) == true
        {"item_received" => true}.freeze
      end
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
