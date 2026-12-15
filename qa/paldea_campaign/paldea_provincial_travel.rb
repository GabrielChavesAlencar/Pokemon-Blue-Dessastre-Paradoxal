# Provincial travel follows the public roads only after the Academy briefing.
module PaldeaProvincialTravel
  H=PaldeaTreasureHunt
  GATES={
    west: [8002,[1,50],"Paldea: west road from Mesagoza [QA]"],
    east: [8002,[98,46],"Paldea: east road from Mesagoza [QA]"],
    west_return: [8013,[64,30],"Paldea: return from South Province Area Two [QA]"],
    east_return: [8014,[3,25],"Paldea: return from South Province Area Three [QA]"],
    cortondo: [8013,[5,13],"Paldea: road to Cortondo [QA]"],
    cortondo_return: [8003,[67,26],"Paldea: road back from Cortondo [QA]"],
  }.freeze

  def self.eligible?(global,map,event,id,player,key)
    row=GATES[key]
    return false unless row && map && map.map_id==row[0] &&
      H::F.owner?(map,event,id,row[2]) && H::T.at?(player,row[1])
    H.briefed?(global)
  end

  def self.on_gate?(id,event,key)
    return true if eligible?($PokemonGlobal,$game_map,event,id,$game_player,key)
    row=GATES[key]
    if row && $game_map && $game_map.map_id==row[0] && H::F.owner?($game_map,event,id,row[2])
      pbMessage("Conclua a apresentação da Caça ao Tesouro na Academia antes de seguir.")
    end
    false
  end
end
