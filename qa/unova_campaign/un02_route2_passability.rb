module BlueUnovaRoute2Passage
  def self.unlocked?
    state=BlueUnovaBiancaScene.progress
    state && state[BlueUnovaFirstN::DONE]==true &&
      $game_map && $game_map.map_id==4005 && $game_player &&
      [$game_player.x,$game_player.y]==[15,0]
  end
end
