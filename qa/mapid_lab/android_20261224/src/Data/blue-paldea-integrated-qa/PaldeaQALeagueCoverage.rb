# Disposable clone-only League coverage. This file is inert until bind!(pinned_hash).
module PaldeaQALeagueCoverage
  PREFIX="Paldea02-20261219-8f61-".freeze
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  POST_ELITE_SHA="12acad0599300d5eb142ec777f00a49bb0a43fd29dce30606a750392b59bf867".freeze
  ELITE_ROLES=[:rika,:poppy,:larry,:hassel].freeze
  ORIGINAL=[:MAGNEZONE,:SKELEDIRGE].freeze
  # role => native stage, map, exact action stance, first battler of the test team only
  ROLES={
    rika:[1,8033,108,11,:MEOWSCARADA].freeze,
    poppy:[2,8033,111,11,:GARCHOMP].freeze,
    larry:[3,8033,114,11,:MAGNEZONE].freeze,
    hassel:[4,8033,117,11,:AZUMARILL].freeze,
    geeta:[5,8033,50,8,:MEOWSCARADA].freeze,
    nemona:[6,8002,50,52,:AZUMARILL].freeze
  }.freeze
  DONORS=[
    [[:MEOWSCARADA,:OVERGROW,[:FLOWERTRICK,:KNOCKOFF,:PLAYROUGH,:UTURN].freeze,:JOLLY].freeze,{ATTACK:252,SPEED:252,HP:4}.freeze].freeze,
    [[:GARCHOMP,:ROUGHSKIN,[:EARTHQUAKE,:IRONHEAD,:ROCKSLIDE,:DRAGONCLAW].freeze,:JOLLY].freeze,{ATTACK:252,SPEED:252,HP:4}.freeze].freeze,
    [[:AZUMARILL,:HUGEPOWER,[:PLAYROUGH,:LIQUIDATION,:ICEPUNCH,:BRICKBREAK].freeze,:ADAMANT].freeze,{HP:252,ATTACK:252,SPECIAL_DEFENSE:4}.freeze].freeze,
    [[:LUCARIO,:INNERFOCUS,[:AURASPHERE,:FLASHCANNON,:VACUUMWAVE,:PSYCHIC].freeze,:TIMID].freeze,{SPECIAL_ATTACK:252,SPEED:252,HP:4}.freeze].freeze
  ].freeze
  KEY=:paldea_qa_league_coverage_active

  def self.bind!(sha)
    return false if @armed || !sha.is_a?(String) || !/\A[0-9a-f]{64}\z/.match?(sha)
    return false unless BlueKalosAndroidBoot.owned? && Paldea02::PREFIX==PREFIX &&
      defined?(PaldeaQAFinaleRetryTeam) && PaldeaQAFinaleRetryTeam.respond_to?(:make_donor) &&
      defined?(PaldeaVictoryRoad) && PaldeaVictoryRoad.respond_to?(:native)
    PaldeaAndroidDisposableProfile.verify!(SLOT,sha,BlueMapIDKalosStartSeal.crypto,1_000_000)
    PaldeaVictoryRoad.singleton_class.prepend(NativeScope)
    @post_elite=(sha==POST_ELITE_SHA)
    @armed=true
    Paldea02.note("PALDEA_QA_LEAGUE_COVERAGE_BOUND")
    true
  rescue StandardError,ScriptError
    false
  end

  def self.allowed?(role)
    row=ROLES[role]
    return false unless row && @armed && BlueKalosAndroidBoot.owned? && Paldea02::PREFIX==PREFIX &&
      $PokemonGlobal && $player && $game_player && $game_map && $game_temp && !Thread.current[KEY] &&
      !$game_temp.in_battle && $game_temp.battle_rules.empty? &&
      [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==[*row[1,3],8] &&
      $player.party.map(&:species).sort==ORIGINAL
    return false unless PaldeaVictoryRoad.stage($PokemonGlobal)==row[0] &&
      PaldeaVictoryRoad.badges($PokemonGlobal).length==PaldeaVictoryRoad::GYMS.length
    true
  rescue StandardError,ScriptError
    false
  end

  def self.donors(role)
    g,p=$PokemonGlobal,$player
    stage=ROLES.fetch(role)[0]
    if @cache && @cache[:global].equal?(g) && @cache[:trainer].equal?(p) && @cache[:next_stage]==stage
      return @cache[:mons]
    end
    # Separate champion QA, anchored to the actual File D earned from four battles.
    # No restore is allowed midway through the four-member Elite cycle.
    resume=role==:geeta && @post_elite && stage==5 && post_elite_receipts?(g)
    return nil unless (role==:rika || resume) && p.party.all? { |m| m.able? && m.hp==m.totalhp }
    Paldea02.note("PALDEA_QA_LEAGUE_POST_ELITE_CHECKPOINT") if resume
    cap=p.party.reject(&:egg?).map(&:level).max
    return nil unless cap.is_a?(Integer) && cap.between?(1,100)
    mons=DONORS.map { |spec,spread| PaldeaQAFinaleRetryTeam.make_donor(spec,spread,cap,p) }
    return nil if mons.any?(&:nil?)
    @cache={global:g,trainer:p,next_stage:stage,mons:mons}
    mons
  end

  def self.post_elite_receipts?(world)
    rows=PaldeaVictoryRoad::A.current_state(world)
    ELITE_ROLES.all? { |role| rows[PaldeaVictoryRoad.payout_key(role)]==true } &&
      !rows[PaldeaVictoryRoad::LEAGUE_CLEAR] && !rows[PaldeaVictoryRoad::FINAL]
  rescue StandardError,ScriptError
    false
  end

  def self.run_native(role)
    return yield unless allowed?(role)
    team=donors(role)
    return yield unless team
    trainer=$player
    original=trainer.party
    roster=team+original
    preferred=ROLES.fetch(role)[4]
    lead=roster.find { |mon| mon.species==preferred && mon.able? } || roster.find(&:able?)
    return yield unless lead
    ordered=[lead]+roster.reject { |m| m.equal?(lead) }
    Thread.current[KEY]=true
    begin
      trainer.party=ordered
      Paldea02.note("PALDEA_QA_LEAGUE_COVERAGE_START #{role} #{ordered.map(&:species).inspect}")
      outcome=yield
      if outcome==1
        @cache[:next_stage]=ROLES.fetch(role)[0]+1
        team.each(&:heal) if role==:geeta # native sequence heals the original team before Nemona
      elsif outcome==2
        @cache=nil
      end
      Paldea02.note("PALDEA_QA_LEAGUE_COVERAGE_DECISION #{role} #{outcome.inspect}")
      outcome
    ensure
      trainer.party=original
      Thread.current[KEY]=nil
      Paldea02.note("PALDEA_QA_LEAGUE_COVERAGE_ORIGINAL_RESTORED #{role}")
    end
  end

  module NativeScope
    def native(role,name,team,gender)
      PaldeaQALeagueCoverage.run_native(role) { super(role,name,team,gender) }
    end
  end
end
