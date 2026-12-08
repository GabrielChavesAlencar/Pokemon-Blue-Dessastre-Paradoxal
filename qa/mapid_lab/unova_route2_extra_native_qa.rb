# Dormant test helpers. Loading this file never starts a game, mounts a map or writes a save.
# A future owned Windows runner must call before_n! and after_n! on disposable profiles.
module BlueUnovaRoute2ExtraNativeQA
  MAP, RETURN_ID, SHOES_ID, BIANCA_ID = 4047, 1, 2, 3
  SHOES, LANDING, ACTOR, APPROACH, NORTH = [18,31], [18,32], [13,1], [13,2], [12,1]
  STARTERS = %w[SNIVY TEPIG OSHAWOTT].freeze
  SPRITE = "NPC_B1W1_Bianca".freeze

  def self.qa
    BlueMapIDComposedQA
  end

  def self.check(ok,text)
    qa.require!(ok,text)
  end

  def self.ready!
    idx=load_data("Data/MapInfos.rxdata")
    check(!$DEBUG && idx.size==993 && BlueMapIDRegionalPrologue.exact_world?(idx) &&
          idx.key?(MAP) && !idx.key?(4066) && !idx.key?(4067) && !idx.key?(4018),
          "not the sealed 993-map recipe")
    check($game_map.map_id==MAP && $game_map.events.keys.sort==[RETURN_ID,SHOES_ID,BIANCA_ID],
          "runtime Route 2 did not contain only return, shoes and Bianca")
    shoe,bianca=$game_map.events.values_at(SHOES_ID,BIANCA_ID)
    check(shoe.trigger==1 && [shoe.x,shoe.y]==SHOES && shoe.through &&
          bianca.trigger==0 && [bianca.x,bianca.y]==ACTOR && bianca.character_name==SPRITE,
          "runtime shoes or Bianca is not at the authenticated physical event")
    check(!$game_player.passable?(*NORTH,8),"Route 2 north was opened by this slice")
    check(GameData::TrainerType.exists?(BlueUnovaRoute2Bianca::TYPE),
          "Bianca authored trainer type is absent; never register a substitute")
  end

  def self.drain(event_id)
    interpreter=qa.start_interpreter(event_id)
    deadline=System.uptime+90
    while interpreter.running?
      interpreter.update
      check(!$game_temp.player_transferring && System.uptime<deadline,
            "local interaction attempted a transfer or failed to finish")
      Graphics.update if interpreter.running?
    end
  end

  def self.shoes
    # Trigger by moving onto the original Player Touch coordinate, not by calling play.
    qa.step(2) if qa.position==[MAP,*SHOES]
    edge={"source"=>MAP,"event"=>SHOES_ID,"threshold"=>SHOES}
    check(qa.start_door(edge)>0,"shoes lacked a real movement input")
    drain(SHOES_ID)
  end

  def self.bianca
    qa.path_to(APPROACH).each { |direction| qa.step(direction) }
    $game_player.turn_up
    check($game_player.check_event_trigger_there([0]) && $game_map.events.fetch(BIANCA_ID).starting,
          "physical Action did not start Bianca")
    drain(BIANCA_ID)
  end

  def self.state
    BlueUnovaBiancaScene.progress
  end

  # The future runner's recorder may observe actual TrainerBattle results but
  # must not replace them. This module never writes any battle completion flag.
  def self.before_n!(recorder)
    ready!
    check(state.is_a?(Hash) && !state[BlueUnovaFirstN::DONE] &&
          !state.key?(BlueUnovaRoute2Bianca::DONE) && !state.key?(BlueUnovaRoute2Shoes::DONE) &&
          !$player.has_running_shoes && recorder.call.empty?,
          "negative fixture seeded a reward, win or battle")
    before=state.dup
    shoes
    bianca
    check(state==before && !$player.has_running_shoes && recorder.call.empty?,
          "one of the physical interactions accepted a profile without N")
  end

  # The runner supplies a real prior N loss/win witness on this disposable profile,
  # and teams capable of a real defeat and victory. Never seed Bianca completion.
  def self.after_n!(starter:,n_outcomes:,loss_team:,win_team:,recorder:)
    ready!
    n,shoe,win=BlueUnovaFirstN::DONE,BlueUnovaRoute2Shoes::DONE,BlueUnovaRoute2Bianca::DONE
    mom=BlueUnovaMomXtransceiver::DONE
    chosen=BlueUnovaStarterGift::SPECIES_KEY
    check(n_outcomes==[2,1] && STARTERS.include?(starter) && state[n]==true &&
          state[mom]==true && state[chosen]==starter && !state.key?(win) && !state.key?(shoe) &&
          !$player.has_running_shoes && recorder.call.empty?,
          "native N witness or unclaimed starting state is missing")
    before=state.dup
    old_runstyle=$PokemonSystem.runstyle
    shoes
    shoes
    check(state==before.merge(shoe=>true) && $player.has_running_shoes &&
          $PokemonSystem.runstyle==old_runstyle && recorder.call.empty?,
          "physical shoes reward failed, duplicated or changed the run preference")
    $player.party.replace(loss_team)
    bianca
    check(recorder.call.map { |row| row.fetch(:decision) }==[2] &&
          !state.key?(win),"Bianca defeat marked completion")
    $player.party.replace(win_team)
    bianca
    bianca
    check(recorder.call.map { |row| row.fetch(:decision) }==[2,1] &&
          state==before.merge(shoe=>true,win=>true),"Bianca failed retry or repeated after victory")
    expected=expected_team(starter)
    check(recorder.call.all? { |row| row.fetch(:opponent)=="Bianca" &&
          row.fetch(:type)==BlueUnovaRoute2Bianca::TYPE && row.fetch(:party)==expected &&
          row.fetch(:items)==[:POTION] },"native Bianca team, levels, items or moves drifted")
    check(!$game_player.passable?(*NORTH,8) && $game_map.map_id==MAP,
          "the new events opened the north or changed the map")
    {shoe_touch_repeated:true,bianca_decisions:[2,1],north_closed:true,map:MAP}
  end

  def self.expected_team(starter)
    partner,moves=BlueUnovaRoute2Bianca::PARTNER.fetch(starter)
    [[:LILLIPUP,6,BlueUnovaRoute2Bianca::LEAD],[partner,7,moves]]
  end
end
