# Unmounted real Essentials/DBK bridge. There are no global battle overrides.
module PaldeaMochiMayhemNative
  M=PaldeaMochiMayhem
  PARTY=[:shige_aya,:yukito_hideko,:arven_penny,:nemona].freeze

  def self.key_item?(id)
    item=GameData::Item.try_get(id)
    item && item.is_key_item?
  end

  def self.owned
    list=[]
    pbEachPokemon { |mon,_place| list<<mon if mon.species==M::MS }
    list
  end

  def self.build(boost)
    return nil unless GameData::Type.exists?(:POISON) && GameData::Nature.exists?(:TIMID)
    mon=PaldeaIndigoStellarNative.make_mon(M::MS,M::LEVEL,:POISONPUPPETEER,M::MOVES,nil,0,2,boost)
    return nil unless mon && mon.respond_to?(:tera_type=) && mon.respond_to?(:nature=)
    mon.nature=:TIMID
    mon.tera_type=:POISON
    mon.obtain_method=4 if mon.respond_to?(:obtain_method=) # fateful encounter
    mon.calc_stats
    mon.hp=mon.totalhp
    M.exact_mon?(mon) ? mon : nil
  end

  def self.cue(part)
    media=defined?(BLUE_PALDEA_MOCHI_MEDIA) ? BLUE_PALDEA_MOCHI_MEDIA : nil
    expected=media && media[part]
    return nil unless expected.is_a?(String) && expected.match?(/\A[A-Za-z0-9 _!'().,-]{1,180}\z/) &&
      FileTest.audio_exist?("Audio/BGM/#{expected}")
    part==:victory ? pbResolveAudioFile("../../Audio/BGM/#{expected}") : pbResolveAudioFile(expected)
  end

  def self.pecharunt(ctx)
    return nil unless M.at?(:pecharunt,ctx) && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?
    # Pinned donor has 15%, not Scarlet/Violet's 50%; no global edits, no silent fallback.
    native=GameData::Move.try_get(:MALIGNANTCHAIN)
    return nil unless native && native.effect_chance==50 &&
      defined?(PaldeaMochiOwnedBattleMedia) &&
      PaldeaMochiOwnedBattleMedia.respond_to?(:pecharunt_rules_verified?) &&
      PaldeaMochiOwnedBattleMedia.pecharunt_rules_verified? == true
    song,win=cue(:battle),cue(:victory)
    mon=build(2)
    return nil unless song && win && mon
    previous=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    begin
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=song,win
      %w[single canLose cannotRun noPartner noMoney disablePokeBalls neverCapture].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      WildBattle.start_core(mon)
    ensure
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=previous
      $game_temp.clear_battle_rules
    end
  end

  def self.battle(kind,ctx)
    return pecharunt(ctx) if kind==:pecharunt
    return nil unless PARTY.include?(kind) && M.at?(kind,ctx) &&
      defined?(PaldeaMochiOwnedTrainerBattles) && !BattleCreationHelperMethods.skip_battle? &&
      $game_temp.battle_rules.empty?
    # A later staging compiler must provide the actual player+Kieran vs two opponents
    # actor/roster/media pair (or owned solo Nemona). Do not fake it with wild foes.
    PaldeaMochiOwnedTrainerBattles.run_owned(kind,ctx)
  end

  def self.capture(ctx)
    M.capture(ctx,owned:method(:owned),catch_mon:-> (fresh) {
      next nil if pbBoxesFull?
      choices=[]
      GameData::Item.each { |it| choices<<it if it.is_poke_ball? && ctx[:bag].quantity(it.id)>0 }
      next nil if choices.empty?
      index=pbMessage("Qual Poké Bola você quer usar para capturar Pecharunt?",choices.map(&:name)+["Agora não"],choices.length+1)
      next :cancelled unless index.is_a?(Integer) && index>=0 && index<choices.length
      next nil unless fresh.call
      mon=build(1)
      next nil unless mon
      PaldeaIndigoStellarNative::P.catch_with_ball(ctx[:bag],choices.fetch(index).id,mon,
        ball_valid:-> (ball) { GameData::Item.try_get(ball)&.is_poke_ball? },
        store:-> (pkmn) { pbAddPokemonSilent(pkmn) },
        recorded:-> (pkmn) { owned.any? { |seen| seen.equal?(pkmn) } })
    })
  end

  def self.event(id,actor,kind)
    ctx=PaldeaBlueberryEliteLeague::C.live(id,actor)
    return :wrong_owner unless M.at?(kind,ctx)
    return M.fight(kind,ctx,player:$player,battle:method(:battle)) if M::FIGHTS.include?(kind)
    return capture(ctx) if kind==:capture
    # Never advance from a free action or an unauthored cutscene.
    return :missing_scene unless defined?(PaldeaMochiOwnedScenes)
    M.scene(kind,ctx,present:-> (key) { PaldeaMochiOwnedScenes.play(key,ctx) },key_item:method(:key_item?))
  end
end
