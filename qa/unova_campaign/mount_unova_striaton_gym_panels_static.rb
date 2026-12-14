# Isolated QA only. State on the disposable map resets on map setup.
# The approved bitmap still depicts closed curtains; no campaign leader or warp.
module UnovaApprovedStriatonPanelsQA
  ID=4067
  LABEL="UnovaApprovedGeometry4067"
  X=[6,9,11].freeze
  Y=[26,18,11].freeze
  BAND=[[22,23,24],[15,16,17],[7,8,9]].freeze
  ANSWERS=[2,0,1].freeze
  OPEN=[8,9,10].freeze

  def self.scope?(map)
    map && map.map_id==ID && map.tileset_name==LABEL
  end

  def self.touch(room,element)
    return false unless scope?($game_map) && $game_player &&
      (0...3).include?(room) && (0...3).include?(element) &&
      room==($game_map.instance_variable_get(:@unova_approved_panels_qa) || 0) &&
      [$game_player.x,$game_player.y]==[X[element],Y[room]] && ANSWERS[room]==element
    table=$game_map.data
    BAND[room].each { |y| OPEN.each { |x| table[x,y,0]=385 } }
    $game_map.instance_variable_set(:@unova_approved_panels_qa,room+1)
    true
  end
end
