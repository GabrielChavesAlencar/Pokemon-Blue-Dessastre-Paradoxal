# Disposable two-leg QA route, preserving all genuine quest receipts. Not for release.
module PaldeaCenterBlackoutRouteQA
  START=[8028,23,12].freeze
  NURSE=[8001,38,25,8].freeze
  BOSS=[8028,23,12,4].freeze
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="7f25096f146d1fd622578a0490f100a1aa949be53fdb0341eeb481933fbe1a18".freeze
  def self.go(point)
    $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=point
    $game_temp.player_transferring=true
  end
  def self.tick
    return if @done || !PaldeaBlackoutTravelQA.owned? || $game_temp.in_battle ||
      $game_temp.player_transferring || $game_temp.message_window_showing ||
      $game_system.map_interpreter.running? || $game_player.moving?
    here=[$game_map.map_id,$game_player.x,$game_player.y]
    world=$PokemonGlobal
    case @phase
    when :at_nurse
      raise "Wrong center QA arrival" unless here==NURSE.take(3)
      n=$game_map.events[3]
      raise "Wrong QA nurse owner" unless n && n.name=="Paldea: Los Platos nurse [QA]" && [n.x,n.y]==[38,24]
      @phase=:wait_heal
      Paldea02.note("BLACKOUT_QA_NURSE_READY 8001,38,25")
    when :wait_heal
      return unless here==NURSE.take(3) && PaldeaBlackoutTravelQA.native_center(world)==NURSE
      raise "Center QA changed quest ledger" unless @ledger==PaldeaTreasureHunt::A.current_state(world)
      @phase=:at_boss
      go(BOSS)
    when :at_boss
      raise "Wrong boss QA arrival" unless here==START && PaldeaBlackoutTravelQA.native_center(world)==NURSE &&
        @ledger==PaldeaTreasureHunt::A.current_state(world)
      @done=true
      Paldea02.note("BLACKOUT_QA_FAIR_DUEL_SETUP LAST_CENTER_8001 NO_VICTORY_INJECTED")
    else
      return unless here==START && PaldeaBlackoutTravelQA.native_center(world)[0]==-1
      PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
      @ledger=PaldeaTreasureHunt::A.current_state(world).dup.freeze
      raise "Wrong QA Arven receipt" unless @ledger[PaldeaLegendsTrail::LAB]=="Scarlet" &&
        @ledger[PaldeaLegendsTrail::FINAL].nil? && PaldeaLegendsTrail.ready?(world) && PaldeaOpeningLosPlatos.visited?(world)
      raise "Bad approved point" unless [NURSE,BOSS].all?{|a|PaldeaBlackoutTravelQA.good?(a) && PaldeaIntegrated.approved?(a[0])}
      @phase=:at_nurse
      go(NURSE)
    end
  rescue StandardError,ScriptError=>e
    @done=true
    Paldea02.fail_at("BLACKOUT_QA_CENTER_ROUTE_FAIL",e)
  end
end
if BlueKalosAndroidBoot.owned?
  EventHandlers.add(:on_frame_update,:paldea_center_blackout_route,proc { PaldeaCenterBlackoutRouteQA.tick })
end
