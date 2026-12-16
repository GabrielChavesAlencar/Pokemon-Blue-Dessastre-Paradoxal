# frozen_string_literal: true
require_relative "blue_opening_input"

module Hisui
  class BlueOpeningBatch
    # 15 logical rows become 13 placements. The two multi-action NPCs
    # are authored exactly once in their physical location.
    LAYOUT = {
      "intro_wake" => [%w[intro_wake], "wake", "start_receipt"],
      "laventon_beach" => [%w[laventon_beach], "meet_laventon", "npc_confirm"],
      "arc_phone" => [%w[arc_phone], "recover_arc_phone", "npc_confirm"],
      "practice_intro" => [%w[practice_intro practice_refill], "practice_laventon", "npc_confirm"],
      "practice_rowlet" => [%w[practice_rowlet], "practice_target", "native_throw"],
      "practice_cyndaquil" => [%w[practice_cyndaquil], "practice_target", "native_throw"],
      "practice_oshawott" => [%w[practice_oshawott], "practice_target", "native_throw"],
      "jubilife_gate" => [%w[jubilife_gate], "enter_jubilife", "local_touch"],
      "wallflower" => [%w[wallflower], "visit_wallflower", "npc_confirm"],
      "quarters_enter" => [%w[quarters_enter], "enter_quarters", "arrival_receipt"],
      "quarters_rest" => [%w[quarters_rest], "rest", "npc_confirm"],
      "cyllene_report" => [%w[cyllene_report], "report_to_cyllene", "npc_confirm"],
      "laventon_choices" => [%w[laventon_choices starter_pick], "hall_laventon", "npc_confirm"]
    }.freeze
    MAPS = {
      "jubi" => "hisui:jubilife_coast_village", "I01" => "hisui:your_quarters",
      "I02" => "hisui:galaxy_hall_1f"
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, layout:, verify_map:, verify_placement:, graphic_for:)
      @port, @layout, @verify_map, @verify_placement, @graphic_for =
        port, layout, verify_map, verify_placement, graphic_for
    end

    # The caller supplies reviewed native receipts and map objects under the
    # same base. This method never writes files or mutates the supplied maps.
    def compose(base_digest:, maps:, placements:)
      return nil unless base_digest.to_s.match?(SHA) && maps.is_a?(Hash) && maps.keys.sort == MAPS.keys.sort &&
                        placements.is_a?(Hash) && placements.keys.sort == LAYOUT.keys.sort
      return nil unless @layout["schema"] == "hisui-opening-event-layout-v1" && @layout["activation"] == false
      authored = @layout.fetch("events")
      by_key = authored.to_h { |row| [row.fetch("key"), row] }
      return nil unless authored.length == by_key.length &&
                        by_key.keys.sort == LAYOUT.values.flat_map(&:first).sort
      checked = {}
      maps.each do |asset, input|
        return nil unless input.is_a?(Hash) && input["base_digest"] == base_digest &&
                          input["digest"].to_s.match?(SHA) && input["stable_key"] == MAPS.fetch(asset)
        id, map = input.values_at("map_id", "map")
        return nil unless @port.bind(id) && map && map.events.is_a?(Hash) &&
                          @verify_map.call(asset, id, input["digest"], base_digest, map) == true
        return nil if checked.key?(id)
        checked[id] = {asset: asset, map: map, previous: map.events.dup, special: []}
      end

      binding = {}
      LAYOUT.each do |key, (logical, action, trigger)|
        design = by_key.fetch(logical.first)
        receipt = placements[key]
        return nil unless receipt.is_a?(Hash) && receipt["base_digest"] == base_digest &&
                          receipt["proof"].to_s.match?(SHA) && receipt["place"] == design["place"]
        id, event_id, x, y = receipt.values_at("map_id", "event_id", "x", "y")
        host = checked[id]
        return nil unless host && host[:asset] == design["asset"] &&
                          Array(@port.bind(id)["places"]).include?(design["place"])
        map = host.fetch(:map)
        return nil unless event_id.is_a?(Integer) && event_id.positive? &&
                          x.is_a?(Integer) && x.between?(0, map.width - 1) &&
                          y.is_a?(Integer) && y.between?(0, map.height - 1) &&
                          @verify_placement.call(map, receipt, trigger) == true
        return nil if binding.key?([id, event_id]) || host[:previous].key?(event_id) ||
                      host[:previous].values.any? { |event| event.x == x && event.y == y } ||
                      host[:special].include?([x, y])
        row = receipt.merge("owner" => REGION, "source" => "reviewed_hisui_opening", "action" => action,
                            "trigger_kind" => trigger, "logical_keys" => logical.dup.freeze)
        row["species"] = design["species"] if design["species"]
        row["species_choices"] = by_key.fetch("starter_pick").fetch("options").dup.freeze if action == "hall_laventon"
        if BlueOpeningEvent::TRIGGERS.key?(trigger)
          event = BlueOpeningEvent.detached(row, physical_check: ->(*_) { true })
          if design["actor"]
            art = @graphic_for.call(design["actor"])
            direction = receipt["facing"]
            return nil unless art.is_a?(String) && !art.empty? && [2, 4, 6, 8].include?(direction)
            event.pages.first.graphic.character_name = art
            event.pages.first.graphic.direction = direction
          end
          host[:previous][event_id] = event
        else
          host[:special] << [x, y]
        end
        binding[[id, event_id].freeze] = row.freeze
      end
      {events_by_map: checked.transform_values { |entry| entry[:previous].freeze }.freeze,
       bindings: binding.freeze, native_activation: false}.freeze
    end
  end

  # Verified New Game landing, verified door arrival, and target hit receipts
  # can advance the opening; a generic NPC command cannot pretend to be one.
  class BlueOpeningSpecials
    def initialize(runtime:, bindings:, consume_proof:, save_stage:)
      @runtime, @bindings, @consume_proof, @save_stage = runtime, bindings, consume_proof, save_stage
    end

    def accept(map_id:, event_id:, receipt:)
      row = @bindings[[map_id, event_id]]
      return :unbound unless row && receipt.is_a?(Hash) && receipt["trigger_kind"] == row["trigger_kind"] &&
                             %w[start_receipt arrival_receipt native_throw].include?(row["trigger_kind"])
      if row["trigger_kind"] == "native_throw"
        species = Opening::STARTERS.find { |s| s.to_s == row["species"] }
        return :blocked unless species && receipt["species"] == species.to_s &&
                               [true, false].include?(receipt["hit"])
      end
      return :blocked unless @consume_proof.call(map_id, event_id, row, receipt) == true
      result = if row["trigger_kind"] == "native_throw"
                 @runtime.practice_throw(map_id: map_id, event_id: event_id, species: species, hit: receipt["hit"])
               else
                 @runtime.interact(map_id: map_id, event_id: event_id)
               end
      @save_stage.call(:hisui_opening_session) if %i[advanced miss escaped practice_catch tutorial_complete].include?(result)
      result
    end
  end
end
