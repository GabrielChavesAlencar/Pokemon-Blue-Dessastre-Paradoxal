# frozen_string_literal: true
require "digest"
require_relative "blue_opening_batch"
require_relative "blue_opening_links"
require_relative "blue_opening_door_events"

module Hisui
  # Receives only trusted QA native objects reconstructed from the sealed
  # geometry. Never loads Marshal, writes an installation or activates input.
  class BlueOpeningPackage
    DIMENSIONS = {"jubi" => [128, 135].freeze, "I01" => [20, 15].freeze,
                  "I02" => [37, 28].freeze}.freeze

    def initialize(batch:, links:, attest_index:, attest_door:)
      @batch, @links = batch, links
      @attest_index, @attest_door = attest_index, attest_door
    end

    def compose(base_digest:, maps:, placements:, index_bytes:, index_report:)
      return nil unless base_digest.is_a?(String) && base_digest.match?(BlueOpeningBatch::SHA) &&
                        maps.is_a?(Hash) && maps.keys.sort == BlueOpeningBatch::MAPS.keys.sort
      native, ids, names = {}, {}, {}
      maps.each do |asset, row|
        stable = BlueOpeningBatch::MAPS.fetch(asset)
        return nil unless row.is_a?(Hash) && row["stable_key"] == stable &&
                          row["base_digest"] == base_digest && row["digest"].to_s.match?(BlueOpeningBatch::SHA)
        id, map = row.values_at("map_id", "map")
        return nil unless id.is_a?(Integer) && id.between?(9500, 9999) && !native.key?(id) &&
                          map.instance_of?(RPG::Map) && map.events == {} &&
                          [map.width, map.height] == DIMENSIONS.fetch(asset)
        native[id], ids[stable], names[id] = map, id, stable
      end
      return nil unless trusted_index?(base_digest, ids, index_bytes, index_report)

      shots = @batch.compose(base_digest: base_digest, maps: maps, placements: placements)
      routes = @links.endpoints
      return nil unless shots && routes && shots[:native_activation] == false &&
                        shots[:events_by_map].keys.sort == native.keys.sort &&
                        shots[:bindings].size == BlueOpeningBatch::LAYOUT.size
      reservations = Hash.new { |h, id| h[id] = {} }
      shots[:bindings].each do |(id, eid), row|
        reservations[id][eid] = row.values_at("x", "y")
      end
      routes.each do |(id, eid), (_, row)|
        return nil unless native.key?(id) && row["stable_key"] == names[id] &&
                          row["map_sha256"] == maps.fetch(BlueOpeningBatch::MAPS.key(names[id]))["digest"] &&
                          !reservations[id].key?(eid) &&
                          !reservations[id].value?(row.fetch("threshold").first(2))
      end
      # Landings must not chain into another door or spawn on a physical event.
      # The special quarters receipt deliberately has no physical event page.
      routes.each do |(id, _), (_, row)|
        x, y, = row.fetch("landing")
        map = native.fetch(id)
        return nil unless x.between?(0, map.width - 1) && y.between?(0, map.height - 1)
        return nil if shots[:events_by_map].fetch(id).values.any? { |event| [event.x, event.y] == [x, y] }
        return nil if routes.any? { |(source, _), (_, door)| source == id && door.fetch("threshold").first(2) == [x, y] }
      end
      doors = BlueOpeningDoorEvents.compose(links: @links, maps: native, attest_slot: @attest_door)
      return nil unless doors && doors.keys.sort == native.keys.sort &&
                        doors.sum { |_, events| events.length } == routes.size
      routes.each do |(id, eid), (key, row)|
        event = doors.fetch(id)[eid]
        return nil unless event && [event.x, event.y] == row.fetch("threshold").first(2) &&
                          event.name == BlueOpeningDoorEvents.event_name(key)
      end

      archives, rows = {}, []
      native.each do |id, original|
        story = shots[:events_by_map].fetch(id)
        touch = doors.fetch(id)
        return nil unless (story.keys & touch.keys).empty?
        staged = original.dup
        staged.instance_variable_set(:@events, story.merge(touch))
        blob = Marshal.dump(staged).freeze
        stable = names.fetch(id)
        label = "#{stable.tr(':', '_')}.candidate.rxdata"
        archives[label] = blob
        rows << {"stable_key" => stable, "reserved_map_id" => id, "file" => label,
                 "sha256" => Digest::SHA256.hexdigest(blob), "native_event_pages" => staged.events.size}.freeze
      end
      {maps: archives.freeze, index: index_bytes.dup.freeze,
       bindings: shots[:bindings], manifest: {
         "schema" => "hisui-qa-opening-package-v1", "batch" => "hs01_opening",
         "base_digest" => base_digest, "candidate_index_sha256" => index_report["candidate_index_sha256"],
         "activation" => false, "can_install" => false, "maps_installed" => 0,
         "story_placements" => shots[:bindings].size, "door_pages" => routes.size, "maps" => rows.freeze
       }.freeze}.freeze
    end

    private

    def trusted_index?(base, ids, bytes, report)
      bytes.is_a?(String) && bytes.bytesize.between?(5, 16_000_000) &&
        report.is_a?(Hash) && report.values_at("schema", "batch", "base_digest", "activation",
                                             "can_install", "index_written", "rows_added") ==
          ["hisui-qa-opening-index-delta-v1", "hs01_opening", base, false, false, false, ids.size] &&
        report["added_map_ids"] == ids &&
        report["original_index_sha256"].to_s.match?(BlueOpeningBatch::SHA) &&
        report["candidate_index_sha256"] == Digest::SHA256.hexdigest(bytes) &&
        @attest_index.call(base, ids, bytes, report) == true
    end
  end
end
