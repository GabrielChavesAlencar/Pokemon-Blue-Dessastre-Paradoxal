# Three bounded passages on the northbound approach, independent of the battle.
module PaldeaOpeningNorthRoad
  L=PaldeaOpeningLosPlatos
  F=L::F
  LABELS={
    8001=>["Paldea: Los Platos north path [QA]"].freeze,
    8012=>["Paldea: return to Los Platos north edge [QA]",
           "Paldea: round the south Center toward the bridge [QA]",
           "Paldea: return around the south Center [QA]"].freeze
  }.freeze

  def self.ready?(global,map,event,id)
    return false unless map && LABELS.fetch(map.map_id,[]).any? { |name| F.owner?(map,event,id,name) }
    L.visited?(global)
  end

  def self.on_road?(id,event)
    return true if ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Passe primeiro no Centro Pokémon de Los Platos.")
    false
  end

  def self.around_center?(id,event)
    ready?($PokemonGlobal,$game_map,event,id) &&
      pbMessage("Contornar o Centro Pokémon para seguir pela trilha?",["Sim","Não"],2)==0
  end
end
