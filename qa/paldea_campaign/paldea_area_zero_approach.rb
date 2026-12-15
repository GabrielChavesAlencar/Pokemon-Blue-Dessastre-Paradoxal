# frozen_string_literal: true
module PaldeaAreaZeroApproach
  G=PaldeaAreaZeroStoryGate

  def self.threshold?(id,event,x,y)
    return false unless $game_map && $game_map.map_id==8020 &&
      $game_player && $PokemonGlobal && event &&
      event.equal?($game_map.events[id]) &&
      event.name=="Paldea: West Three to Zero Gate [QA]" &&
      [event.x,event.y]==[x,y] && [x,y]==[45,43] &&
      ($game_player.x-x).abs+($game_player.y-y).abs<=1
    return true if G.available?($PokemonGlobal)
    pbMessage("A Área Zero ainda está fechada. Termine os três caminhos da Caça ao Tesouro.")
    false
  end
end
