# frozen_string_literal: true
require_relative "blue_opening_party"

module Hisui
  # Scoped, in-memory save adapter. The engine already serializes PokemonGlobal.
  # Does not select, open or copy any personal save file.
  class BlueOpeningState
    SLOT = BlueOpeningParty::SLOT
    SCHEMA = "blue-hisui-opening-container-v1".freeze

    def initialize(catalog:, scope:)
      @catalog, @scope = catalog, scope
    end

    def load_session
      return [:out_of_scope, nil, nil] unless @scope.call == true && $PokemonGlobal
      global = $PokemonGlobal
      raw = global.instance_variable_get(SLOT)
      opening = Opening.new
      progress = Progress.new(@catalog)
      if raw.nil?
        return [:out_of_scope, nil, nil] unless checkpoint_current?(global, raw)
        return [:new, opening, progress, nil]
      end
      # The starter grant can exist briefly before the first full write,
      # but it is not a restorable checkpoint on its own.
      return [:invalid, nil, nil] unless complete_record?(raw)
      return [:invalid, nil, nil] unless opening.restore_regional_record(raw["opening"]) == :restored
      return [:invalid, nil, nil] unless progress.restore_regional_snapshot(raw["campaign"]) == :restored
      grant = raw["starter_grant"]
      if grant
        chosen = BlueOpeningParty::SPECIES.find { |_, native| native.to_s == grant["species"] }&.first
        return [:invalid, nil, nil] unless chosen && grant["stamp"] == BlueOpeningParty::KEY &&
                                           grant["level"] == BlueOpeningParty::LEVEL
        phase = opening.snapshot.fetch(:phase)
        # An interrupted native event can leave the one-time in-memory receipt
        # ahead of the tutorial. Recover only from the exact eligible phase.
        if phase == :starter_choice
          opening.choose_starter(chosen)
        elsif phase != :starter_chosen || opening.snapshot.fetch(:starter) != chosen
          return [:invalid, nil, nil]
        end
        adopted = progress.recover_opening(opening.snapshot)
        return [:invalid, nil, nil] unless %i[opening_adopted already_applied].include?(adopted)
      elsif opening.snapshot.fetch(:phase) == :starter_chosen || progress.starter
        return [:invalid, nil, nil]
      end
      return [:out_of_scope, nil, nil] unless checkpoint_current?(global, raw)
      [:restored, opening, progress, raw["research"]]
    end

    def persist(opening:, progress:, research: nil)
      return :out_of_scope unless @scope.call == true && $PokemonGlobal
      global = $PokemonGlobal
      old = global.instance_variable_get(SLOT)
      return :invalid unless old.nil? || complete_record?(old) || starter_only_record?(old)
      next_record = (old || {}).dup
      opening_data = opening.regional_record
      campaign_data = progress.regional_snapshot
      if opening_data["phase"].to_s == "starter_chosen"
        wanted = BlueOpeningParty::SPECIES[opening_data["starter"]]
        receipt = next_record["starter_grant"]
        unless wanted && receipt && receipt["species"] == wanted.to_s &&
               receipt["stamp"] == BlueOpeningParty::KEY && receipt["level"] == BlueOpeningParty::LEVEL &&
               campaign_data["starter"] == wanted.to_s
          return :handoff_pending
        end
      end
      next_record["schema"] = SCHEMA
      next_record["opening"] = opening_data
      next_record["campaign"] = campaign_data
      next_record["research"] = research unless research.nil?
      # Do not replace another callback's receipt or a different live session.
      return :out_of_scope unless checkpoint_current?(global, old)
      global.instance_variable_set(SLOT, next_record)
      :persisted_in_memory
    end

    private

    def checkpoint_current?(global, previous)
      @scope.call == true && $PokemonGlobal.equal?(global) &&
        global.instance_variable_get(SLOT).equal?(previous)
    end

    def complete_record?(value)
      return false unless value.is_a?(Hash) && value["schema"] == SCHEMA &&
                          value["opening"].is_a?(Hash) && value["campaign"].is_a?(Hash)
      return false if value.keys.any? { |key| !%w[schema opening campaign starter_grant research].include?(key) }
      (!value.key?("starter_grant") || value["starter_grant"].is_a?(Hash)) &&
        (!value.key?("research") || value["research"].is_a?(Hash))
    end

    def starter_only_record?(value)
      value.is_a?(Hash) && value.keys == ["starter_grant"] && value["starter_grant"].is_a?(Hash)
    end
  end
end
