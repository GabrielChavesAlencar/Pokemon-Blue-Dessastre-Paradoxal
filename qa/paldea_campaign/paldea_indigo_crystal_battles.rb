# Pinned DBK native adapter for the four mandatory, uncatchable Stellar wild foes.
# Not an adapter for Kieran's enhanced duel or the final multi-phase Terapagos raid.
module PaldeaIndigoCrystalBattles
  D=PaldeaIndigoUnderdepths
  OWNER=:blue_paldea_indigo_crystal_native
  DATA={
    GLIMMORA:[:TOXICDEBRIS,[:ROCKSLIDE,:POWERGEM,:ACIDARMOR,:SLUDGEWAVE].freeze,0].freeze,
    NOIVERN:[:FRISK,[:ROOST,:TAILWIND,:HURRICANE,:BOOMBURST].freeze,0].freeze,
    SANDYSHOCKS:[:PROTOSYNTHESIS,[:DISCHARGE,:EARTHPOWER,:MIRRORCOAT,:GRAVITY].freeze,2].freeze,
    IRONTHORNS:[:QUARKDRIVE,[:WILDCHARGE,:PINMISSILE,:EARTHQUAKE,:STEALTHROCK].freeze,2].freeze,
    GARGANACL:[:PURIFYINGSALT,[:HAMMERARM,:HEAVYSLAM,:EARTHQUAKE,:STONEEDGE].freeze,0].freeze
  }.freeze

  def self.install_handler
    return false unless defined?(MidbattleHandlers) && MidbattleHandlers.respond_to?(:exists?) &&
                        MidbattleHandlers.respond_to?(:add)
    return @handler==true if MidbattleHandlers.exists?(:midbattle_scripts,OWNER)
    MidbattleHandlers.add(:midbattle_scripts,OWNER,proc { |battle,_user,_target,trigger|
      apply_stellar(battle) if trigger=="RoundStartCommand_1_foe"
    })
    @handler=MidbattleHandlers.exists?(:midbattle_scripts,OWNER)
  end

  def self.apply_stellar(battle)
    return false unless @active && !@active[:cast] && battle.wildBattle?
    foe=battle.battlers[1]
    return false unless foe && foe.wild? && foe.pokemon.equal?(@active[:mon])
    battle.disablePokeBalls=true
    old=battle.wildBattleMode
    begin
      # Enable DBK's native Tera check without enabling its default capture-at-20% routine.
      battle.wildBattleMode=:tera
      return false unless battle.pbCanTerastallize?(foe.index)
      battle.pbTerastallize(foe.index)
      @active[:cast]=foe.tera? && foe.tera_type==:STELLAR
    ensure
      battle.wildBattleMode=old
    end
    @active[:cast]
  end

  def self.battle(kind,profile)
    return nil unless D::BLOCKERS.include?(kind) && D::PROFILES.value?(profile)
    return nil if @active || BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    media=defined?(BLUE_PALDEA_BB_CRYSTAL_MEDIA) && BLUE_PALDEA_BB_CRYSTAL_MEDIA[kind]
    return nil unless media && media.keys.sort==[:battle,:victory] &&
      media.values.all? { |v| v.is_a?(String) && !v.empty? && FileTest.audio_exist?("Audio/BGM/#{v}") }
    species,level,tera=profile
    info=DATA[species]
    return nil unless info && tera==:STELLAR && GameData::Type.exists?(tera) && GameData::Species.exists?(species) &&
      Battle.method_defined?(:wildBattleMode) && Battle.method_defined?(:disablePokeBalls=) &&
      Battle.method_defined?(:pbTerastallize) && install_handler
    ability,moves,gender=info
    return nil unless GameData::Ability.exists?(ability) && moves.all? { |m| GameData::Move.exists?(m) }
    mon=Pokemon.new(species,level)
    return nil unless mon.respond_to?(:shiny=) && mon.respond_to?(:tera_type=)
    mon.shiny=false
    mon.gender=gender if gender<2
    mon.ability=ability
    mon.moves.clear
    moves.each { |m| mon.learn_move(m) }
    mon.tera_type=tera
    return nil unless mon.ability_id==ability && mon.moves.map(&:id)==moves && mon.gender==gender &&
      mon.tera_type==tera && !mon.shiny?
    saved=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    @active={mon:mon,cast:false}
    begin
      $PokemonGlobal.nextBattleBGM=pbResolveAudioFile(media[:battle])
      $PokemonGlobal.nextBattleVictoryBGM=pbResolveAudioFile("../../Audio/BGM/#{media[:victory]}")
      %w[single canLose cannotRun noPartner noMoney disablePokeBalls neverCapture].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      setBattleRule("midbattleScript",OWNER)
      outcome=WildBattle.start_core(mon)
      return nil unless @active[:cast]
      outcome
    ensure
      @active=nil
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=saved
      $game_temp.clear_battle_rules
    end
  end

  def self.event(id,event,kind)
    D.blocker(kind,D::P::C.live(id,event),player:$player,battle:method(:battle))
  end
end
