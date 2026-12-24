module PaldeaWestOneFromCortondo
  H=PaldeaTreasureHunt
  LINKS={
    8003=>[1,23,4,0,23,"Paldea: Cortondo road to West Province One [QA]"].freeze,
    8018=>[100,62,6,101,62,"Paldea: West Province One road to Cortondo [QA]"].freeze,
  }.freeze
  def self.allowed?(state,map,event,id,player)
    row=LINKS[map&.map_id]
    row && event && player && [player.x,player.y,player.direction]==row.first(3) &&
      [event.x,event.y]==row[3,2] && H::F.owner?(map,event,id,row.last) && H.briefed?(state)
  end
  def self.guard?(id,event)
    allowed?($PokemonGlobal,$game_map,event,id,$game_player)
  end
end

module PaldeaWestOneCascarrafa
  H=PaldeaTreasureHunt
  LINKS={
    8018=>[46,6,8,46,5,"Paldea: West Province One trail to Cascarrafa [QA]"].freeze,
    8006=>[62,67,6,63,67,"Paldea: Cascarrafa southeast road to West Province One [QA]"].freeze,
  }.freeze
  def self.guard?(id,event)
    map=$game_map
    player=$game_player
    row=LINKS[map&.map_id]
    row && event && player && [player.x,player.y,player.direction]==row.first(3) &&
      [event.x,event.y]==row[3,2] && H::F.owner?(map,event,id,row.last) && H.briefed?($PokemonGlobal)
  end
end
