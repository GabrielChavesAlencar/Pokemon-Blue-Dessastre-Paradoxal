# A local gate in the disposable forest. Nacrene can reach the outer area before Basic.
module BlueUnovaPinwheelGate
  MAP_ID=4044
  CELL=[22,20,1].freeze
  THEFT="NACRENE_DRAGON_SKULL_THEFT_WITNESSED".freeze
  PLAN="NACRENE_BURGH_PURSUIT_PLAN".freeze

  def self.table(map)
    return nil unless map && map.map_id==MAP_ID && map.width==48 && map.height==38
    map.instance_variable_get(:@map)&.data
  end

  def self.open?
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BASIC")
    flags=state.fetch("field_events").fetch("UNOVA",[])
    flags.include?(THEFT) && flags.include?(PLAN)
  end

  def self.restore(map)
    tiles=table(map)
    return false unless tiles && open? && tiles[*CELL]==BLOCK_TILE
    tiles[*CELL]=0
    true
  end

  module ScratchMapHook
    def setup(*args)
      result=super
      BlueUnovaPinwheelGate.restore(self)
      result
    end
  end
end
