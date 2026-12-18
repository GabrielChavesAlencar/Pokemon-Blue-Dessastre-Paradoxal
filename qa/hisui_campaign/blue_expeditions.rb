# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # Choices offered at the verified Jubilife gate. The whitelist is a
  # progression rule, not a list of MapIDs or a promise that the camps exist.
  class BlueExpeditions
    CAMPS = {
      "obsidian" => ["fieldlands-camp", "volo-togepi", 0],
      "crimson" => ["mirelands-camp", "survey_rank:2", 7],
      "cobalt" => ["beachside-camp", "survey_rank:3", 9],
      "coronet" => ["highlands-camp", "survey_rank:4", 10],
      "alabaster" => ["snowfields-camp", "survey_rank:5", 11]
    }.freeze
    DIRECTIONS = [2, 4, 6, 8].freeze

    def initialize(port:, entries:, player_at:, can_arrive:, schedule_transfer:, village_return_allowed: nil)
      @port, @entries = port, entries
      @player_at, @can_arrive, @schedule_transfer = player_at, can_arrive, schedule_transfer
      @village_return_allowed = village_return_allowed
      @pending = nil
      @confirming = false
      @dispatching = false
    end

    def choices
      return [] if @pending || @confirming || @dispatching
      CAMPS.keys.filter_map do |key|
        next unless eligible?(key)
        pair = verified_pair(key)
        key if pair && present?(pair.fetch("village"))
      end
    end

    def leave_for(key)
      return :blocked unless CAMPS.key?(key) && eligible?(key)
      move(key, "village", "camp")
    end

    # Return is not gated by rank even if the player is in the middle of a
    # story change. The audited physical return point still has to exist.
    def return_from(key)
      return :blocked unless CAMPS.key?(key)
      move(key, "camp", "village")
    end

    # Only the engine may confirm arrival. A queued map transfer alone must
    # not mark the fieldlands introduction complete.
    def arrived(ticket:, actual:)
      pending = @pending
      return nil if @confirming || !pending || !pending.first.equal?(ticket)
      _, key, side, pose, expected = pending
      @confirming = true
      begin
        return nil unless actual == pose && @player_at.call == pose
        pair = verified_pair(key)
        return nil unless pair && pair_identity(pair) == expected &&
                          @can_arrive.call(*pose, :dry_safe) == true
        return nil unless @player_at.call == pose && @pending.equal?(pending)
        @last_arrival = [key, side, pose, expected].freeze
        {"confirmed" => true, "expedition" => key, "side" => side}.freeze
      ensure
        # Keep this trip locked while the host checks position and terrain.
        # A terminal callback releases only its own ticket, even on failure.
        @pending = nil if @pending.equal?(pending)
        @confirming = false
      end
    end

    def story_handlers(fallback)
      routes = fallback.dup
      routes["expedition"] = lambda do |args|
        if args[:mission] == 2 && args[:key] == "reach-camp"
          ticket = @last_arrival
          if ticket && ticket[0, 2] == ["obsidian", "camp"] &&
             args[:map_id] == ticket[2][0] && @player_at.call == ticket[2] &&
             (pair = verified_pair("obsidian")) && pair_identity(pair) == ticket[3]
            {"confirmed" => true, "expedition" => "obsidian"}.freeze
          end
        else
          fallback["expedition"]&.call(args)
        end
      end
      routes.freeze
    end

    def transfer_cancelled(ticket:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      @pending = nil
      :cancelled
    end

    def clear_transfer_evidence
      @pending = nil
      @last_arrival = nil
    end

    private

    def eligible?(key)
      _, fact, mission = CAMPS.fetch(key)
      @port.progress.fact?(fact) && (mission == 0 || @port.progress.completed.include?(mission))
    end

    def verified_pair(key)
      row = @entries[key]
      camp, = CAMPS.fetch(key)
      return nil unless row.is_a?(Hash) && row["camp_place"] == camp && row["owner"] == REGION &&
                        row["reciprocal"] == true && row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
      v, c = row.values_at("village", "camp")
      return nil unless endpoint?(v) && endpoint?(c) && v["map_id"] != c["map_id"]
      vm, cm = @port.bind(v["map_id"]), @port.bind(c["map_id"])
      return nil unless vm && cm && vm["map_region"] == "jubilife" && cm["map_region"] == key &&
                        Array(vm["places"]).include?("jubilife-front-gate") &&
                        Array(cm["places"]).include?(camp)
      row
    end

    def endpoint?(row)
      return false unless row.is_a?(Hash) && row["map_id"].is_a?(Integer)
      touch = row["interact"]
      pose = row["arrival"]
      touch.is_a?(Array) && touch.length == 3 && touch.all? { |n| n.is_a?(Integer) } &&
        pose.is_a?(Array) && pose.length == 3 && pose.all? { |n| n.is_a?(Integer) } &&
        [touch, pose].all? { |r| r[0] >= 0 && r[1] >= 0 && DIRECTIONS.include?(r[2]) }
    end

    def present?(endpoint)
      @player_at.call == [endpoint.fetch("map_id"), *endpoint.fetch("interact")]
    end

    def pair_identity(row)
      maps = %w[village camp].map do |side|
        endpoint = row.fetch(side)
        id = endpoint.fetch("map_id")
        map = @port.bind(id)
        sha = map && map["map_sha256"]
        return nil unless sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/)
        [id, endpoint.fetch("interact").dup.freeze, endpoint.fetch("arrival").dup.freeze, sha.dup.freeze].freeze
      end
      [row.fetch("proof").to_s.dup.freeze, *maps].freeze
    end

    def move(key, from, to)
      return :busy if @pending || @confirming || @dispatching
      @dispatching = true
      trip = nil
      begin
        if to == "village" && @village_return_allowed && @village_return_allowed.call != true
          return :exiled
        end
        row = verified_pair(key)
        return :blocked unless row && present?(row.fetch(from))
        origin, endpoint = row.values_at(from, to)
        pose = [endpoint.fetch("map_id"), *endpoint.fetch("arrival")].freeze
        identity = pair_identity(row)
        return :blocked unless identity && @can_arrive.call(*pose, :dry_safe) == true
        if from == "village"
          return_pose = [origin.fetch("map_id"), *origin.fetch("arrival")].freeze
          return :blocked unless @can_arrive.call(*return_pose, :dry_safe) == true && eligible?(key)
        elsif @village_return_allowed && @village_return_allowed.call != true
          return :exiled
        end
        current_pair = verified_pair(key)
        return :blocked unless current_pair && pair_identity(current_pair) == identity &&
                               present?(current_pair.fetch(from))
        @last_arrival = nil
        ticket = Object.new.freeze
        trip = [ticket, key, to, pose, identity].freeze
        @pending = trip
        return :scheduled if @schedule_transfer.call(*pose, ticket: ticket) == true
        @pending = nil if @pending.equal?(trip)
        :blocked
      rescue StandardError
        @pending = nil if trip && @pending.equal?(trip)
        raise
      ensure
        @dispatching = false
      end
    end
  end
end
