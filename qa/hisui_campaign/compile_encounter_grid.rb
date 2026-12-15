# frozen_string_literal: true
require "json"
require "digest"
require_relative "runtime_events"

module Hisui
  # Authoring tool, not a gameplay component. Candidate output does not carry
  # MapIDs, name a native map owner, or claim any proof of passability.
  # Input masks: one string per map row (L walkable land, W surf water, S safe,
  # . impassable/unknown). Real masks come from the target QA maps, not the PNG.
  class EncounterGridCompiler
    CODES = %w[L W S .].freeze
    NEIGHBORS = [[1, 0, 4, 2], [-1, 0, 2, 4], [0, 1, 1, 8], [0, -1, 8, 1]].freeze

    def initialize(catalog)
      @catalog = catalog
    end

    # Only checked native reports can produce native provenance. Still inactive
    # until a separate map binding and the exact report are accepted in QA.
    def compile_capture(report, expected_map_sha:, expected_base_digest:, **policy)
      raise ArgumentError, "native survey required" unless report.is_a?(Hash) &&
        report["schema"] == "hisui-native-survey-v1" && report["activation"] == false &&
        expected_map_sha.to_s.match?(/\A[0-9a-f]{64}\z/) &&
        expected_base_digest.to_s.match?(/\A[0-9a-f]{64}\z/) &&
        report["map_sha256"] == expected_map_sha && report["base_digest"] == expected_base_digest &&
        report["map_id"].is_a?(Integer) && report["map_id"] > 0
      digest = Digest::SHA256.hexdigest(JSON.generate(report.reject { |k, _| k == "report_sha256" }))
      raise ArgumentError, "native survey digest mismatch" unless report["report_sha256"] == digest
      r = compile(region: report.fetch("region"), walk_mask: report.fetch("walk_mask"),
                  edge_mask: report.fetch("reciprocal_edges"), **policy)
      raise ArgumentError, "survey size mismatch" unless r["size"] == report["size"]
      r.merge("native_provenance" => {
        "map_id" => report.fetch("map_id"), "base_digest" => expected_base_digest,
        "map_sha256" => expected_map_sha, "report_sha256" => digest
      })
    end

    def compile(region:, walk_mask:, edge_mask: nil, safe_radius: 5, anchor_radius: 8, max_distance: nil)
      key = @catalog.region(region)
      chapter = @catalog.locations.fetch(key)
      w, h = chapter.fetch("size")
      unless walk_mask.is_a?(Array) && walk_mask.size == h &&
             walk_mask.all? { |r| r.is_a?(String) && r.length == w && r.each_char.all? { |c| CODES.include?(c) } }
        raise ArgumentError, "walk mask must match approved map dimensions and terrain codes"
      end
      if edge_mask && !(edge_mask.is_a?(Array) && edge_mask.size == h &&
         edge_mask.all? { |r| r.is_a?(Array) && r.size == w && r.all? { |bits| bits.is_a?(Integer) && bits.between?(0, 15) } })
        raise ArgumentError, "invalid reciprocal edge matrix"
      end
      raise ArgumentError, "invalid radii" unless [safe_radius, anchor_radius].all? { |n| n.is_a?(Integer) && n >= 0 }
      raise ArgumentError, "invalid distance" if max_distance && (!max_distance.is_a?(Integer) || max_distance < 0)

      mask = walk_mask.map(&:chars)
      output = Array.new(h) { Array.new(w) }
      markers = chapter.fetch("markers")
      entries = markers.map do |m|
        [m, @catalog.encounter_table(key, m.fetch("name"), :outdoor)]
      end
      entirely_safe = %w[jubilife retreat].include?(key)
      entries.each do |marker, table|
        next unless table && table["habitat"] == "safe"
        mx, my = marker.fetch("tile")
        ([my - safe_radius, 0].max..[my + safe_radius, h - 1].min).each do |y|
          ([mx - safe_radius, 0].max..[mx + safe_radius, w - 1].min).each do |x|
            next if (x - mx)**2 + (y - my)**2 > safe_radius**2
            mask[y][x] = "S" if %w[L W].include?(mask[y][x])
          end
        end
      end
      h.times do |y|
        w.times { |x| output[y][x] = ["", "safe"] if mask[y][x] == "S" || (entirely_safe && mask[y][x] != ".") }
      end
      queue = []
      unplaced = []
      unless entirely_safe
        entries.sort_by { |marker, _| [marker["approx"] ? 1 : 0, marker.fetch("name")] }.each do |marker, table|
          next unless table && !Array(table["slots"]).empty?
          terrain = { "land" => "L", "water" => "W" }[table["habitat"]]
          name = marker.fetch("name")
          unless terrain
            unplaced << name
            next
          end
          mx, my = marker.fetch("tile")
          candidates = []
          ([my - anchor_radius, 0].max..[my + anchor_radius, h - 1].min).each do |y|
            ([mx - anchor_radius, 0].max..[mx + anchor_radius, w - 1].min).each do |x|
              dist = (x - mx)**2 + (y - my)**2
              candidates << [dist, y, x] if dist <= anchor_radius**2 && mask[y][x] == terrain && output[y][x].nil?
            end
          end
          position = candidates.min
          unless position
            unplaced << name
            next
          end
          _, y, x = position
          output[y][x] = [name, "wild"]
          queue << [x, y, 0]
        end
      end

      idx = 0
      while idx < queue.size
        x, y, dist = queue[idx]
        idx += 1
        next if max_distance && dist >= max_distance
        NEIGHBORS.each do |dx, dy, from_bit, to_bit|
          nx, ny = x + dx, y + dy
          next unless nx.between?(0, w - 1) && ny.between?(0, h - 1) &&
                      mask[ny][nx] == mask[y][x] && output[ny][nx].nil?
          if edge_mask
            next if (edge_mask[y][x] & from_bit).zero? || (edge_mask[ny][nx] & to_bit).zero?
          end
          output[ny][nx] = output[y][x]
          queue << [nx, ny, dist + 1]
        end
      end
      rows = {}
      output.each_with_index do |line, y|
        runs = []
        line.each_with_index do |value, x|
          next unless value
          last = runs.last
          if last && last[1] == x - 1 && last.drop(2) == value
            last[1] = x
          else
            runs << [x, x, *value]
          end
        end
        rows[y.to_s] = runs unless runs.empty?
      end
      unassigned = 0
      output.each_with_index do |row, y|
        row.each_with_index { |value, x| unassigned += 1 if value.nil? && %w[L W].include?(mask[y][x]) }
      end
      {
        "schema" => "hisui-zone-grid-candidate-v1", "activation" => false, "region" => key,
        "size" => [w, h], "rows" => rows, "unplaced_table_names" => unplaced,
        "passable_cells_without_zone" => unassigned
      }
    end
  end
end
