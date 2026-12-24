# frozen_string_literal: true
# Controlled, temporary starting point for the Southern province route acceptance tests.
# It changes no story receipts, battles, party, flags, money, or save bytes.
module PaldeaRouteSouthStartQA
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  PIN="ef6d253de6bd9ab8a4fc799dfdb08230bf424e41615234a76562e8fa4e4eb817".freeze
  PRE=[8020,56,31].freeze
  DEST=[8002,98,46,6].freeze
  def self.tick
    return if @done || !$scene.is_a?(Scene_Map) || !$game_map || !$game_player ||
      !$PokemonGlobal || !$game_temp || !$game_system || !$player
    return if $game_player.moving? || $game_temp.player_transferring || $game_temp.in_battle ||
      $game_temp.message_window_showing || $game_system.map_interpreter.running?
    here=[$game_map.map_id,$game_player.x,$game_player.y]
    if @requested
      raise "Wrong South fixture point" unless here==DEST.take(3)
      raise "Story ledger changed" unless @ledger==PaldeaTreasureHunt::A.current_state($PokemonGlobal)
      @done=true
      Paldea02.note("L5_QA_SOUTH_CHECKPOINT_REACHED mesagoza_east no_story_changes")
      return
    end
    return unless here==PRE && BlueKalosAndroidBoot.owned? &&
      Paldea02::PREFIX=="Paldea02-20261219-8f61-" && PaldeaIntegrated.approved?(8002)
    PaldeaAndroidDisposableProfile.verify!(SLOT,PIN,BlueMapIDKalosStartSeal.crypto,1_000_000)
    raise "Ander win missing" unless $game_self_switches[[8020,208,"A"]]
    @ledger=PaldeaTreasureHunt::A.current_state($PokemonGlobal).dup.freeze
    raise "Campaign ending not present" unless @ledger["paldea.story.base.ending.v1"]==true
    $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=DEST
    $game_temp.player_transferring=true
    @requested=true
  rescue StandardError,ScriptError=>e
    @done=true
    Paldea02.fail_at("L5_QA_SOUTH_CHECKPOINT_REFUSED",e)
  end
end
if BlueKalosAndroidBoot.owned?
  EventHandlers.add(:on_frame_update,:paldea_l5_south_checkpoint,proc { PaldeaRouteSouthStartQA.tick })
end

