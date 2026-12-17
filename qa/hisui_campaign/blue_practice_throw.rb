# frozen_string_literal: true

module Hisui
  # QA-only tutorial input. The host owns the actual cursor, animation and
  # hit proof; this class never creates a Pokémon or changes the real bag.
  class BluePracticeThrow
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(target:, deliver:, verify_input:, play_throw:, verify_result:)
      @target, @deliver = target, deliver
      @verify_input, @play_throw, @verify_result = verify_input, play_throw, verify_result
      @pending = nil
    end

    def request(map_id:, event_id:, input:)
      return :busy if @pending
      row = @target.call(map_id, event_id)
      return :unbound unless row && row["proof"].is_a?(String) && row["proof"].match?(SHA) &&
                             row["species"].is_a?(String)
      return :blocked unless @verify_input.call(input, row) == true
      ticket = Object.new.freeze
      @pending = [ticket, map_id, event_id, row["proof"].dup.freeze, row["species"].dup.freeze].freeze
      return :scheduled if @play_throw.call(ticket, row) == true
      @pending = nil
      :blocked
    rescue StandardError
      @pending = nil
      raise
    end

    def resolved(ticket:, evidence:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      _, map_id, event_id, target_proof, target_species = @pending
      # A matched result ends this attempt even if the host's proof is
      # incomplete. It must not lock the cursor or spend a tutorial ball.
      clear_pending
      row = @target.call(map_id, event_id)
      return :blocked unless row && row["proof"] == target_proof && row["species"] == target_species
      return :blocked unless evidence.is_a?(Hash) &&
                             evidence.values_at("map_id", "event_id", "species") == [map_id, event_id, row["species"]] &&
                             [true, false].include?(evidence["hit"]) && evidence["proof"].to_s.match?(SHA) &&
                             @verify_result.call(ticket, row, evidence) == true
      @deliver.call(map_id, event_id, ticket, evidence["hit"], evidence["proof"])
    end

    def cancelled(ticket:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      clear_pending
      :cancelled
    end

    def clear_pending
      @pending = nil
    end
  end
end
