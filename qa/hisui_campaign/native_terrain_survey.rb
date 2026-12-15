# frozen_string_literal: true
require "digest"
require_relative "compile_encounter_grid"

module Hisui
  # Authoring bridge for a trusted QA host. It reads already loaded passability;
  # it must never use the visual render to decide where the engine can walk.
  # No global methods, native map changes, files, or allocations are performed.
  class NativeTerrainSurvey
    DIRS = {2 => [0, 1, 1], 4 => [-1, 0, 2], 6 => [1, 0, 4], 8 => [0, -1, 8]}.freeze
    OPPOSITE = {2 => 8, 4 => 6, 6 => 4, 8 => 2}.freeze
    MODES = {"L" => :foot, "W" => :basculegion}.freeze
    KNOWN = ["L", "W", "S", "."].freeze
    LIMIT = 250_000

    # region must be an actual map binding, not a visual candidate. identify
    # reports real indexed file/owner metadata. classify is a read-only callback
    # based on terrain tags, upper layers, arrival protection and event pages.
    # step receives origin, native direction and mount mode; it must run the
    # real movement predicate without moving the player or writing the save.
    def initialize(port:, identify:, classify:, step:)
      @port, @identify, @classify, @step = port, identify, classify, step
    end

    def capture(map_id:, expected_revision:, expected_map_sha:)
      scope = @port.bind(map_id)
      raise ArgumentError, "verified Hisui map required" unless scope
      identity = @identify.call(map_id)
      raise ArgumentError, "native map identity mismatch" unless identity.is_a?(Hash) &&
        identity["indexed"] == true && identity["owner"] == REGION &&
        digest?(expected_revision) && digest?(expected_map_sha) &&
        identity["base_digest"] == expected_revision && identity["map_sha256"] == expected_map_sha
      w, h = identity.values_at("width", "height")
      raise ArgumentError, "invalid native dimensions" unless w.is_a?(Integer) && h.is_a?(Integer) &&
        w > 0 && h > 0 && w * h <= LIMIT

      mask = h.times.map do |y|
        w.times.map do |x|
          code = @classify.call(map_id, x, y)
          raise ArgumentError, "unclassified native terrain" unless KNOWN.include?(code)
          code
        end
      end
      edges = h.times.map do |y|
        w.times.map do |x|
          code = mask[y][x]
          mode = MODES[code]
          next 0 unless mode
          bits = 0
          DIRS.each do |direction, (dx, dy, bit)|
            nx, ny = x + dx, y + dy
            next unless nx.between?(0, w - 1) && ny.between?(0, h - 1) && code == mask[ny][nx]
            next unless @step.call(map_id, x, y, direction, mode) == true &&
                        @step.call(map_id, nx, ny, OPPOSITE.fetch(direction), mode) == true
            bits |= bit
          end
          bits
        end
      end
      report = {
        "schema" => "hisui-native-survey-v1", "activation" => false, "map_id" => map_id,
        "region" => scope.fetch("map_region"), "size" => [w, h], "base_digest" => expected_revision,
        "map_sha256" => expected_map_sha, "walk_mask" => mask.map(&:join), "reciprocal_edges" => edges
      }
      report["report_sha256"] = Digest::SHA256.hexdigest(JSON.generate(report))
      report
    end

    private

    def digest?(value)
      value.is_a?(String) && value.match?(/\A[0-9a-f]{64}\z/)
    end
  end
end
