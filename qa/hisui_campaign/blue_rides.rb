# frozen_string_literal: true
require_relative "blue_terrain_roles"

module Hisui
  # Per-placement capability checks. None of these routes modifies global
  # movement, enables a stock HM, teleports the player or disables collision.
  class BlueRides
    MODE = {"wyrdeer" => :land_speed, "ursaluna" => :scent,
            "basculegion" => :water, "sneasler" => :climb,
            "braviary" => :glide}.freeze
    DIRECTIONS = [2, 4, 6, 8].freeze

    def initialize(port:, current_pose:, cell:, apply:, edge_receipts:, search_receipts:, flute_owned: nil, installed: nil)
      @port, @current_pose, @cell, @apply = port, current_pose, cell, apply
      @edges, @searches = edge_receipts, search_receipts
      @flute_owned, @installed = flute_owned, installed
      @busy = false
    end

    def activate(ride, event_key: nil)
      return :busy if @busy
      mode = MODE[ride]
      return :locked unless mode && @port.progress.fact?("celestica_flute") &&
                            @port.progress.abilities.include?("ride:#{ride}") &&
                            (!@flute_owned || @flute_owned.call == true)
      pose = @current_pose.call
      return :blocked unless pose?(pose) && map_current?(pose[0])
      pose = pose.dup.freeze
      surface = @cell.call(*pose)
      return :blocked unless surface.is_a?(Hash) && surface[:field] == true &&
                             surface[:protected] != true && surface[:scripted] != true
      payload = case mode
                when :land_speed
                  {speed_only: true, surface: :land}.freeze if surface[:foot_passable] == true &&
                                                               surface[:role] == :land
                when :scent
                  scent(pose, event_key, surface)
                else
                  path(pose, event_key, mode, surface)
                end
      return :blocked unless payload
      return :blocked unless @current_pose.call == pose && map_current?(pose[0])
      @busy = true
      begin
        @apply.call(mode, pose, payload) == true ? :started : :unavailable
      ensure
        @busy = false
      end
    end

    private

    def pose?(pose)
      pose.is_a?(Array) && pose.length == 4 && pose.all? { |n| n.is_a?(Integer) } &&
        pose[0].positive? && pose[1] >= 0 && pose[2] >= 0 && DIRECTIONS.include?(pose[3])
    end

    def map_current?(id)
      @port.bind(id) && (!@installed || @installed.call(id) == true)
    end

    def proof?(row, mode, pose)
      map = @port.bind(pose[0])
      sha = map && map["map_sha256"]
      sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/) &&
        row.is_a?(Hash) && row["map_sha256"] == sha && row["owner"] == REGION && row["mode"] == mode.to_s &&
        row["start"] == pose && row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
        Array(row["requires_facts"]).all? { |fact| @port.progress.fact?(fact) }
    end

    def scent(pose, key, here)
      return nil unless here[:role] == :land && here[:foot_passable] == true
      row = @searches[[pose[0], key]]
      return nil unless proof?(row, :scent, pose) && row["discoverable"].is_a?(String) &&
                        !row["discoverable"].empty?
      {discoverable: row.fetch("discoverable").dup.freeze, proof: row.fetch("proof").dup.freeze}.freeze
    end

    def path(pose, key, mode, surface)
      land = surface[:role] == :land && surface[:foot_passable] == true
      water = surface[:role] == :water && surface[:native_surfable] == true
      return nil unless land || (mode == :water && water)
      row = @edges[[pose[0], key]]
      return nil unless proof?(row, mode, pose)
      finish = row["finish"]
      return nil unless pose?(finish) && finish[0] == pose[0] && finish[0, 3] != pose[0, 3]
      target = @cell.call(*finish)
      return nil unless target.is_a?(Hash) && target[:field] == true && target[:protected] != true &&
                        target[:scripted] != true
      payload = {key: key, finish: finish.dup.freeze, proof: row.fetch("proof").dup.freeze}
      if mode == :water
        return nil unless (pose[1] - finish[1]).abs + (pose[2] - finish[2]).abs == 1
        if row["transition"] == "disembark"
          # No ordinary water edge can land on shore. Disembark requires its
          # own reviewed one-tile edge from actual surf terrain to dry ground.
          return nil unless water && target[:role] == :land && target[:foot_passable] == true &&
                            target[:native_surfable] != true
          payload[:transition] = :disembark
        else
          return nil unless row["transition"].nil? && target[:role] == :water &&
                            target[:native_surfable] == true
        end
      else
        return nil unless row["transition"].nil? && target[:role] == :land && target[:foot_passable] == true
      end
      payload.freeze
    end
  end
end
