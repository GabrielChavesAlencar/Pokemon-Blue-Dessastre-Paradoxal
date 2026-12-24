# Disposable QA only: replenish depleted PP before the genuine Schedar test.
# No transfer, heal during battles, story flags, wins, inventory or extra Pokemon.
module PaldeaQASchedarPPPreparation
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="f62a16de30c252547ccb6b356876a42cee699608724bc6e23d87d0bb41eb0161".freeze
  START=[8059,14,12].freeze
  PARTY=[
    [:MAGNEZONE,56,[:FLASHCANNON,:THUNDERBOLT,:LIGHTSCREEN,:METALSOUND].freeze].freeze,
    [:SKELEDIRGE,55,[:TORCHSONG,:FLAMETHROWER,:WILLOWISP,:SUNNYDAY].freeze].freeze
  ].freeze

  def self.signature
    $player.party.map { |m| [m.species,m.level,m.moves.map(&:id)] }
  end

  def self.tick
    return if @done || !$scene.is_a?(Scene_Map) || !$game_map || !$game_player ||
      !$PokemonGlobal || !$game_temp || !$game_system || !$player
    return if $game_player.moving? || $game_temp.player_transferring || $game_temp.in_battle ||
      $game_temp.message_window_showing || $game_system.map_interpreter.running?
    return unless [$game_map.map_id,$game_player.x,$game_player.y]==START &&
      BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      PaldeaIntegrated.approved?(START[0])
    @done=true
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    st=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    k=PaldeaStarfall.method(:key)
    raise "unauthenticated QA setup" unless st[k.call(:segin,:boss)]==true &&
      st[k.call(:segin,:tm)]==true && st[k.call(:schedar,:guard)]==true &&
      st[k.call(:schedar,:barrage)].nil? && st[k.call(:schedar,:boss)].nil? && signature==PARTY
    before_pp=$player.party.map { |p| p.moves.map(&:pp) }
    hp=$player.party.map(&:hp)
    money=$player.money
    $player.party.each { |p| p.heal_PP }
    raise "QA setup changed quest, party or HP" unless st==PaldeaTreasureHunt::A.current_state($PokemonGlobal) &&
      hp==$player.party.map(&:hp) && money==$player.money && signature==PARTY &&
      $player.party.all? { |p| p.moves.all? { |m| m.pp==m.total_pp } }
    Paldea02.note("SCHEDAR_QA_PP_READY #{before_pp.inspect} -> #{$player.party.map { |p|p.moves.map(&:pp) }.inspect} NO_PROGRESS_INJECTED")
  rescue StandardError,ScriptError=>e
    @done=true
    Paldea02.fail_at("SCHEDAR_QA_PP_REFUSED",e)
  end
end
if BlueKalosAndroidBoot.owned?
  EventHandlers.add(:on_frame_update,:paldea_schedar_pp_test,proc { PaldeaQASchedarPPPreparation.tick })
end
