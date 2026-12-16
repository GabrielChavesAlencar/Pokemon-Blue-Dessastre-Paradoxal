# frozen_string_literal: true
require_relative "blue_npc_pages"

module Hisui
  # Authors two physical Mission 2 NPCs for the existing Blue QA dispatcher.
  # This is distinct from reusing Cyllene/futon or accepting capture/travel receipts.
  class BlueEntryTrialPages
    SHA = /\A[0-9a-f]{64}\z/
    MISSION = 2
    SCENES = {
      "first-volo" => ["jubilife-front-gate", "Volo", "volo", "battle", "volo-togepi"].freeze,
      "meet-kamado" => ["galaxy-hall-3f", "Kamado", "kamado", "dialogue", nil].freeze
    }.freeze

    def initialize(port:, catalog:, pages:, attest:)
      @port, @catalog, @pages, @attest = port, catalog, pages, attest
    end

    # Can prepare Volo independently while Galaxy Hall 3F waits for a native
    # map. Caller stages against the complete candidate event hash (including
    # opening pages, door pages and all other existing occupants).
    def stage(step_key:, map:, map_id:, receipt:, base_digest:, reserved_slots:,
              npc_bindings:, story_bindings:)
      details = SCENES[step_key]
      return nil unless details && base_digest.is_a?(String) && base_digest.match?(SHA) &&
                        map_id.is_a?(Integer) && map_id.between?(9500, 9999) &&
                        map.instance_of?(RPG::Map) && map.events.is_a?(Hash) &&
                        receipt.is_a?(Hash) && npc_bindings.is_a?(Hash) && story_bindings.is_a?(Hash) &&
                        reserved_slots.is_a?(Array)
      place, display, actor, kind, battle = details
      context = @port.bind(map_id)
      step = @catalog.missions.fetch(MISSION).fetch("steps").find { |row| row["key"] == step_key }
      map_hash = context && context["map_sha256"]
      return nil unless map_hash.to_s.match?(SHA) && Array(context["places"]).include?(place) &&
                        step && step.values_at("place", "actor", "kind", "battle") == [place, display, kind, battle]
      return nil unless receipt.values_at("owner", "base_digest", "map_sha256", "map_id", "place", "actor", "step",
                                           "reviewed") == [REGION, base_digest, map_hash, map_id, place, actor, step_key, true] &&
                        receipt["proof"].to_s.match?(SHA)
      id, x, y = receipt.values_at("event_id", "x", "y")
      return nil unless id.is_a?(Integer) && id.positive? &&
                        x.is_a?(Integer) && x.between?(0, map.width - 1) &&
                        y.is_a?(Integer) && y.between?(0, map.height - 1)
      slot = [map_id, id].freeze
      return nil if npc_bindings.key?(slot) || story_bindings.key?(slot) ||
                    story_bindings.values.any? { |row| row.is_a?(Hash) && row.values_at("mission", "step") == [MISSION, step_key] }
      # Virtual start/arrival/throw bindings lack a physical page but still
      # reserve their ID and coordinate. Use the exact inherited slot rows.
      inherited_slots_clear = reserved_slots.all? do |row|
        row.is_a?(Hash) && row["base_digest"] == base_digest &&
          row.values_at("map_id", "event_id", "x", "y").all? { |v| v.is_a?(Integer) } &&
          (row["map_id"] != map_id || (row["event_id"] != id && row.values_at("x", "y") != [x, y]))
      end
      return nil unless inherited_slots_clear && @attest.call(map, receipt, reserved_slots) == true

      events = @pages.stage(map: map, map_id: map_id, placements: [receipt])
      return nil unless events && events.size == map.events.size + 1 && events.key?(id) &&
                        map.events.all? { |eid, event| events[eid].equal?(event) }
      npc = {"owner" => REGION, "actor" => actor, "action" => "story"}.freeze
      story = {"owner" => REGION, "proof" => receipt["proof"], "mission" => MISSION,
               "step" => step_key, "place" => place}.freeze
      {events: events.freeze, npc_bindings: npc_bindings.merge(slot => npc).freeze,
       story_bindings: story_bindings.merge(slot => story).freeze,
       activation: false, maps_written: 0}.freeze
    end
  end
end
