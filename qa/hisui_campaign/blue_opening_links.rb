# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # Both directions must have proven thresholds and safe landings. Scheduling
  # a transfer alone cannot count as an arrival or advance the story.
  class BlueOpeningLinks
    PAIRS = {
      "wallflower-quarters" => ["hisui:jubilife_coast_village", "hisui:your_quarters", :wallflower],
      "morning-galaxy" => ["hisui:jubilife_coast_village", "hisui:galaxy_hall_1f", :morning]
    }.freeze
    PHASES = %i[unstarted arrival laventon arc_phone practice practice_complete jubilife wallflower
                quarters morning entry_trial starter_choice starter_chosen].freeze
    DIRECTIONS = [2, 4, 6, 8].freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, base_digest:, pairs:, opening_phase:, player_pose:, event_at:,
                   attest_pair:, dry_safe:, enqueue:, register_quarters_arrival:)
      @port, @base_digest, @pairs = port, base_digest, pairs
      @opening_phase, @player_pose, @event_at = opening_phase, player_pose, event_at
      @attest_pair, @dry_safe, @enqueue = attest_pair, dry_safe, enqueue
      @register_quarters_arrival = register_quarters_arrival
      @pending = nil
    end

    def ready?
      !endpoints.nil?
    end

    def endpoints
      routes = {}
      occupied = {}
      PAIRS.each_key do |key|
        pair = verified_pair(key)
        return nil unless pair
        pair.each do |row|
          id = row.fetch("map_id")
          event = row.fetch("door_event_id")
          coordinate = [id, *row.fetch("threshold").first(2)]
          return nil if routes.key?([id, event]) || occupied[coordinate]
          occupied[coordinate] = true
          routes[[id, event].freeze] = [key, row].freeze
        end
      end
      routes.freeze
    end

    def door_key(map_id, event_id)
      endpoints&.dig([map_id, event_id], 0)
    end

    def cross(key:, map_id:, event_id:)
      return :busy if @pending
      pair = verified_pair(key)
      return :unbound unless pair
      i = pair.index { |endpoint| endpoint["map_id"] == map_id && endpoint["door_event_id"] == event_id }
      return :unbound unless i
      origin, target = pair.fetch(i), pair.fetch(1 - i)
      # Never trap the player inside due to a story flag or a reopened QA save.
      if i.zero?
        phase = PHASES.index(@opening_phase.call)
        return :not_ready unless phase && phase >= PHASES.index(PAIRS.fetch(key).last)
      end
      return :blocked unless @event_at.call == [map_id, event_id] &&
                             @player_pose.call == [map_id, *origin.fetch("threshold")]
      ticket = Object.new.freeze
      expected = [target["map_id"], *target.fetch("landing")].freeze
      @pending = [ticket, key, i, expected, pair_identity(key, pair)].freeze
      unless @enqueue.call(ticket, *expected) == true
        @pending = nil
        return :blocked
      end
      :scheduled
    rescue StandardError
      @pending = nil
      raise
    end

    def arrived(ticket:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      _, key, i, expected, identity = @pending
      @pending = nil
      pair = verified_pair(key)
      return :blocked unless pair && pair_identity(key, pair) == identity && @player_pose.call == expected
      return :arrived unless i.zero? && key == "wallflower-quarters" && @opening_phase.call == :wallflower
      result = @register_quarters_arrival.call(expected, ticket)
      result == :advanced ? :arrived : :opening_receipt_required
    end

    def cancelled(ticket:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      @pending = nil
      :cancelled
    end

    def clear_pending
      @pending = nil
    end

    private

    # Capture the reviewed endpoints at scheduling time. Matching coordinates
    # alone cannot acknowledge a transfer after one candidate map was replaced.
    def pair_identity(key, ends)
      proof = @pairs.fetch(key).fetch("proof").dup.freeze
      endpoints = ends.map do |row|
        [row.fetch("map_id"), row.fetch("door_event_id"), row.fetch("stable_key").dup.freeze,
         row.fetch("map_sha256").dup.freeze, row.fetch("threshold").dup.freeze,
         row.fetch("landing").dup.freeze].freeze
      end
      [proof, endpoints.freeze].freeze
    end

    def verified_pair(key)
      stable_keys = PAIRS[key]
      row = @pairs[key] if stable_keys
      return nil unless row.is_a?(Hash) && @base_digest.to_s.match?(SHA) && row["base_digest"] == @base_digest &&
                        row["owner"] == REGION && row["reciprocal"] == true && row["proof"].to_s.match?(SHA)
      ends = row.values_at("exterior", "interior")
      return nil unless ends.each_with_index.all? { |endpt, i| endpoint?(endpt, stable_keys[i]) } &&
                        ends[0]["map_id"] != ends[1]["map_id"] && @attest_pair.call(key, row) == true
      ends
    end

    def endpoint?(row, stable_key)
      return false unless row.is_a?(Hash) && row["stable_key"] == stable_key &&
                          row["door_event_id"].is_a?(Integer) && row["door_event_id"].positive? &&
                          row["map_sha256"].to_s.match?(SHA)
      id = row["map_id"]
      context = @port.bind(id)
      return false unless context && context["map_sha256"] == row["map_sha256"]
      threshold, landing = row.values_at("threshold", "landing")
      valid_poses = [threshold, landing].all? do |pose|
        pose.is_a?(Array) && pose.size == 3 &&
          pose[0, 2].all? { |n| n.is_a?(Integer) && n >= 0 } && DIRECTIONS.include?(pose[2])
      end
      return false unless valid_poses
      # A landing on the active threshold can bounce into the return transfer.
      threshold[0, 2] != landing[0, 2] && @dry_safe.call(id, *landing) == true
    end
  end

  class BlueFirstVolo
    def initialize(port:, battle:, witness:)
      @port, @battle, @witness = port, battle, witness
    end

    def story_handlers(fallback)
      fallback.merge("battle" => lambda do |args|
        if args[:mission] == 2 && args[:key] == "first-volo"
          battle_evidence(args)
        else
          fallback["battle"]&.call(args)
        end
      end).freeze
    end

    private

    def battle_evidence(args)
      return nil unless args[:place] == "jubilife-front-gate" && args[:actor] == "Volo" &&
                        args[:battle_key] == "volo-togepi" && @port.progress.starter &&
                        @port.progress.fact?("starter") && !@port.progress.fact?("volo-togepi")
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "trainer", "kind", "mission") ==
                        ["volo_entry", "Volo", "trainer", 2] &&
                        fight["teams"] == [[{"species" => "TOGEPI", "level" => 5}]] &&
                        @witness.call(args[:map_id], args[:event_id], args[:place]) == true
      return nil unless @battle.launch_trainer(fight) == :win
      {"outcome" => "win", "battle" => "volo-togepi"}.freeze
    end
  end
end
