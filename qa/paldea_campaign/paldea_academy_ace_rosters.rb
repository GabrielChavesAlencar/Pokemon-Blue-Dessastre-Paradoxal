# Retail reference comparison is not a trusted native battle manifest.
module PaldeaAcademyAceRosters
  # Pin exact game-extraction rows after review, including both ROM edition and original
  # event selector. A guide, filename, roster resemblance or externally injected hash
  # cannot write this constant. Today no primary full roster dump is present.
  SIGNED_RETAIL_ROSTERS={}.freeze
  EDITIONS=[:Scarlet,:Violet].freeze
  FIRST=[:arven,:jacq,:dendra,:geeta].freeze

  def self.profile(kind,edition,variant)
    return nil unless EDITIONS.include?(edition) && [:first,:after_terapagos,:inspection].include?(variant)
    return nil if FIRST.include?(kind)==(variant==:inspection)
    entry=SIGNED_RETAIL_ROSTERS[[kind,edition,variant]]
    return nil unless entry.is_a?(Hash) && entry[:rows].is_a?(Array) && entry[:rows].length.between?(2,6) &&
      entry[:extract_git_sha].is_a?(String) && entry[:extract_git_sha].match?(/\A[0-9a-f]{40}\z/) &&
      entry[:extraction_row].is_a?(String) && !entry[:extraction_row].empty?
    entry
  end

  def self.selector(kind,ctx)
    return nil unless defined?(PaldeaAreaZeroFinale) && PaldeaAreaZeroFinale.respond_to?(:opening_edition)
    g=ctx[:global]
    edition=PaldeaAreaZeroFinale.opening_edition(g)
    return nil unless EDITIONS.include?(edition)
    return [edition,:inspection] unless FIRST.include?(kind)
    return nil unless defined?(PaldeaIndigoUnderdepths) && PaldeaIndigoUnderdepths.respond_to?(:state)
    indigo=PaldeaIndigoUnderdepths.state(g)
    return nil unless indigo.is_a?(Hash)
    # The alternate post-Terapagos data must be signed separately, never silently recycled.
    [edition,indigo[:caught].is_a?(Integer) ? :after_terapagos : :first]
  rescue ArgumentError,KeyError,TypeError
    nil
  end

  def self.witness(mon)
    [mon.species,mon.form,mon.level,mon.gender,mon.ability_id,mon.moves.map(&:id),
      mon.item_id,mon.tera_type,mon.shiny?,mon.nature_id,
      mon.iv.sort_by { |k,_| k.to_s },mon.ev.sort_by { |k,_| k.to_s }]
  end

  # DBK's native ReserveLastPokemon flags the ace the first time it enters command
  # phase. Supplies the actual trainer's Tera Orb; cannot affect unrelated combat.
  def self.prepare_tera!(trainer,expected)
    return false unless expected.is_a?(Hash) && expected[:tera].is_a?(Symbol) &&
      GameData::Type.exists?(expected[:tera]) && GameData::Item.try_get(:TERAORB)&.has_flag?("TeraOrb")
    ti=GameData::TrainerType.try_get(trainer.trainer_type)
    return false unless ti && ti.flags.include?("ReserveLastPokemon") &&
      trainer.items.is_a?(Array) && trainer.items==[:TERAORB] && trainer.party.length>=2
    return false unless trainer.party.all? { |pkmn| pkmn.respond_to?(:terastal_able=) } &&
      trainer.party.last.tera_type==expected[:tera]
    trainer.party.each_with_index { |pkmn,i| pkmn.terastal_able=(i==trainer.party.length-1) }
    trainer.party.last.terastal_able? &&
      trainer.party[0...-1].none?(&:terastal_able?)
  end
end
