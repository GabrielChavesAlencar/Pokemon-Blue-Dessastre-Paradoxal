# frozen_string_literal: true
require_relative "runtime_events"

module Hisui
  # Concrete Blue battle calls scoped to a future verified Hisui map. Exact
  # forms and roster data still require an independent binding; no fallback
  # to a base species or another region's trainer type is allowed.
  class BlueBattles
    def initialize(port:, binding_for_species:, binding_for_trainer_type:, permit:, exact_trainer: nil, with_battle_audio: nil)
      @port, @find_species, @find_type, @permit = port, binding_for_species, binding_for_trainer_type, permit
      @exact_trainer, @with_battle_audio = exact_trainer, with_battle_audio
      @busy = false
    end

    def species_for(token)
      return nil unless token && defined?(GameData::Species)
      row = @find_species.call(token.to_s)
      return nil unless row.is_a?(Hash) && row["verified"] == true && row["token"] == token.to_s &&
                        row["native"].is_a?(Symbol) && row["base"].is_a?(Symbol) &&
                        row["form"].is_a?(Integer) && row["form"] >= 0
      data = GameData::Species.get(row.fetch("native"))
      return nil unless data && data.id == row["native"] && data.species == row["base"] &&
                        data.form == row["form"]
      row
    rescue ArgumentError, KeyError
      nil
    end

    # Callback supplied to StepRuntime. Caller must already have made a regional
    # step decision and scoped this call to the current MapID and state.
    def launch_wild(species_row, level, encounter)
      return false unless permitted?(:wild, encounter) && defined?(WildBattle)
      return false unless encounter.is_a?(Hash) && encounter[:region] == REGION && encounter[:kind] == :wild &&
                          encounter[:level] == level && species_row == species_for(encounter[:species])
      pokemon = native_pokemon(species_row, level)
      return false unless pokemon
      @busy = true
      begin
        with_native_audio(:wild) do
          setBattleRule("single")
          WildBattle.start_core(pokemon)
          true
        end
      ensure
        @busy = false
      end
    end

    # Only single-round ordinary trainer rows go here. Nobles, alpha encounters,
    # special story fights or Volo's chained encounter require separate handlers.
    def launch_trainer(fight)
      return :blocked unless fight.is_a?(Hash) && fight["kind"] == "trainer" &&
                             permitted?(:trainer, fight) && defined?(TrainerBattle) && defined?(NPCTrainer)
      teams = fight["teams"]
      return :blocked unless teams.is_a?(Array) && teams.size == 1 &&
                             teams[0].is_a?(Array) && teams[0].length.between?(1, 6)
      profile = trainer_profile(fight)
      return :unbound_type unless profile
      party = teams[0].map do |entry|
        next nil unless entry.is_a?(Hash) && (entry.keys - %w[species level]).empty?
        native_pokemon(species_for(entry["species"]), entry["level"])
      end
      return :unbound_roster if party.any?(&:nil?)
      opponent = NPCTrainer.new(profile.fetch(:name), profile.fetch(:type))
      opponent.party.replace(party)
      @busy = true
      begin
        with_native_audio(:trainer) do
          setBattleRule("single")
          result = TrainerBattle.start_core(opponent)
          result == 1 ? :win : :retry
        end
      ensure
        @busy = false
      end
    end

    private

    def with_native_audio(kind, &battle)
      @with_battle_audio ? @with_battle_audio.call(kind, &battle) : battle.call
    end

    def trainer_profile(fight)
      row = @exact_trainer ? @exact_trainer.call(fight.fetch("key")) : nil
      unless @exact_trainer
        # The combined rival label is never shown as an opponent's name.
        return nil if fight["trainer"] == "Rei ou Akari"
        row = {type: @find_type.call(fight.fetch("key")), name: fight.fetch("trainer")}
      end
      return nil unless row.is_a?(Hash) && row[:type].is_a?(Symbol) &&
                        row[:name].is_a?(String) && !row[:name].empty? && defined?(GameData::TrainerType)
      return nil unless GameData::TrainerType.get(row[:type])&.id == row[:type]
      row
    rescue ArgumentError, KeyError
      nil
    end

    def permitted?(kind, row)
      return false if @busy || !$game_map || !$player || $player.able_pokemon_count < 1
      id = $game_map.map_id
      @port.bind(id) && @permit.call(id, kind, row) == true
    end

    def native_pokemon(row, level)
      return nil unless row.is_a?(Hash) && level.is_a?(Integer) && level.between?(1, 100) && defined?(Pokemon)
      mon = Pokemon.new(row.fetch("native"), level)
      return nil unless mon.species == row.fetch("base") && mon.form == row.fetch("form")
      mon
    end
  end
end
