# Disposable starting spot for Segin only, genuine Arven victory precondition.
module PaldeaStarfallInicioQA
  SEED="7986219aabc5ce3ccd7d02242ffbc027589d4743a44fd1a0cce9732b483a7b5a".freeze
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  POINT=[8018,75,15,8].freeze
  def self.tick
    return if @done || !$scene.is_a?(Scene_Map) || !$game_map || !$game_player ||
      !$PokemonGlobal || !$game_temp || !$game_system || !$player
    return if $game_player.moving? || $game_temp.player_transferring || $game_temp.in_battle ||
      $game_temp.message_window_showing || $game_system.map_interpreter.running?
    here=[$game_map.map_id,$game_player.x,$game_player.y]
    if @requested
      raise "Unexpected QA Star guard arrival" unless here==POINT.take(3)
      raise "Altered story ledger during QA setup" unless @receipts==PaldeaTreasureHunt::A.current_state($PokemonGlobal)
      actor=$game_map.events[8]
      raise "Wrong QA Star guard" unless actor && [actor.x,actor.y,actor.name]==[75,14,"Paldea: Starfall segin guard [QA]"]
      @done=true
      Paldea02.note("STAR_QA_SEGIN_START 8018 75 15 NO_VICTORY_INJECTED")
      return
    end
    return unless here==[8028,23,12] && BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    @receipts=PaldeaTreasureHunt::A.current_state($PokemonGlobal).dup.freeze
    raise "Wrong Arven QA receipt" unless @receipts["paldea.story.legends.arven_final.v1"]==true &&
      @receipts["paldea.story.starfall.penny_final.v1"].nil? &&
      PaldeaIntegrated.approved?(POINT[0])
    $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=POINT
    $game_temp.player_transferring=true
    @requested=true
  rescue StandardError,ScriptError=>e
    @done=true
    Paldea02.fail_at("STAR_QA_SEGIN_SETUP_FAIL",e)
  end
end
if BlueKalosAndroidBoot.owned?
  EventHandlers.add(:on_frame_update,:paldea_starfall_segin_position,proc { PaldeaStarfallInicioQA.tick })
end
