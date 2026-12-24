# Disposable physical-QA starting position only, never ship in the game.
module PaldeaPostAsadoKlawfQA
  SEED="05f2d0ee91861ff1a1c309e162e1cdcf7d91575bb10f74a02171bef179771bee".freeze
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  DEST=[8004,1,29,4].freeze
  def self.tick
    return if @finished || !$scene.is_a?(Scene_Map) || !$game_map || !$game_player ||
      !$PokemonGlobal || !$game_temp || !$game_system || !$player
    return if $game_player.moving? || $game_temp.player_transferring ||
      $game_temp.message_window_showing || $game_system.map_interpreter.running?
    ref=[$game_map.map_id,$game_player.x,$game_player.y]
    if @arrival_pending
      raise "Incorrect QA arrival" unless ref==DEST.take(3)
      raise "QA starting position changed quest receipts" unless PaldeaTreasureHunt::A.current_state($PokemonGlobal)==@before
      Paldea02.note("KLAWF_QA_START_ARTAZON 8004 1 29 READY NO_VICTORY_INJECTED")
      @finished=true
      @arrival_pending=false
      return
    end
    return unless ref==[8034,34,28] &&
      BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
    @finished=true
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    raise "Artazon is unapproved" unless PaldeaIntegrated.approved?(8004)
    @before=PaldeaTreasureHunt::A.current_state($PokemonGlobal).dup.freeze
    k="paldea.path_of_legends."
    raise "Unexpected genuine QA seed" unless @before[k+"asado.v1"]==:complete &&
      @before[k+"bombirdier.v1"]==3 && @before[k+"orthworm.v1"]==7 &&
      @before[k+"false_dragon.v1"]==5 && @before[k+"klawf.v1"].nil? &&
      @before["paldea.story.legends.arven_final.v1"].nil?
    $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=DEST
    $game_temp.player_transferring=true
    @arrival_pending=true
    @finished=false
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("KLAWF_QA_START_FAIL",e)
    @finished=true
    @arrival_pending=false
  end
end
if BlueKalosAndroidBoot.owned?
  EventHandlers.add(:on_frame_update,:paldea_post_asado_klawf_position,proc { PaldeaPostAsadoKlawfQA.tick })
end
