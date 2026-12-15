# frozen_string_literal: true
require "json"
require_relative "runtime_events"

module Hisui
  # Authoring tool, not a gameplay component. Candidate output does not carry
  # MapIDs, name a native map owner, or claim any proof of passability.
  # Input masks: one string per map row (L walkable land, W surf water, S safe,
  # . impassable/unknown). Real masks come from the target QA maps, not the PNG.
  class EncounterGridCompiler
    CODES = %w[L W S .].freeze
    NEIGHBORS = [[1, 0], [-1, 0], [0, 1], [0, -1]].freeze

    def initialize(catalog)
      @catalog = catalog
    end

    def compile(region:, walk_mask:, safe_radius: 5, anchor_radius: 8, max_distance: nil)
      key = @catalog.region(region)
      chapter = @catalog.locations.fetch(key)
      w, h = chapter.fetch("size")
      unless walk_mask.is_a?(Array) && walk_mask.size == h &&
             walk_mask.all? { |r| r.is_a?(String) && r.length == w && r.each_char.all? { |c| CODES.include?(c) } }
        raise ArgumentError, "walk mask must match approved map dimensions and terrain codes"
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
        NEIGHBORS.each do |dx, dy|
          nx, ny = x + dx, y + dy
          next unless nx.between?(0, w - 1) && ny.between?(0, h - 1) &&
                      mask[ny][nx] == mask[y][x] && output[ny][nx].nil?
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
