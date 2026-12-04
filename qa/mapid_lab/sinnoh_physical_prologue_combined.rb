# Detached adapter for source QA. Never grants a starter or exposes title spawn.
module BlueMapIDSinnohPrologueQA
  REGION = "SINNOH".freeze
  ACTORS = {
    "SN_NPC_MOTHER"=>[3001,8,7,:mother,"mother_intro",nil],
    "SN_NPC_BARRY_INTRO"=>[3003,7,7,:barry_intro,"barry_intro","mother_intro"],
    "SN_NPC_ROWAN_BRIEFCASE"=>[3005,45,40,:rowan_briefcase,"rowan_briefcase_seen","barry_intro"]
  }.freeze
  BALLS = {
    "SN_BALL_TURTWIG"=>[3005,44,38,:TURTWIG],
    "SN_BALL_CHIMCHAR"=>[3005,45,38,:CHIMCHAR],
    "SN_BALL_PIPLUP"=>[3005,46,38,:PIPLUP]
  }.freeze
  FACE = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.pending?
    defined?(BlueMapIDLabRegionalStart) &&
      BlueMapIDLabRegionalStart.respond_to?(:prologue_pending?) &&
      BlueMapIDLabRegionalStart.prologue_pending?(REGION) == true
  end

  def self.story_state
    return nil unless pending? && defined?(BlueSinnohPilot) &&
                      BlueSinnohPilot.respond_to?(:progress) &&
                      BlueSinnohPilot.respond_to?(:regional_state)
    # Park the campaign if a mixed private/legacy build does not expose the
    # same region record. Do not create/repair/overwrite another save's state.
    record = BlueSinnohPilot.regional_state
    return nil unless record && defined?($PokemonGlobal) &&
                      $PokemonGlobal.blue_regions.equal?(record)
    steps = BlueSinnohPilot.progress
    return nil unless steps.is_a?(Hash) &&
                      steps.keys.all? { |k| %w[mother_intro barry_intro rowan_briefcase_seen].include?(k) }
    [record,steps]
  end

  def self.lake_entry_allowed?
    return true unless pending?  # no new restriction on existing visitors
    pair = story_state
    !!(pair && pair.last["barry_intro"] == true)
  end

  def self.contact?(name, event_id, row)
    return false unless defined?($game_map) && $game_map &&
                        defined?($game_player) && $game_player && row &&
                        event_id.is_a?(Integer) && event_id > 0 &&
                        $game_map.map_id == row[0]
    event = $game_map.events[event_id]
    facing = FACE[$game_player.direction]
    !!(event && facing && event.name == name && [event.x,event.y] == row[1,2] &&
       $game_player.x + facing[0] == event.x && $game_player.y + facing[1] == event.y)
  end

  def self.actor(name,event_id)
    row=ACTORS[name]
    return false unless row && contact?(name,event_id,row) && !@acting
    pair=story_state
    return false unless pair && BlueSinnohPilot.respond_to?(row[3])
    record,steps=pair
    return false if steps[row[4]] == true
    return false if row[5] && steps[row[5]] != true
    begin
      @acting=true
      # These are the audited source callbacks (dialogue and its own
      # transition), never direct assignments or transplanted receipts.
      ok=BlueSinnohPilot.public_send(row[3])
      fresh=story_state
      !!(ok == true && fresh && fresh.first.equal?(record) && fresh.last[row[4]] == true)
    ensure
      @acting=false
    end
  end

  def self.ball(name,event_id)
    row=BALLS[name]
    return :wrong_contact unless row && contact?(name,event_id,row)
    pair=story_state
    return :denied unless pair && pair.last["rowan_briefcase_seen"] == true
    # Native title+S13 sequence and grant/finish transaction not yet proven.
    # Deliberately no pbMessage, pbAdd..., or write/return consumed species.
    :physical_choice_candidate_only
  end
end
