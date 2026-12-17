# frozen_string_literal: true

module Hisui
  # Explicit QA-only New Game; no menu registration or save mutation.
  class BlueOpeningStart
    DIRECTIONS = [2, 4, 6, 8].freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, base_digest:, installed:, phase:, deliver:, landing:,
                   observe_pose:, verify_landing:, authorize_fresh_launch:, enqueue:)
      @port, @base_digest, @installed, @phase, @deliver = port, base_digest, installed, phase, deliver
      @landing, @observe_pose, @verify_landing = landing, observe_pose, verify_landing
      @authorize_fresh_launch, @enqueue = authorize_fresh_launch, enqueue
      @pending = nil
    end

    def request(launch:)
      return :busy if @pending || @requesting || @arriving
      @requesting = true
      ticket = nil
      begin
        return :blocked unless @phase.call == :unstarted
        identity = reviewed_landing
        return :unbound unless identity
        return :blocked unless @authorize_fresh_launch.call(launch, @base_digest) == true
        # Authorization may yield; request only the same reviewed landing.
        return :blocked unless reviewed_landing == identity && @phase.call == :unstarted
        ticket = Object.new.freeze
        @pending = [ticket, identity].freeze
        return :scheduled if @enqueue.call(ticket, *identity.first) == true
        clear_pending if @pending&.first&.equal?(ticket)
        :blocked
      rescue StandardError
        clear_pending if ticket && @pending&.first&.equal?(ticket)
        raise
      ensure
        @requesting = false
      end
    end

    def arrived(ticket:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      _, identity = @pending
      # Consume the matched callback even if its proof is stale.
      clear_pending
      @arriving = true
      begin
        return :blocked unless @phase.call == :unstarted && reviewed_landing == identity
        return :blocked unless @observe_pose.call == identity.first && @phase.call == :unstarted
        @deliver.call(identity.first, ticket)
      ensure
        @arriving = false
      end
    end

    def cancelled(ticket:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      clear_pending
      :cancelled
    end

    def clear_pending
      @pending = nil
    end

    private

    def reviewed_landing
      row = @landing
      return nil unless row.is_a?(Hash) && row["base_digest"] == @base_digest &&
                        row["owner"] == REGION && row["stable_key"] == "hisui:jubilife_coast_village" &&
                        row["place"] == "prelude-beach" && row["proof"].to_s.match?(SHA)
      id, x, y, facing = row.values_at("map_id", "x", "y", "facing")
      scope = @port.bind(id)
      return nil unless scope && @installed.call(id) && scope["map_sha256"].to_s.match?(SHA) &&
                        scope["map_sha256"] == row["map_sha256"] &&
                        Array(scope["places"]).include?("prelude-beach") &&
                        [x, y].all? { |n| n.is_a?(Integer) && n >= 0 } && DIRECTIONS.include?(facing) &&
                        @verify_landing.call(row) == true
      [[id, x, y, facing].freeze, row["map_sha256"].dup.freeze, row["proof"].dup.freeze].freeze
    end
  end
end
