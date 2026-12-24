# Exact Schedar QA checkpoint only. Add temporary type coverage during genuine fights.
# Never release: the original party is restored before any save. No outcome or flags are fabricated.
module PaldeaQASchedarTemporaryCoverage
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="f62a16de30c252547ccb6b356876a42cee699608724bc6e23d87d0bb41eb0161".freeze
  EXPECTED_TEAM=[:MAGNEZONE,:SKELEDIRGE].freeze
  DONORS=[
    [:GARCHOMP,45,:SANDVEIL,[:EARTHQUAKE,:DRAGONCLAW,:CRUNCH,:SWORDSDANCE].freeze,:JOLLY].freeze,
    [:AZUMARILL,45,:HUGEPOWER,[:PLAYROUGH,:LIQUIDATION,:AQUAJET,:BRICKBREAK].freeze,:ADAMANT].freeze
  ].freeze
  EVENT_KEY=:paldea_qa_schedar_temp_coverage

  def self.make(spec)
    species,level,ability,skills,nature=spec
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
      GameData::Nature.exists?(nature) && skills.all?{|m|GameData::Move.exists?(m)}
    p=Pokemon.new(species,level,$player)
    p.nature=nature
    p.ability=ability
    p.moves.clear
    skills.each{|m|p.learn_move(m)}
    p.calc_stats
    p.heal
    return nil unless p.species==species && p.level==level && p.ability_id==ability &&
      p.moves.map(&:id)==skills && p.moves.all?{|m|m.pp==m.total_pp}
    p
  end

  def self.eligible?(role,crew,id,event)
    return false unless crew==:schedar && [:bell,:boss].include?(role) &&
      (!Thread.current[EVENT_KEY]) && BlueKalosAndroidBoot.owned? &&
      Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      $game_map && $game_map.map_id==8059 && $game_player && $PokemonGlobal &&
      $player && $player.party.map(&:species)==EXPECTED_TEAM &&
      PaldeaStarfall.owned?(role,crew,$game_map,event,id,$game_player)
    st=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    k=PaldeaStarfall.method(:key)
    return false unless st[k.call(:schedar,:guard)]==true && st[k.call(:segin,:tm)]==true
    return false if role==:bell && st[k.call(:schedar,:barrage)]==true
    return false if role==:boss && (st[k.call(:schedar,:barrage)]!=true || st[k.call(:schedar,:boss)]==true)
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("SCHEDAR_QA_COVERAGE_CHECK_FAIL",e)
    false
  end

  module EventScope
    def on_event(id,event,role,crew=nil)
      return super unless PaldeaQASchedarTemporaryCoverage.eligible?(role,crew,id,event)
      trainer=$player
      party=trainer.party
      team=PaldeaQASchedarTemporaryCoverage::DONORS.map{|row|PaldeaQASchedarTemporaryCoverage.make(row)}
      return super if team.any?(&:nil?)
      Thread.current[EVENT_KEY]=role
      begin
        trainer.party=team+party
        Paldea02.note("SCHEDAR_QA_TEMP_TEAM #{role} #{trainer.party.map(&:species).inspect}")
        result=super
        Paldea02.note("SCHEDAR_QA_EVENT_RESULT #{role} #{result.inspect}")
        result
      ensure
        trainer.party=party
        Thread.current[EVENT_KEY]=nil
        Paldea02.note("SCHEDAR_QA_ORIGINAL_PARTY_RESTORED")
      end
    end

    def challenge(role,crew,**kw)
      return super unless crew==:schedar && role==:bell && Thread.current[EVENT_KEY]==:bell
      origin=kw.fetch(:battle)
      count=0
      traced=kw.merge(battle:->(tag,party) do
        count+=1
        v=origin.call(tag,party)
        Paldea02.note("SCHEDAR_QA_WAVE_RESULT #{count} #{v.inspect}")
        v
      end)
      super(role,crew,**traced)
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaStarfall)
    PaldeaStarfall.singleton_class.prepend(EventScope) unless PaldeaStarfall.singleton_class.ancestors.include?(EventScope)
    Paldea02.note("SCHEDAR_QA_TEMP_TEAM_BOUND")
    true
  end
end
PaldeaQASchedarTemporaryCoverage.bind!
