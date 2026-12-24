# Only for the authenticated Paldea QA copy and its exact post-Clavell File D.
# Donors use legal levels, stat training and native moves. Does not supply wins.
module PaldeaQAFinaleRetryTeam
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="88085e7ba9e205f3a3a367bbf596fbcae023f3b0845bc55e255b04ef36987a43".freeze
  KEY=:paldea_qa_finale_retry_team
  TEAM=[:MAGNEZONE,:SKELEDIRGE].freeze
  CREWS=[:segin,:schedar,:navi,:ruchbah,:caph].freeze
  STATS=[:HP,:ATTACK,:DEFENSE,:SPECIAL_ATTACK,:SPECIAL_DEFENSE,:SPEED].freeze
  DONORS=[
    [[:LUCARIO,:INNERFOCUS,[:AURASPHERE,:FLASHCANNON,:VACUUMWAVE,:PSYCHIC].freeze,:TIMID].freeze,
      {SPECIAL_ATTACK:252,SPEED:252,HP:4}.freeze].freeze,
    [[:LANTURN,:VOLTABSORB,[:SURF,:THUNDERBOLT,:ICEBEAM,:AQUARING].freeze,:BOLD].freeze,
      {HP:252,DEFENSE:252,SPECIAL_ATTACK:4}.freeze].freeze,
    [[:SYLVEON,:PIXILATE,[:MOONBLAST,:DRAININGKISS,:CALMMIND,:SHADOWBALL].freeze,:MODEST].freeze,
      {HP:252,SPECIAL_ATTACK:252,SPECIAL_DEFENSE:4}.freeze].freeze,
    [[:EXCADRILL,:MOLDBREAKER,[:EARTHQUAKE,:IRONHEAD,:ROCKSLIDE,:SWORDSDANCE].freeze,:JOLLY].freeze,
      {ATTACK:252,SPEED:252,HP:4}.freeze].freeze
  ].freeze
  def self.make_donor(spec,spread,level,trainer)
    return nil unless spread.keys.all?{|s|STATS.include?(s)} &&
      spread.values.all?{|n|n.is_a?(Integer) && n.between?(0,252)} && spread.values.sum<=510
    p=PaldeaQARuchbahWaveCoverage.make(spec,level,trainer)
    return nil unless p && p.respond_to?(:ev) && p.ev.is_a?(Hash) &&
      p.ev.keys.all?{|s|STATS.include?(s)} &&
      p.respond_to?(:compatible_with_move?) && spec[2].all?{|id|p.compatible_with_move?(id)}
    return nil unless p.respond_to?(:getAbilityList) && p.getAbilityList.any?{|k,_|k==spec[1]}
    STATS.each{|s|p.ev[s]=spread.fetch(s,0)}
    return nil unless STATS.all?{|s|p.ev[s]==spread.fetch(s,0)}
    p.calc_stats
    p.heal
    p
  rescue StandardError,ScriptError
    nil
  end
  def self.eligible?(role,crew,id,event)
    return false unless @armed && BlueKalosAndroidBoot.owned? &&
      Paldea02::PREFIX=="Paldea02-20261219-8f61-" && !Thread.current[KEY] &&
      role==:penny && crew.nil? && id==20 && $game_map&.map_id==8002 &&
      $game_player && $PokemonGlobal && $player && $player.party.map(&:species)==TEAM &&
      PaldeaStarfall.owned?(role,nil,$game_map,event,id,$game_player)
    state=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    return false unless CREWS.all?{|c|[:guard,:barrage,:boss,:tm].all?{|p|state[PaldeaStarfall.key(c,p)]==true}}
    state[PaldeaStarfall::CLAVELL]==true &&
      state[PaldeaStarfall::PENNY]!=true && state[PaldeaStarfall::OFFICE]!=true &&
      state[PaldeaStarfall::ENDING]!=true
  rescue StandardError,ScriptError
    false
  end
  module EventTeam
    def on_event(id,event,role,crew=nil)
      return super unless PaldeaQAFinaleRetryTeam.eligible?(role,crew,id,event)
      trainer=$player
      original=trainer.party
      level=original.reject(&:egg?).map(&:level).max
      return super unless level && level.between?(1,100) && original.size==2
      guests=PaldeaQAFinaleRetryTeam::DONORS.map{|spec,spread|
        PaldeaQAFinaleRetryTeam.make_donor(spec,spread,level,trainer)
      }
      # Verified fallback retains the earlier roster. A new species unsupported
      # on this install must not prevent launching the original encounter.
      if guests.any?(&:nil?)
        guests=PaldeaQAFinaleRetryTeam::FALLBACK.map{|spec|PaldeaQARuchbahWaveCoverage.make(spec,level,trainer)}
      end
      return super unless guests.size==4 && guests.none?(&:nil?)
      Thread.current[KEY]=true
      begin
        trainer.party=guests+original
        Paldea02.note("PALDEA_QA_FINALE_TMP_TEAM #{role} level=#{level} #{trainer.party.map(&:species).inspect}")
        result=super
        Paldea02.note("PALDEA_QA_FINALE_TMP_RESULT #{role} #{result.inspect}")
        result
      ensure
        trainer.party=original
        Thread.current[KEY]=nil
        Paldea02.note("PALDEA_QA_FINALE_ORIGINAL_PARTY_RESTORED #{role}")
      end
    end
  end
  FALLBACK=[
    [:HYDREIGON,:LEVITATE,[:DARKPULSE,:FLAMETHROWER,:EARTHPOWER,:DRAGONPULSE].freeze,:TIMID].freeze,
    [:JELLICENT,:WATERABSORB,[:SHADOWBALL,:SURF,:WILLOWISP,:RECOVER].freeze,:BOLD].freeze,
    [:SYLVEON,:PIXILATE,[:MOONBLAST,:DRAININGKISS,:CALMMIND,:SHADOWBALL].freeze,:MODEST].freeze,
    [:EXCADRILL,:MOLDBREAKER,[:EARTHQUAKE,:IRONHEAD,:ROCKSLIDE,:SWORDSDANCE].freeze,:JOLLY].freeze
  ].freeze
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaStarfall) && defined?(PaldeaQARuchbahWaveCoverage) &&
      PaldeaQARuchbahWaveCoverage.respond_to?(:make)
    return true if @armed
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    PaldeaStarfall.singleton_class.prepend(EventTeam) unless PaldeaStarfall.singleton_class.ancestors.include?(EventTeam)
    @armed=true
    Paldea02.note("PALDEA_QA_FINALE_RETRY_TEAM_BOUND")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_QA_FINALE_RETRY_TEAM_SKIPPED",e)
    false
  end
end
PaldeaQAFinaleRetryTeam.bind!
