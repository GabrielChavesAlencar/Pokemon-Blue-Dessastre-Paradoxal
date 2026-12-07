# Detached selected-memory-session preflight, not a Game or save-file hook.
require_relative "kalos_mountain_dex_migration_plan"

module MountainDexLoaderQA
  def self.prepare(save:, layout:, active_bytes:, cached_table:, verified_table:, registration:)
    error = MountainDexMigrationQA::Refused
    unless active_bytes.instance_of?(String) &&
           Digest::SHA256.hexdigest(active_bytes) == MountainDexMigrationQA::Layout::APPEND_SHA &&
           cached_table.equal?(verified_table) && cached_table.instance_of?(Array) &&
           cached_table.frozen?
      raise error, "candidate regional table was not already verified and mounted in memory"
    end
    unless save.instance_of?(Hash) && SaveData.valid?(save)
      raise error, "save-value class validation failed before the stock callbacks"
    end
    targets = registration.select { |entry| [:player, :global_metadata].include?(entry.id) }
    unless targets.map(&:id) == [:player, :global_metadata] && targets.none?(&:loaded?)
      raise error, "stock loader would skip or reorder the selected profile bindings"
    end
    player, global = save.values_at(:player, :global_metadata)
    dex = player&.pokedex
    unless player.instance_of?(Player) && global.instance_of?(PokemonGlobalMetadata) &&
           dex.instance_of?(Player::Pokedex)
      raise error, "unexpected profile owners"
    end
    seen = dex.instance_variable_get(:@seen)
    unless seen.instance_of?(Hash) && !seen.default_proc &&
           seen.all? { |s, flag| s.instance_of?(Symbol) && (flag.equal?(true) || flag.equal?(false)) }
      raise error, "invalid seen-cache data"
    end
    result = MountainDexMigrationQA.plan(
      layout: layout, unlocked: dex.instance_variable_get(:@unlocked_dexes),
      cursors: global.pokedexIndex, selected: global.pokedexDex
    )
    return save if result[:status] == :already_current

    # Only the three synthetic owners and changed arrays are copied. No native
    # loader has published global objects yet. No disk/profile I/O is involved.
    candidate_player, candidate_dex, candidate_global = player.dup, dex.dup, global.dup
    candidate_dex.instance_variable_set(:@unlocked_dexes, result.fetch(:unlocked))
    candidate_player.instance_variable_set(:@pokedex, candidate_dex)
    candidate_global.pokedexIndex = result.fetch(:cursors)
    candidate_global.pokedexDex = result.fetch(:selected)
    # Exact current table cache is already present and read-only, so this
    # recomputation affects only the candidate Dex, not external state.
    candidate_dex.refresh_accessible_dexes
    unless !candidate_dex.unlocked?(layout.old_regional_count) &&
           !candidate_dex.accessible_dexes.include?(layout.old_regional_count)
      raise error, "a newly migrated profile unexpectedly exposes Mountain"
    end
    save.merge(player: candidate_player, global_metadata: candidate_global)
  end
end
