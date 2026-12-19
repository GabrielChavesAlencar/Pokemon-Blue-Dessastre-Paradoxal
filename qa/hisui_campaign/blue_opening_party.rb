# frozen_string_literal: true
require_relative "opening_native_port"

module Hisui
  # Concrete Blue/Essentials bridge, only for a future reviewed Hisui event.
  # No hooks and no save-file writes. Essentials serializes party and
  # PokemonGlobal together when the player later saves by normal means.
  class BlueOpeningParty
    SLOT = :@blue_hisui_opening_v1
    KEY = "hs01-permanent-starter".freeze
    LEVEL = 5
    SPECIES = { rowlet: :ROWLET, cyndaquil: :CYNDAQUIL, oshawott: :OSHAWOTT }.freeze

    # permit is a trusted predicate that verifies the current Hisui MapID,
    # event identity, native position and scope against the published QA list.
    def initialize(permit:)
      @permit = permit
      @busy = false
    end

    def grant(region, key, choice)
      return :blocked if @busy
      @busy = true
      begin
        grant_once(region, key, choice)
      ensure
        @busy = false
      end
    end

    private

    def grant_once(region, key, choice)
      native = SPECIES[choice]
      return :blocked unless region == REGION && key == KEY && native && @permit.call == true
      player, global = $player, $PokemonGlobal
      return :blocked if !global || !player ||
                         !player.respond_to?(:party_full?) || !player.respond_to?(:party)
      party = player.party
      return :blocked unless party.is_a?(Array)
      previous = global.instance_variable_get(SLOT)
      return :state_invalid unless previous.nil? || previous.is_a?(Hash)
      prior = previous && previous["starter_grant"]
      if prior
        return :state_invalid unless prior.is_a?(Hash) && prior["stamp"] == KEY &&
                                      prior["level"] == LEVEL && SPECIES.values.any? { |id| id.to_s == prior["species"] }
        return prior["species"] == native.to_s ? :already_applied_same_species : :conflicting_starter
      end
      return :party_full if player.party_full?
      return :unbound_species unless defined?(GameData::Species) && defined?(Pokemon)
      begin
        form = GameData::Species.get(native)
        return :unbound_species unless form && form.respond_to?(:id) && form.id == native
      rescue ArgumentError, KeyError
        return :unbound_species
      end

      mon = nil
      committed = false
      begin
        mon = Pokemon.new(native, LEVEL)
        return :blocked unless current_party?(player, global, party, previous)
        return :not_granted unless pbAddPokemonSilent(mon, LEVEL, false) &&
                                   party.any? { |existing| existing.equal?(mon) }
        # The native add can run hooks. Do not stamp a new player or replace
        # a checkpoint another hook updated while the addition was underway.
        return :blocked unless current_party?(player, global, party, previous)
        next_record = (previous || {}).dup
        next_record["starter_grant"] = {"stamp" => KEY, "species" => native.to_s, "level" => LEVEL}.freeze
        global.instance_variable_set(SLOT, next_record)
        committed = true
        :applied
      ensure
        # Remove ONLY this newly created object if the host returned a partial
        # addition; do not touch an existing Pokémon of the same species.
        party.delete_if { |existing| existing.equal?(mon) } if mon && !committed
      end
    end

    def current_party?(player, global, party, previous)
      @permit.call == true && $player.equal?(player) && $PokemonGlobal.equal?(global) &&
        player.party.equal?(party) && global.instance_variable_get(SLOT).equal?(previous) &&
        (previous.nil? || previous["starter_grant"].nil?)
    end
  end
end
