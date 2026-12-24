# QA only. Ruchbah waves; do not release. Never writes saves, outcomes or timers.
module PaldeaQARuchbahWaveCoverage
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="f33c579213b81c147e30c5ad8c0de7f349f110677fcd6e54061ef048bcef0a5b".freeze
  TEAM=[:SKELEDIRGE,:MAGNEZONE].freeze
  EVENT_KEY=:paldea_qa_ruchbah_wave_coverage
  DONORS=[
    [:SCIZOR,:TECHNICIAN,[:BULLETPUNCH,:IRONHEAD,:XSCISSOR,:SWORDSDANCE].freeze,:ADAMANT].freeze,
    [:METAGROSS,:CLEARBODY,[:IRONHEAD,:THUNDERPUNCH,:ZENHEADBUTT,:EARTHQUAKE].freeze,:ADAMANT].freeze,
    [:TOXTRICITY,:PUNKROCK,[:SLUDGEBOMB,:OVERDRIVE,:BOOMBURST,:VOLTSWITCH].freeze,:MODEST].freeze,
    [:CORVIKNIGHT,:PRESSURE,[:IRONHEAD,:DRILLPECK,:ROOST,:BULKUP].freeze,:IMPISH].freeze
  ].freeze

  def self.make(spec,level,trainer)
    species,ability,moves,nature=spec
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
      GameData::Nature.exists?(nature) && moves.all?{|move|GameData::Move.exists?(move)}
    p=Pokemon.new(species,level,trainer)
    p.nature=nature
    p.ability=ability
    p.moves.clear
    moves.each{|move|p.learn_move(move)}
    p.calc_stats
    p.heal
    return nil unless [p.species,p.level,p.ability_id,p.moves.map(&:id)]==[species,level,ability,moves]
    return nil unless p.moves.all?{|m|m.pp==m.total_pp}
    p
  end

  def self.eligible?(role,crew,id,event)
    return false unless role==:bell && crew==:ruchbah && !Thread.current[EVENT_KEY] &&
      BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      $game_map && $game_map.map_id==8061 && $game_player && $PokemonGlobal &&
      $player && $player.party.map(&:species)==TEAM &&
      PaldeaStarfall.owned?(role,crew,$game_map,event,id,$game_player)
    state=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    key=PaldeaStarfall.method(:key)
    return false unless [:segin,:schedar,:navi,:caph].all?{|c|state[key.call(c,:tm)]==true} &&
      state[key.call(:ruchbah,:guard)]==true && state[key.call(:ruchbah,:barrage)]!=true &&
      state[key.call(:ruchbah,:boss)]!=true
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("RUCHBAH_QA_COVERAGE_CHECK_FAIL",e)
    false
  end

  module EventScope
    def on_event(id,event,role,crew=nil)
      return super unless PaldeaQARuchbahWaveCoverage.eligible?(role,crew,id,event)
      trainer=$player
      party=trainer.party
      level=party.reject(&:egg?).map(&:level).max
      return super unless level && level.between?(1,100)
      recruits=PaldeaQARuchbahWaveCoverage::DONORS.map{|spec|PaldeaQARuchbahWaveCoverage.make(spec,level,trainer)}
      return super unless recruits.size+party.size==6 && recruits.none?(&:nil?)
      Thread.current[EVENT_KEY]=true
      begin
        trainer.party=recruits+party
        Paldea02.note("RUCHBAH_QA_TEMP_TEAM level=#{level} #{trainer.party.map(&:species).inspect}")
        result=super
        Paldea02.note("RUCHBAH_QA_EVENT_RESULT #{result.inspect}")
        result
      ensure
        trainer.party=party
        Thread.current[EVENT_KEY]=nil
        Paldea02.note("RUCHBAH_QA_ORIGINAL_PARTY_RESTORED")
      end
    end

    def challenge(role,crew,**kw)
      return super unless role==:bell && crew==:ruchbah && Thread.current[EVENT_KEY]
      fight=kw.fetch(:battle)
      count=0
      super(role,crew,**kw.merge(battle:->(tag,party){
        count+=1
        v=fight.call(tag,party)
        Paldea02.note("RUCHBAH_QA_WAVE_RESULT #{count} #{v.inspect}")
        v
      }))
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaStarfall)
    PaldeaStarfall.singleton_class.prepend(EventScope) unless PaldeaStarfall.singleton_class.ancestors.include?(EventScope)
    Paldea02.note("RUCHBAH_QA_WAVE_COVERAGE_BOUND")
    true
  end
end
PaldeaQARuchbahWaveCoverage.bind!
