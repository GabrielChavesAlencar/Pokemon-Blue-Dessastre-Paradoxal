# This draft is not on any production plugin install path.
module KalosInfestationRewardDraft
  ITEM=:BLUE_KALOS_TM_INFESTATION
  READY_FILE="Data/blue-kalos-infestation-draft-ready.txt"
  READY_VALUE="KALOS_INFESTATION_DISPOSABLE_DRAFT_ONLY_V1"

  def infestation_reward(flags)
    return super unless File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
                        File.read(READY_FILE).strip==READY_VALUE
    state=BlueKalosOpening.regional_state
    return false unless state && state["current"]=="KALOS" &&
                        flags.equal?(BlueKalosOpening.flags) && flags.is_a?(Hash) &&
                        flags["viola_defeated"]==true && flags["viola_tm83_received"]!=true &&
                        BlueRegions.local_achievements(state,"KALOS").include?("BUG")
    entry=GameData::Item.try_get(ITEM)
    return false unless entry && entry.is_TM? && entry.move==:INFESTATION
    unless pbReceiveItem(ITEM)
      pbMessage(_INTL("Volte quando houver espaço para receber a MT."))
      return false
    end
    flags["viola_tm83_received"]=true
    true
  end
end
