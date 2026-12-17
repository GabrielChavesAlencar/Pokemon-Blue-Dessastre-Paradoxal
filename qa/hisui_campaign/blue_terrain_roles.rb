# frozen_string_literal: true
require_relative "blue_player_steps"

module Hisui
  # Classifies the live Essentials terrain tag at an already-verified landing.
  # Neither the rendered PNG nor a positive role alone makes a square passable.
  class BlueTerrainRoles
    TAGS = {
      Grass: :grass, TallGrass: :grass, SootGrass: :grass, Sand: :sand, Rock: :rock,
      None: :path, Neutral: :path, NoEffect: :path, Puddle: :path, Ice: :snow,
      Water: :shallow_water, StillWater: :lake, DeepWater: :deep_water,
      WaterCurrentUp: :river, WaterCurrentDown: :river,
      WaterCurrentLeft: :river, WaterCurrentRight: :river
    }.freeze
    LAND = %i[grass sand soil path rock snow mud cave].freeze
    WATER = %i[shallow_water deep_water river lake sea].freeze
    BLOCKED = %i[bridge cliff door altar transfer void].freeze

    # reviewed_cells is a scoped optional overlay for camp limits, gates and
    # cases where a verified tileset tag is broad (e.g. neutral stone path).
    def initialize(port:, reviewed_cells:)
      @port, @reviewed_cells = port, reviewed_cells
    end

    def call(map_id, x, y, tag)
      ctx = @port.bind(map_id)
      return nil unless ctx && x.is_a?(Integer) && y.is_a?(Integer) && x >= 0 && y >= 0 &&
                        tag && tag.respond_to?(:id) && tag.respond_to?(:can_surf)
      return :bridge if tag.respond_to?(:bridge) && tag.bridge
      return :cliff if (tag.respond_to?(:ledge) && tag.ledge) ||
                       (tag.respond_to?(:waterfall) && tag.waterfall) ||
                       (tag.respond_to?(:waterfall_crest) && tag.waterfall_crest)
      local = @reviewed_cells.call(map_id, x, y, tag.id)
      if local
        # A generic tag such as Neutral is shared by many tiles. An overlay
        # may refine it only for the exact coordinate and reviewed map file.
        return nil unless local.is_a?(Hash) && local["owner"] == REGION &&
                          local.values_at("map_id", "x", "y", "tag") == [map_id, x, y, tag.id] &&
                          local["map_sha256"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                          local["map_sha256"] == ctx["map_sha256"] &&
                          local["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
        role = local["role"]
        return role if BLOCKED.include?(role)
        return role if WATER.include?(role) && tag.can_surf == true
        return role if LAND.include?(role) && tag.can_surf != true
        return nil
      end
      role = TAGS[tag.id]
      return nil unless role
      return nil unless WATER.include?(role) == (tag.can_surf == true)
      if ctx.fetch("setting").to_s == "cave" && role == :path
        :cave
      else
        role
      end
    end
  end
end
