# QA-only regional follow-up. The future BW1 rescue event owns the RESCUED flag.
# No network feature or production item/MapID is installed here.
module BlueUnovaFennelFollowup
  RESCUED="DREAMYARD_MUNNA_RESCUED".freeze
  GEAR_DELIVERED="DREAMYARD_C_GEAR_DELIVERED".freeze
  QA_GEAR=:UNOVA_QA_C_GEAR
  FEN=BlueUnovaFennelCut

  def self.collect_c_gear
    return false if @running || !FEN.at?(FEN::CITY,FEN::FENNEL_POINT) || !$bag
    state=FEN.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    events=state.fetch("field_events")
    local=events.fetch("UNOVA",[])
    unless local.include?(FEN::LOCAL_EVENT) && local.include?(BlueUnovaDreamyardCut::CUT) &&
        local.include?(RESCUED) && !local.include?(GEAR_DELIVERED)
      return false
    end
    item=GameData::Item.try_get(QA_GEAR)
    return false unless item && item.is_key_item?
    # An unrelated QA item in the bag cannot masquerade as a local delivery.
    return false unless $bag.quantity(QA_GEAR)==0
    @running=true
    begin
      return false unless $bag.add(QA_GEAR,1)
      events["UNOVA"]=local+[GEAR_DELIVERED]
      true
    ensure
      @running=false
    end
  end
end
