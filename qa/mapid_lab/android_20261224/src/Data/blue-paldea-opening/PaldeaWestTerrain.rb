# Candidate only; call from a verified QA activation, after data registration.
module PaldeaWestTerrain
  ROLE=:MapIDPrairie
  NUMBER=241
  MAPS=[8018,8034].freeze
  module_function
  def valid?(tag)
    tag && tag.id==ROLE && tag.id_number==NUMBER && tag.land_wild_encounters &&
      !tag.shows_grass_rustle && !tag.deep_bush && !tag.can_surf && !tag.ice && !tag.ledge
  end
  def plan(registry)
    symbol=registry.try_get(ROLE)
    symbol=nil if symbol && symbol.id == :None && symbol.id_number == 0
    number=registry.try_get(NUMBER)
    # Some registries return their neutral tag for missing numeric indexes.
    number=nil if number && number.id_number == 0
    return :register if symbol.nil? && number.nil?
    return :reuse if valid?(symbol) && symbol.equal?(number)
    :conflict
  end
  def activate!(registry, approved_copy:)
    return false unless approved_copy.equal?(true)
    decision=plan(registry)
    return false if decision==:conflict
    registry.register(id: ROLE, id_number: NUMBER, land_wild_encounters: true) if decision==:register
    plan(registry)==:reuse
  end
  def authored_cell?(mid, tag)
    MAPS.include?(mid) && !!valid?(tag)
  end
end
