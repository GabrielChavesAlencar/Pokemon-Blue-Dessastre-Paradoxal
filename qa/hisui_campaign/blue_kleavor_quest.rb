# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueKleavorQuest
    MISSION = 7
    SCENES = {
      ["orders", "galaxy-hall-1f"] => ["Cyllene", "kleavor_orders", nil],
      ["learn", "grandtree-arena"] => ["Lian", "learn_kleavor_diet", nil],
      ["report", "fieldlands-camp"] => ["Laventon", "plan_forest_balms", nil],
      ["report", "galaxy-hall-3f"] => ["Kamado", "report_kleavor_cleared", "noble_kleavor"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, live:, reviewed:, run_scene:, verify_scene:, forest_balms_ready:)
      @port, @battles, @live, @reviewed = port, battles, live, reviewed
      @run_scene, @verify_scene, @forest_balms_ready = run_scene, verify_scene, forest_balms_ready
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[dialogue ride battle craft noble].each do |kind|
        routes[kind] = lambda do |args|
          args[:mission] == MISSION ? local(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def local(args, kind, original)
      return nil unless @port.progress.completed.include?(6)
      case kind
      when "dialogue"
        scene = SCENES[[args[:key], args[:place]]]
        return nil unless scene
        actor, action, fact = scene
        return nil if fact && !@port.progress.fact?(fact)
        confirmed_scene(args, args[:place], actor, action) ? {"confirmed" => true}.freeze : nil
      when "ride"
        return nil unless args[:key] == "ride" && @port.progress.fact?("alpha_kricketune")
        # Rewards remain in the existing delivery queue. Do not add a second
        # Celestica Flute or Mind Plate from the dialogue receipt.
        confirmed_scene(args, "heights-camp", "Mai", "wyrdeer_accepts") ? {"confirmed" => true}.freeze : nil
      when "battle"
        irida(args)
      when "craft"
        return nil unless args[:key] == "prepare-balms" && @port.progress.fact?("irida_glaceon") &&
                          confirmed_scene(args, "grandtree-arena", "Lian", "prepare_forest_balms") &&
                          @forest_balms_ready.call(args) == true
        {"crafted" => true}.freeze
      when "noble"
        return nil unless args[:key] == "quell" && args[:battle_key] == "noble_kleavor" &&
                          @port.progress.fact?("balm:kleavor") && @forest_balms_ready.call(args) == true &&
                          reviewed?(args, "grandtree-arena", "Kleavor", "quell_kleavor")
        original&.call(args)
      end
    end

    def irida(args)
      return nil unless args[:key] == "test" && args[:battle_key] == "irida_glaceon" &&
                        @port.progress.abilities.include?("ride:wyrdeer") &&
                        reviewed?(args, "grandtree-arena", "Irida", "irida_test")
      row = args[:fight]
      return nil unless row.is_a?(Hash) &&
                        row.values_at("key", "kind", "trainer", "mission") == ["irida_woods", "trainer", "Irida", 7] &&
                        row["teams"] == [[{"species" => "GLACEON", "level" => 17}]]
      @battles.launch_trainer(row) == :win ? {"outcome" => "win", "battle" => "irida_glaceon"}.freeze : nil
    end

    def confirmed_scene(args, place, actor, action)
      return false unless reviewed?(args, place, actor, action)
      stamp = "hisui:mission:7:#{action}"
      receipt = @run_scene.call(action, args, stamp)
      receipt.is_a?(Hash) && receipt["stamp"] == stamp && receipt["action"] == action &&
        receipt["confirmed"] == true && receipt["proof"].to_s.match?(SHA) &&
        @verify_scene.call(args, receipt) == true
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
