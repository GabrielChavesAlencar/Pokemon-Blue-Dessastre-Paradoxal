# frozen_string_literal: true
require_relative "alola_iki_festival"

# Bind the existing Iki festival contract to the two persisted opening records.
# The caller must supply the current save's records, not an external snapshot.
# This layer does not start battles, remove the stone or change a save.
module BlueAlolaPrimaryFestivalAdmission
  F=AlolaIkiFestival
  FIRST_HAU="alola:usum:route_01:first_hau".freeze
  HANDOFF="alola:usum:mahalo:sparkling_stone".freeze
  CONTEXT=%w[owner edition starter].freeze
  HAU_KEYS=(CONTEXT+%w[key outcome]).sort.freeze
  REPORT_KEYS=(CONTEXT+%w[key stage]).sort.freeze

  def self.build(journey:, hau:, report:, presented_report:, inventory:)
    return nil unless journey.is_a?(Hash) && hau.is_a?(Hash) && report.is_a?(Hash) &&
      report.equal?(presented_report) && (HAU_KEYS-hau.keys).empty? && hau.size==HAU_KEYS.size &&
      (REPORT_KEYS-report.keys).empty? && report.size==REPORT_KEYS.size
    return nil unless hau["key"]==FIRST_HAU && hau["outcome"]=="win" &&
      report["key"]==HANDOFF && report["stage"]=="reported" &&
      CONTEXT.all? { |key| hau[key].is_a?(String) && !hau[key].empty? && report[key]==hau[key] } &&
      %w[owner edition].all? { |key| journey[key]==hau[key] } &&
      F::EDITIONS.include?(hau["edition"]) && F::PARTNER.key?(hau["starter"])
    return nil unless inventory.is_a?(Hash) && inventory[F::STONE]==1 && !inventory.key?(F::RING)
    F.new(owner:hau["owner"], edition:hau["edition"], starter:hau["starter"],
      handoff:presented_report, authentic_handoff:report)
  end
end
