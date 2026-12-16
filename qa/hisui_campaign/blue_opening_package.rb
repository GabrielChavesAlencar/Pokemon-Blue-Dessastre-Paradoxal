# frozen_string_literal: true
require "digest"
require_relative "blue_opening_batch"
require_relative "blue_opening_links"
require_relative "blue_opening_door_events"

module Hisui
  # Receives only trusted QA native objects reconstructed from the sealed
  # geometry. Only reads back Marshal bytes it just generated in memory;
  # never reads a Marshal file, writes an installation or activates input.
  class BlueOpeningPackage
    DIMENSIONS = {"jubi" => [128, 135].freeze, "I01" => [20, 15].freeze,
                  "I02" => [37, 28].freeze}.freeze

    # attest_candidate is a native QA verifier, not a hash copier. It must
    # recheck each door threshold/landing on the final terrain, and verify the
    # source start proof and dry arrival on the final Jubilife map. Receipts
    # are detached evidence only; they cannot be used as runtime bindings.
    def initialize(batch:, links:, attest_index:, attest_door:, attest_candidate: nil)
      @batch, @links = batch, links
      @attest_index, @attest_door = attest_index, attest_door
      @attest_candidate = attest_candidate
    end

    def compose(base_digest:, maps:, placements:, index_bytes:, index_report:, start_landing: nil)
      return nil unless [@attest_candidate, start_landing].all?(&:nil?) ||
                        (@attest_candidate.respond_to?(:call) && start_landing.is_a?(Hash))
      return nil unless base_digest.is_a?(String) && base_digest.match?(BlueOpeningBatch::SHA) &&
                        maps.is_a?(Hash) && maps.keys.sort == BlueOpeningBatch::MAPS.keys.sort
      native, ids, names, source_digests = {}, {}, {}, {}
      maps.each do |asset, row|
        stable = BlueOpeningBatch::MAPS.fetch(asset)
        return nil unless row.is_a?(Hash) && row["stable_key"] == stable &&
                          row["base_digest"] == base_digest && row["digest"].to_s.match?(BlueOpeningBatch::SHA)
        id, map = row.values_at("map_id", "map")
        return nil unless id.is_a?(Integer) && id.between?(9500, 9999) && !native.key?(id) &&
                          map.instance_of?(RPG::Map) && map.events == {} &&
                          [map.width, map.height] == DIMENSIONS.fetch(asset)
        native[id], ids[stable], names[id] = map, id, stable
        source_digests[id] = row.fetch("digest").dup.freeze
      end
      return nil unless trusted_index?(base_digest, ids, index_bytes, index_report)
      if start_landing
        start_id = ids.fetch("hisui:jubilife_coast_village")
        return nil unless opening_pose?(start_landing, start_id, base_digest, source_digests[start_id], native[start_id])
      end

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
                          row["map_sha256"] == source_digests.fetch(id) &&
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

      archives, rows, candidate_receipts = {}, [], []
      native.each do |id, original|
        story = shots[:events_by_map].fetch(id)
        touch = doors.fetch(id)
        return nil unless (story.keys & touch.keys).empty?
        staged = original.dup
        expected_events = story.merge(touch)
        staged.instance_variable_set(:@events, expected_events)
        blob = Marshal.dump(staged).freeze
        stable = names.fetch(id)
        label = "#{stable.tr(':', '_')}.candidate.rxdata"
        candidate_digest = Digest::SHA256.hexdigest(blob).freeze
        return nil if candidate_digest == source_digests.fetch(id)
        receipt = {"stable_key" => stable, "map_id" => id, "base_digest" => base_digest.dup.freeze,
                   "candidate_index_sha256" => index_report.fetch("candidate_index_sha256").dup.freeze,
                   "source_map_sha256" => source_digests.fetch(id), "candidate_map_sha256" => candidate_digest}.freeze
        candidate = verified_readback(blob, original, expected_events)
        return nil unless candidate
        if @attest_candidate
          endpoints = routes.select { |(map_id, _), _| map_id == id }.freeze
          pose = id == start_id ? start_landing : nil
          return nil if pose && candidate.events.values.any? { |e| [e.x, e.y] == pose.values_at("x", "y") }
          proof = @attest_candidate.call(candidate, receipt, endpoints, pose)
          return nil unless proof.is_a?(Hash) &&
                            receipt.all? { |key, value| proof[key] == value } &&
                            proof["proof"].to_s.match?(BlueOpeningBatch::SHA)
          candidate_receipts << receipt.merge("proof" => proof.fetch("proof").dup.freeze).freeze
        end
        archives[label] = blob
        rows << {"stable_key" => stable, "reserved_map_id" => id, "file" => label,
                 "source_map_sha256" => source_digests.fetch(id), "candidate_map_sha256" => candidate_digest,
                 "sha256" => candidate_digest, "native_event_pages" => candidate.events.size}.freeze
      end
      {maps: archives.freeze, index: index_bytes.dup.freeze,
       bindings: shots[:bindings], manifest: {
         "schema" => "hisui-qa-opening-package-v1", "batch" => "hs01_opening",
         "base_digest" => base_digest, "candidate_index_sha256" => index_report["candidate_index_sha256"],
         "activation" => false, "can_install" => false, "maps_installed" => 0,
         "story_placements" => shots[:bindings].size, "door_pages" => routes.size, "maps" => rows.freeze,
         "candidate_receipts" => candidate_receipts.freeze
       }.freeze}.freeze
    end

    private

    # Never accept external bytes here. Comparing the serialized maps with
    # events removed checks terrain, layers, tileset and every other native field.
    def verified_readback(own_bytes, original, expected_events)
      readback = Marshal.load(own_bytes)
      return nil unless readback.instance_of?(RPG::Map) &&
                        Marshal.dump(readback.events) == Marshal.dump(expected_events)
      base = readback.dup
      base.instance_variable_set(:@events, {})
      return nil unless Marshal.dump(base) == Marshal.dump(original)
      readback
    rescue ArgumentError, TypeError, EOFError
      nil
    end

    def opening_pose?(row, id, base, source_digest, map)
      x, y, facing = row.values_at("x", "y", "facing")
      row.values_at("map_id", "base_digest", "map_sha256", "owner", "stable_key", "place") ==
        [id, base, source_digest, REGION, "hisui:jubilife_coast_village", "prelude-beach"] &&
        row["proof"].to_s.match?(BlueOpeningBatch::SHA) &&
        x.is_a?(Integer) && x.between?(0, map.width - 1) &&
        y.is_a?(Integer) && y.between?(0, map.height - 1) && BlueOpeningLinks::DIRECTIONS.include?(facing)
    end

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
