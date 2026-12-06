# UN03 QA Cut event. It has no effect unless the isolated runner installs its map hook.
module BlueUnovaDreamyardCut
  MAP=BlueUnovaFennelCut::YARD
  CUT="DREAMYARD_TREE_CUT".freeze
  TREE=[18,12,1].freeze
  EXPECTED_TILE=889

  def self.table(map)
    return nil unless map && map.map_id==MAP && map.width==34 && map.height==24
    map.instance_variable_get(:@map)&.data
  end

  def self.cut!(mon)
    return false unless BlueUnovaFennelCut.tree_allowed?(mon)
    state=BlueUnovaFennelCut.regional_state
    tiles=table($game_map)
    return false unless state && tiles && tiles[*TREE]==EXPECTED_TILE
    all=state.fetch("field_events")
    local=all.fetch("UNOVA",[])
    return false if local.include?(CUT)
    tiles[*TREE]=0
    all["UNOVA"]=local+[CUT]
    true
  end

  def self.restore(map)
    state=BlueUnovaFennelCut.regional_state
    tiles=table(map)
    return false unless tiles && state && state.fetch("field_events").fetch("UNOVA",[]).include?(CUT) &&
      tiles[*TREE]==EXPECTED_TILE
    tiles[*TREE]=0
    true
  end

  module ScratchMapHook
    def setup(*args)
      result=super
      BlueUnovaDreamyardCut.restore(self)
      result
    end
  end
end
