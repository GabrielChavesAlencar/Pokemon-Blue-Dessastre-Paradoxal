# QA positioning, based only on exact legitimately played disposable receipts.
module PaldeaFarolReceiptsQA
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  START={
    [8034,34,28]=>[4,"05f2d0ee91861ff1a1c309e162e1cdcf7d91575bb10f74a02171bef179771bee"],
    [8014,42,13]=>[5,"6ce41327661f330ebe078dd39e886d078a11dc55f381db0b981e2a4ef36f45da"]
  }.freeze
  DEST=[8028,23,9,4].freeze
  def self.tick
    return if @done || !$scene.is_a?(Scene_Map) || !$game_map || !$game_player ||
      !$PokemonGlobal || !$game_temp || !$game_system
    return if $game_player.moving? || $game_temp.player_transferring ||
      $game_temp.message_window_showing || $game_system.map_interpreter.running?
    point=[$game_map.map_id,$game_player.x,$game_player.y]
    if @waiting
      raise "Farol QA wrong arrival" unless point==DEST.take(3)
      raise "Farol QA changed story receipts" unless @state==PaldeaTreasureHunt::A.current_state($PokemonGlobal)
      Paldea02.note("FAROL_QA_START #{@count} TRUE_RECEIPTS 8028 23 9 NO_VICTORY_INJECTED")
      @done=true
      return
    end
    chosen=START[point]
    return unless chosen && BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
    @count,seed=chosen
    PaldeaAndroidDisposableProfile.verify!(SLOT,seed,BlueMapIDKalosStartSeal.crypto,1_000_000)
    @state=PaldeaTreasureHunt::A.current_state($PokemonGlobal).dup.freeze
    prefix="paldea.path_of_legends."
    raise "Wrong Farol seeds" unless
      @state[prefix+"asado.v1"]==:complete && @state[prefix+"bombirdier.v1"]==3 &&
      @state[prefix+"orthworm.v1"]==7 && @state[prefix+"false_dragon.v1"]==5 &&
      @state[prefix+"klawf.v1"]==(@count==5 ? :complete : nil) &&
      @state["paldea.story.legends.arven_final.v1"].nil? && PaldeaIntegrated.approved?(8028)
    $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=DEST
    $game_temp.player_transferring=true
    @waiting=true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("FAROL_QA_START_FAIL",e)
    @done=true
  end
end
if BlueKalosAndroidBoot.owned?
  EventHandlers.add(:on_frame_update,:paldea_farol_receipts_position,proc { PaldeaFarolReceiptsQA.tick })
end
