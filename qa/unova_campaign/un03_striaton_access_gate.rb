# Reserved Route 2 / Striaton QA boundary. This file never registers or opens a map.
module BlueUnovaStriatonAccess
  ROUTE=4047
  CITY=4066
  NORTH=[12,0].freeze
  SOUTH=[12,27].freeze

  def self.current_tile?(map,tile,direction)
    $game_map && $game_map.map_id==map && $game_player &&
      [$game_player.x,$game_player.y]==tile && $game_player.direction==direction
  end

  def self.can_enter?
    return false unless current_tile?(ROUTE,NORTH,8)
    progress=BlueUnovaBiancaScene.progress
    progress.is_a?(Hash) && progress[BlueUnovaFirstN::DONE]==true &&
      progress[BlueUnovaRoute2Bianca::DONE]==true
  end

  def self.can_return?
    # The reverse threshold must remain an escape even if an older QA save
    # lacks an antecedent flag. It is not a second entrance to Striaton.
    !!current_tile?(CITY,SOUTH,2)
  end
end
