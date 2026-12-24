# Disposable, exact historical File D checkpoints only. No timers, retries,
# levels of opponents, paid rewards, event state or saves are changed here.
module PaldeaQAStarmobileRetestParty
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  KEY=:paldea_qa_starmobile_retest_party
  ORIGINAL=[:MAGNEZONE,:SKELEDIRGE].freeze
  ROWS={
    segin:[8058, "a9e716cd7503be1d7b76868fdfe1c16da00af323f3f8f1c0dc89f11863e1df74", [0,1,2,3].freeze].freeze,
    schedar:[8059, "c5f68dc84893cc61d05f8a86b5a63c664405e2a1c25bb4bca320388f66943d15", [1,3,2,0].freeze].freeze,
    navi:[8060, "d15bdf623719558e432735a98f9e613f8ea3480e79c8befaae20f1bb7c4598a9", [2,3,0,1].freeze].freeze
  }.freeze
  DONORS=[
    [[:LUCARIO,:INNERFOCUS,[:AURASPHERE,:FLASHCANNON,:VACUUMWAVE,:PSYCHIC].freeze,:TIMID].freeze,
      {SPECIAL_ATTACK:252,SPEED:252,HP:4}.freeze].freeze,
    [[:AZUMARILL,:HUGEPOWER,[:PLAYROUGH,:LIQUIDATION,:ICEPUNCH,:BRICKBREAK].freeze,:ADAMANT].freeze,
      {HP:252,ATTACK:252,SPECIAL_DEFENSE:4}.freeze].freeze,
    [[:GARCHOMP,:ROUGHSKIN,[:EARTHQUAKE,:IRONHEAD,:ROCKSLIDE,:DRAGONCLAW].freeze,:JOLLY].freeze,
      {ATTACK:252,SPEED:252,HP:4}.freeze].freeze,
    [[:GASTRODON,:STORMDRAIN,[:EARTHPOWER,:SURF,:RECOVER,:ICEBEAM].freeze,:BOLD].freeze,
      {HP:252,DEFENSE:252,SPECIAL_ATTACK:4}.freeze].freeze
  ].freeze
  def self.seed_matches?(sha)
    PaldeaAndroidDisposableProfile.verify!(SLOT,sha,BlueMapIDKalosStartSeal.crypto,1_000_000)
    true
  rescue StandardError,ScriptError
    false
  end
  def self.eligible?(role,crew,id,event)
    row=ROWS[crew]
    return false unless row && @crew==crew && BlueKalosAndroidBoot.owned? &&
      Paldea02::PREFIX=="Paldea02-20261219-8f61-" && !Thread.current[KEY] &&
      $game_map&.map_id==row[0] && $game_player && $PokemonGlobal &&
      $player && $player.party.map(&:species).sort==ORIGINAL &&
      PaldeaStarfall.owned?(role,crew,$game_map,event,id,$game_player)
    return false unless (role==:boss && id==3) || (role==:bell && id==2 && crew==:schedar)
    state=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    k=PaldeaStarfall.method(:key)
    return false unless state[k.call(crew,:guard)]==true && state[k.call(crew,:boss)]!=true &&
      state[k.call(crew,:tm)]!=true
    return false if crew==:schedar && state[k.call(:segin,:tm)]!=true
    barrage=state[k.call(crew,:barrage)]==true
    role==:boss ? barrage : !barrage
  rescue StandardError,ScriptError
    false
  end
  module EventScope
    def on_event(id,event,role,crew=nil)
      q=PaldeaQAStarmobileRetestParty
      return super unless q.eligible?(role,crew,id,event)
      trainer=$player
      before=trainer.party
      level=before.reject(&:egg?).map(&:level).max
      return super unless level.is_a?(Integer) && level.between?(1,100) && before.size==2
      guest=q::ROWS[crew][2].map do |idx|
        spec,spread=q::DONORS[idx]
        PaldeaQAFinaleRetryTeam.make_donor(spec,spread,level,trainer)
      end
      return super unless guest.size==4 && guest.none?(&:nil?)
      Thread.current[q::KEY]=[crew,role].freeze
      begin
        trainer.party=guest+before
        Paldea02.note("PALDEA_QA_STARMOBILE_RETEST_TEAM #{crew} #{role} level=#{level} #{trainer.party.map(&:species).inspect}")
        v=super
        Paldea02.note("PALDEA_QA_STARMOBILE_RETEST_RESULT #{crew} #{role} #{v.inspect}")
        v
      ensure
        trainer.party=before
        Thread.current[q::KEY]=nil
        Paldea02.note("PALDEA_QA_STARMOBILE_RETEST_ORIGINAL_TEAM_RESTORED #{crew} #{role}")
      end
    end
    def challenge(role,crew,**kw)
      q=PaldeaQAStarmobileRetestParty
      return super unless [crew,role]==[:schedar,:bell] && Thread.current[q::KEY]==[:schedar,:bell] &&
        kw[:battle].respond_to?(:call)
      native=kw[:battle]
      count=0
      super(role,crew,**kw.merge(battle:->(tag,party){
        count+=1
        result=native.call(tag,party)
        Paldea02.note("PALDEA_QA_STARMOBILE_RETEST_WAVE schedar #{count} #{result.inspect}")
        result
      }))
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaStarfall) && defined?(PaldeaQAFinaleRetryTeam) && PaldeaQAFinaleRetryTeam.respond_to?(:make_donor)
    found=ROWS.find{|_,row|seed_matches?(row[1])}
    return false unless found
    @crew=found[0]
    PaldeaStarfall.singleton_class.prepend(EventScope) unless PaldeaStarfall.singleton_class.ancestors.include?(EventScope)
    Paldea02.note("PALDEA_QA_STARMOBILE_RETEST_BOUND #{@crew}")
    true
  rescue StandardError,ScriptError
    false
  end
end
PaldeaQAStarmobileRetestParty.bind!
