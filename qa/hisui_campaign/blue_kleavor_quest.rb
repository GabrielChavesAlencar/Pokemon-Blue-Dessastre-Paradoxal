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
        return nil unless confirmed_scene(args, args[:place], actor, action)
        return nil if fact && !@port.progress.fact?(fact)
        {"confirmed" => true}.freeze
      when "ride"
        return nil unless args[:key] == "ride" && @port.progress.fact?("alpha_kricketune")
        # Rewards remain in the existing delivery queue. Do not add a second
        # Celestica Flute or Mind Plate from the dialogue receipt.
        return nil unless confirmed_scene(args, "heights-camp", "Mai", "wyrdeer_accepts") &&
                          @port.progress.fact?("alpha_kricketune")
        {"confirmed" => true}.freeze
      when "battle"
        irida(args)
      when "craft"
        return nil unless args[:key] == "prepare-balms" && @port.progress.fact?("irida_glaceon") &&
                          confirmed_scene(args, "grandtree-arena", "Lian", "prepare_forest_balms") {
                            @forest_balms_ready.call(args) == true
                          }
        {"crafted" => true}.freeze
      when "noble"
        return nil unless args[:key] == "quell" && args[:battle_key] == "noble_kleavor" &&
                          @port.progress.fact?("balm:kleavor")
        at_site(args, "grandtree-arena", "Kleavor", "quell_kleavor") do |identity|
          next nil unless @forest_balms_ready.call(args) == true &&
                          site_identity(args, "grandtree-arena", "Kleavor", "quell_kleavor") == identity
          result = original&.call(args)
          result if @port.progress.fact?("balm:kleavor")
        end
      end
    end

    def irida(args)
      return nil unless args[:key] == "test" && args[:battle_key] == "irida_glaceon" &&
                        @port.progress.abilities.include?("ride:wyrdeer")
      row = args[:fight]
      return nil unless row.is_a?(Hash) &&
                        row.values_at("key", "kind", "trainer", "mission") == ["irida_woods", "trainer", "Irida", 7] &&
                        row["teams"] == [[{"species" => "GLACEON", "level" => 17}]]
      at_site(args, "grandtree-arena", "Irida", "irida_test") do
        @battles.launch_trainer(row) == :win ? {"outcome" => "win", "battle" => "irida_glaceon"}.freeze : nil
      end
    end

    def confirmed_scene(args, place, actor, action)
      at_site(args, place, actor, action) do
        stamp = "hisui:mission:7:#{action}"
        receipt = @run_scene.call(action, args, stamp)
        receipt.is_a?(Hash) && receipt["stamp"] == stamp && receipt["action"] == action &&
          receipt["confirmed"] == true && receipt["proof"].to_s.match?(SHA) &&
          @verify_scene.call(args, receipt) == true && (!block_given? || yield)
      end
    end

    # Keep battles, scenes and their confirmation on the same installed map.
    # A native callback can outlive the event that initiated it.
    def at_site(args, place, actor, action)
      identity = site_identity(args, place, actor, action)
      return nil unless identity
      result = yield(identity)
      result if result && site_identity(args, place, actor, action) == identity &&
                @port.progress.completed.include?(6)
    end

    def site_identity(args, place, actor, action)
      mission, step, battle, map_id, event_id = args.values_at(:mission, :key, :battle_key, :map_id, :event_id)
      return nil unless mission == MISSION && step.is_a?(String)
      keys = [:mission, :key, :battle_key, :map_id, :event_id, :place, :actor]
      event = [mission, step.dup.freeze, battle.is_a?(String) ? battle.dup.freeze : battle, map_id, event_id, place, actor]
      map = @port.bind(map_id)
      digest = map && map["map_sha256"]
      return nil unless digest.is_a?(String) && digest.match?(SHA) &&
                        args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place)
      digest = digest.dup.freeze
      return nil unless @live.call(map_id, event_id) == true && @reviewed.call(args, action) == true &&
                        args.values_at(*keys) == event && @port.bind(map_id)&.fetch("map_sha256", nil) == digest
      [*event, digest].freeze
    end
  end
end
