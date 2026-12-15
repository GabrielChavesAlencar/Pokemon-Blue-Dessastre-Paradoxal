module PaldeaOpeningSouthRoad
  L=PaldeaOpeningLighthouse
  F=L::F
  LABELS={8028=>["Paldea: north road after lighthouse [QA]"],
          8012=>["Paldea: south road back to Poco Path [QA]","Paldea: town road to Los Platos [QA]"],
          8001=>["Paldea: Los Platos road to Area One [QA]"]}.transform_values(&:freeze).freeze
  def self.ready?(global,map,event,id)
    return false unless map && LABELS.fetch(map.map_id,[]).any? { |name| F.owner?(map,event,id,name) }
    L.viewed?(global)
  end
  def self.on_gate?(id,event)
    return true if ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Encontre Nemona no mirante do farol antes de seguir viagem.")
    false
  end
end
