# Detached adapter for QA. No title spawn provider or installation.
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

  def self.same_context?(record, metadata, player, party)
    $PokemonGlobal.equal?(metadata) && metadata.blue_regions.equal?(record) &&
      $player.equal?(player) && player.party.equal?(party)
  end

  def self.ball(name,event_id)
    row=BALLS[name]
    return :wrong_contact unless row && contact?(name,event_id,row)
    return :already_busy if @starter_transaction
    pair=story_state
    return :denied unless pair && pair.last["rowan_briefcase_seen"] == true &&
                          defined?($player) && $player && $player.respond_to?(:party) &&
                          BlueSinnohPilot.respond_to?(:choose_starter_from_ball) &&
                          BlueMapIDLabRegionalStart.respond_to?(:record_prologue_starter!) &&
                          defined?(pbConfirmMessage)

    metadata,player=$PokemonGlobal,$player
    record,flags=pair
    party=player.party
    return :party_not_empty unless party.is_a?(Array) && party.empty? && !party.frozen?
    return :denied unless record["sinnoh_pilot"].equal?(flags) && !flags.frozen?
    expected=row[3]
    old_flags=flags.dup
    marker_key=BlueMapIDLabRegionalStart::PROLOGUE
    old_marker=record[marker_key]
    want_flags=old_flags.merge("starter"=>expected.to_s, "starter_received"=>true)
    want_marker=old_marker.merge("phase"=>"starter_received","starter"=>expected.to_s)

    @starter_transaction=true
    committed=false
    added=nil
    did_delegate=false
    begin
      name_in_game=defined?(GameData::Species) ? GameData::Species.get(expected).name : expected.to_s
      accepted=pbConfirmMessage(_INTL("Deseja escolher {1} como seu parceiro?",name_in_game))
      return :declined unless accepted == true
      return :context_changed unless same_context?(record,metadata,player,party) &&
                                     contact?(name,event_id,row) && pending? &&
                                     record[marker_key].equal?(old_marker) &&
                                     record["sinnoh_pilot"].equal?(flags) && flags==old_flags && party.empty?
      did_delegate=true
      granted=BlueSinnohPilot.choose_starter_from_ball(expected)
      added=party.first if party.length==1 && party.first.respond_to?(:species) &&
                            party.first.respond_to?(:level) && party.first.species==expected &&
                            party.first.level==5
      return :grant_failed unless granted==true && added && same_context?(record,metadata,player,party) &&
                                  record["sinnoh_pilot"].equal?(flags) && flags==want_flags &&
                                  contact?(name,event_id,row) && pending? && record[marker_key].equal?(old_marker)
      accepted=BlueMapIDLabRegionalStart.record_prologue_starter!(REGION,added)
      return :record_failed unless accepted==true && record[marker_key]==want_marker &&
                                   BlueMapIDLabRegionalStart.prologue_in_progress?(REGION)==true && !pending? &&
                                   same_context?(record,metadata,player,party) &&
                                   party.length==1 && party.first.equal?(added) && flags==want_flags
      committed=true
      :starter_recorded
    rescue StandardError
      :grant_failed
    ensure
      unless committed
        if did_delegate && same_context?(record,metadata,player,party)
          # Restore only the identified append and exact transitions in this
          # originally empty party/current save. The source callback already
          # handles normal append failure; matching source flags also
          # recognize the case where it raised just after its own commit.
          if !added && record["sinnoh_pilot"].equal?(flags) && flags==want_flags &&
             party.length==1 && party.first.respond_to?(:species) &&
             party.first.respond_to?(:level) && party.first.species==expected &&
             party.first.level==5
            added=party.first
          end
          party.pop if added && party.length==1 && party.first.equal?(added)
          flags.replace(old_flags) if record["sinnoh_pilot"].equal?(flags) && flags==want_flags
          record[marker_key]=old_marker if record[marker_key]==want_marker
        end
      end
      @starter_transaction=false
    end
  end
end
