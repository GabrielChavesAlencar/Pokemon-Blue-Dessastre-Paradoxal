# Gate only these approved province edge actions; do not affect the rest of Paldea.
module PaldeaKofuTransit
  H=PaldeaTreasureHunt
  EDGES={
    city_to_asado:[8006,[1,39],"Paldea: Cascarrafa road to Asado [QA]"],
    asado_to_city:[8034,[80,31],"Paldea: Asado road to Cascarrafa [QA]"],
    asado_to_port:[8034,[1,22],"Paldea: Asado road to Porto Marinada [QA]"],
    port_to_asado:[8007,[52,16],"Paldea: Porto Marinada road to Asado [QA]"],
  }.freeze

  def self.guard?(id,event,edge)
    spec=EDGES[edge]
    spec && $game_map&.map_id==spec[0] && H::F.owner?($game_map,event,id,spec[2]) &&
      [$game_player.x,$game_player.y]==spec[1] && H.briefed?($PokemonGlobal)
  end
end
