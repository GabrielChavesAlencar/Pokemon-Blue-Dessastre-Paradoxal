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
        observed = @observe_pose.call
        return :blocked unless observed == identity.first && reviewed_landing == identity &&
                               @observe_pose.call == identity.first && @phase.call == :unstarted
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
      keys = %w[map_id x y facing map_sha256 proof base_digest owner stable_key place].freeze
      reviewed = row.values_at(*keys).map { |value| value.is_a?(String) ? value.dup.freeze : value }.freeze
      id, x, y, facing, digest, proof = reviewed
      return nil unless digest.is_a?(String) && digest.match?(SHA) &&
                        [x, y].all? { |n| n.is_a?(Integer) && n >= 0 } && DIRECTIONS.include?(facing) &&
                        verified_scope?(id, digest) && @installed.call(id) == true &&
                        @verify_landing.call(row) == true &&
                        row.values_at(*keys) == reviewed && verified_scope?(id, digest)
      [[id, x, y, facing].freeze, digest, proof].freeze
    end

    def verified_scope?(id, digest)
      map = @port.bind(id)
      map && map["map_sha256"] == digest && Array(map["places"]).include?("prelude-beach")
    end
  end
end
