# Authored dry Chargestone gallery: move one floating crystal, not the Cold Storage ice action.
module BlueUnovaChargestoneCrystal
  MAP=4014
  CRYSTAL=2
  STAND=[19,14].freeze
  ORIGINAL=[19,13].freeze
  RECESS=[20,12].freeze
  DONE="CHARGESTONE_FIRST_CRYSTAL_MOVED".freeze
  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    events=state.fetch("field_events")
    flags=events.fetch("UNOVA",[])
    events if flags.include?(BlueUnovaDriftveilClayReward::PAID)
  end

  def self.moved?
    events=local
    events && events.fetch("UNOVA",[]).include?(DONE)
  end

  def self.push
    return false if @running || $DEBUG || !$game_map || $game_map.map_id!=MAP ||
      !$game_player || [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8
    events=local
    return false unless events && !moved?
    tile=$game_map.events[CRYSTAL]
    return false unless tile && [tile.x,tile.y]==ORIGINAL
    @running=true
    begin
      return false unless $game_map.blue_unova_open_chargestone_crystal!
      events["UNOVA"]=events.fetch("UNOVA",[])+[DONE]
      true
    ensure
      @running=false
    end
  end
end

module BlueUnovaChargestoneMapCrystal
  def setup(mid)
    result=super
    if mid==BlueUnovaChargestoneCrystal::MAP && BlueUnovaChargestoneCrystal.moved?
      blue_unova_open_chargestone_crystal!
    end
    result
  end

  def blue_unova_open_chargestone_crystal!
    spec=BlueUnovaChargestoneCrystal
    crystal=@events && @events[spec::CRYSTAL]
    return false unless map_id==spec::MAP && crystal
    x,y=spec::ORIGINAL
    @map.data[x,y,1]=0
    crystal.moveto(*spec::RECESS)
    true
  end
end
Game_Map.prepend(BlueUnovaChargestoneMapCrystal)
