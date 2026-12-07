# frozen_string_literal: true

require_relative "alola_starter_transaction"

# Small synchronous adapter for the eventual R01 map event. Holds no references
# to unrelated regions or global slots. The caller supplies the event/session
# context and the engine's party and campaign objects from the same save.
module AlolaStarterDelivery
  RECEIPT_IVAR = :@blue_alola_r01_starter_receipt
  LEVEL = 5

  def self.give(campaign:, party:, context:, choice:, build:)
    return :invalid_session unless campaign && party.is_a?(Array) && !party.frozen? && !campaign.frozen?
    return :busy if @busy
    @busy = true
    begin
      had_receipt = campaign.instance_variable_defined?(RECEIPT_IVAR)
      old_receipt = campaign.instance_variable_get(RECEIPT_IVAR)
      status, delta = AlolaStarterTransaction.plan(**context.merge(
        :party_size => party.length, :receipt => old_receipt, :choice => choice))
      return status unless status == :grant

      before = party.dup
      begin
        pokemon = build.call(delta.fetch(:add_species).to_sym, LEVEL)
        if !pokemon || before.any? { |member| member.equal?(pokemon) } ||
           party.length != before.length || party.each_with_index.any? { |member, i| !member.equal?(before[i]) }
          party.replace(before)
          return :creation_failed
        end
        party << pokemon
        campaign.instance_variable_set(RECEIPT_IVAR, delta.fetch(:record_receipt))
        :granted
      rescue StandardError
        party.replace(before)
        if had_receipt
          Object.instance_method(:instance_variable_set).bind(campaign).call(RECEIPT_IVAR, old_receipt)
        elsif campaign.instance_variable_defined?(RECEIPT_IVAR)
          campaign.remove_instance_variable(RECEIPT_IVAR)
        end
        :delivery_failed
      end
    ensure
      @busy = false
    end
  end
end
