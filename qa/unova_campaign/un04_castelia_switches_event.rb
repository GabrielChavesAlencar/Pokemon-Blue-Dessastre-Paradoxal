module BlueUnovaCasteliaSwitches
  MAP_ID=4011
  RESCUED="CASTELIA_MUNNA_RETURNED".freeze
  ROWS=[40,34,28,22,16,10].freeze

  def self.plate(index,side)
    [side==:left ? 8 : 22, ROWS.fetch(index)+2]
  end

  def self.flag(index,side)
    "CASTELIA_GYM_#{index+1}_#{side.to_s.upcase}"
  end

  def self.table(map)
    return nil unless map && map.map_id==MAP_ID && map.width==30 && map.height==48
    map.instance_variable_get(:@map)&.data
  end

  def self.records
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BASIC")
    records=state.fetch("field_events")
    records if records.fetch("UNOVA",[]).include?(RESCUED)
  end

  def self.complete?(local,index)
    [:left,:right].all? { |side| local.include?(flag(index,side)) }
  end

  def self.apply(map,local)
    tiles=table(map)
    return false unless tiles
    ROWS.each_with_index do |y,index|
      break unless complete?(local,index)
      return false unless [0,GATE_TILE].include?(tiles[15,y,1])
      tiles[15,y,1]=0
    end
    true
  end

  def self.press(index,side)
    return false if $DEBUG || !(0...ROWS.size).cover?(index) || ![:left,:right].include?(side) ||
      !table($game_map) || !$game_player || [$game_player.x,$game_player.y]!=plate(index,side)
    all=records
    return false unless all
    local=all.fetch("UNOVA",[])
    return false unless (0...index).all? { |k| complete?(local,k) } && !local.include?(flag(index,side))
    next_marks=local+[flag(index,side)]
    return false unless apply($game_map,next_marks)
    all["UNOVA"]=next_marks
    true
  end

  module MapHook
    def setup(*args)
      outcome=super
      all=BlueUnovaCasteliaSwitches.records
      BlueUnovaCasteliaSwitches.apply(self,all.fetch("UNOVA",[])) if all
      outcome
    end
  end
end
