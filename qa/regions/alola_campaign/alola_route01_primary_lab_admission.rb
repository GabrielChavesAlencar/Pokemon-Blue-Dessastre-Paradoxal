# frozen_string_literal: true
require_relative "alola_iki_festival"

# Gate for the authored Route 1B facade, never an installer or transfer.
# The runtime must provide the active save's records and actual bag.
module BlueAlolaPrimaryLabAdmission
  ROUTE=6010
  LAB=6031
  DOOR=[53,54].freeze
  APPROACH=[53,55].freeze
  Z_POWER_RING=:ZPOWERRING
  F=AlolaIkiFestival
  OWNER_KEYS=%w[owner edition starter].freeze

  def self.allowed?(journey:, victory:, reward:, inventory:)
    return false unless [journey,victory,reward,inventory].all? { |row| row.is_a?(Hash) }
    return false unless victory.size==5 && victory["key"]==F::MATCH && victory["stage"]=="won" &&
      F::EDITIONS.include?(victory["edition"]) && F::PARTNER.key?(victory["starter"])
    return false unless OWNER_KEYS.all? { |key| victory[key].is_a?(String) && !victory[key].empty? } &&
      %w[owner edition].all? { |key| journey[key]==victory[key] }
    return false unless reward==victory.merge("stage"=>"ring_delivered")
    inventory[Z_POWER_RING]==1 && inventory.fetch(F::STONE,0)==0
  end
end
