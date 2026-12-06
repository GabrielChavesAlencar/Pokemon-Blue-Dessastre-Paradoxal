module BlueUnovaUN04ArcC
  def self.pier
    all=BlueUnovaCasteliaHideout.field
    local=all && all.fetch("UNOVA",[])
    local && local.include?(BlueUnovaCasteliaHideout::RESCUE) ?
      BlueUnovaCasteliaHideout.play(:yache) : BlueUnovaCasteliaIntro.play(1)
  end
  def self.hideout_open?
    return false unless $game_map && $game_map.map_id==4010 && $game_player &&
      [$game_player.x,$game_player.y]==[17,17]
    all=BlueUnovaCasteliaHideout.field
    return false unless all
    marks=all.fetch("UNOVA",[])
    [BlueUnovaCasteliaIntro::INTRO,BlueUnovaCasteliaIntro::PIER,BlueUnovaCasteliaHideout::RAID].
      all? { |flag| marks.include?(flag) }
  end

  def self.gym_open?
    all=BlueUnovaCasteliaSwitches.records
    $game_map && $game_map.map_id==4010 && $game_player &&
      [$game_player.x,$game_player.y]==[10,17] && !!all
  end
end
