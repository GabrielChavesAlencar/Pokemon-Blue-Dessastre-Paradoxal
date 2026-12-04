# Detached QA only. Never installed by this branch, no UI or item/party writer.
module BlueMapIDSinnohPrologueDraft
  REGION = "SINNOH".freeze
  BALLS = { "SN_BALL_TURTWIG" => :TURTWIG,
            "SN_BALL_CHIMCHAR" => :CHIMCHAR,
            "SN_BALL_PIPLUP" => :PIPLUP }.freeze
  ROWAN = "SN_NPC_ROWAN_BRIEFCASE".freeze

  def self.pending?
    return false unless defined?(BlueMapIDLabRegionalStart)
    root = BlueMapIDLabRegionalStart
    return false unless root.respond_to?(:prologue_pending?)
    root.prologue_pending?(REGION) == true
  end

  def self.offer_decision(key, pending:, s13:, rowan:, completed:)
    return :not_a_ball unless BALLS.key?(key)
    return :already_received if completed == true
    return :not_fresh_sinnoh unless pending == true
    return :waiting_for_s13 unless s13 == true
    return :waiting_for_rowan unless rowan == true
    :candidate_only_no_provider
  end

  def self.lake_entry_allowed?
    # Legacy/visitor topology is not subject to the new-game prologue gate.
    # Scratch only; no source of positive Mother/Barry witness exists here.
    !pending?
  end

  def self.rowan_contact(event_id)
    return :not_fresh_sinnoh unless pending?
    return :wrong_map_or_event unless defined?($game_map) && $game_map &&
                                     $game_map.map_id == 3005 && event_id == 3
    :waiting_for_s13
  end

  def self.ball_contact(key, event_id)
    expected = BALLS.keys.index(key)
    return :wrong_map_or_event unless expected && defined?($game_map) && $game_map &&
                                     $game_map.map_id == 3005 && event_id == expected + 4
    offer_decision(key, pending: pending?, s13: false, rowan: false, completed: false)
  end
end
