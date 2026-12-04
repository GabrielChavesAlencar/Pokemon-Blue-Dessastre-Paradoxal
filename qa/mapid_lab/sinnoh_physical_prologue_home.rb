# Detached QA-only house callbacks. No story receipt writer until native proof.
module BlueMapIDSinnohPrologueHomeDraft
  MAPS = { "SN_NPC_MOTHER" => 3001, "SN_NPC_BARRY_INTRO" => 3003 }.freeze
  def self.contact(key, event_id)
    return :not_fresh_sinnoh unless defined?(BlueMapIDLabRegionalStart) &&
                                    BlueMapIDLabRegionalStart.respond_to?(:prologue_pending?) &&
                                    BlueMapIDLabRegionalStart.prologue_pending?("SINNOH") == true
    return :wrong_contact unless defined?($game_map) && $game_map &&
                                 $game_map.map_id == MAPS[key] && event_id.is_a?(Integer) && event_id > 0 &&
                                 $game_map.events[event_id] && $game_map.events[event_id].name == key
    return :waiting_for_mother if key == "SN_NPC_BARRY_INTRO"
    :candidate_only_no_receipt
  end
end
