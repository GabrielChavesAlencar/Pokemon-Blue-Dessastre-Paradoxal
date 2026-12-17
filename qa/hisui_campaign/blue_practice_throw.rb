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
      return :busy if @pending || @requesting || @resolving
      @requesting = true
      ticket = nil
      begin
        row = @target.call(map_id, event_id)
        return :unbound unless row && row["proof"].is_a?(String) && row["proof"].match?(SHA) &&
                               row["species"].is_a?(String)
        proof, species = row.values_at("proof", "species").map { |value| value.dup.freeze }
        return :blocked unless @verify_input.call(input, row) == true
        live = @target.call(map_id, event_id)
        return :blocked unless live && live.values_at("proof", "species") == [proof, species]
        ticket = Object.new.freeze
        @pending = [ticket, map_id, event_id, proof, species].freeze
        return :scheduled if @play_throw.call(ticket, live) == true
        clear_pending if @pending&.first&.equal?(ticket)
        :blocked
      rescue StandardError
        clear_pending if ticket && @pending&.first&.equal?(ticket)
        raise
      ensure
        @requesting = false
      end
    end

    def resolved(ticket:, evidence:)
      return :unbound unless @pending && @pending.first.equal?(ticket)
      _, map_id, event_id, target_proof, target_species = @pending
      # Consume only this attempt and prevent a second throw while verification
      # or delivery calls back into the host.
      clear_pending
      @resolving = true
      begin
        row = @target.call(map_id, event_id)
        return :blocked unless row && row.values_at("proof", "species") == [target_proof, target_species]
        return :blocked unless evidence.is_a?(Hash) &&
                               evidence.values_at("map_id", "event_id", "species") == [map_id, event_id, target_species]
        hit, raw_proof = evidence.values_at("hit", "proof")
        return :blocked unless [true, false].include?(hit) && raw_proof.is_a?(String) && raw_proof.match?(SHA)
        proof = raw_proof.dup.freeze
        return :blocked unless @verify_result.call(ticket, row, evidence) == true &&
                               evidence.values_at("hit", "proof") == [hit, proof]
        live = @target.call(map_id, event_id)
        return :blocked unless live && live.values_at("proof", "species") == [target_proof, target_species]
        @deliver.call(map_id, event_id, ticket, hit, proof)
      ensure
        @resolving = false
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
  end
end
