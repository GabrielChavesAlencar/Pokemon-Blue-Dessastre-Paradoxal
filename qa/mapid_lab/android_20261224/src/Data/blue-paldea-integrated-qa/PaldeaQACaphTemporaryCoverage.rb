# Exact Caph QA checkpoint only. Add temporary type coverage during genuine fights.
# Never release: the original party is restored before any save. No outcome or flags are fabricated.
module PaldeaQACaphTemporaryCoverage
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="eaa9b98cfb154e54cdf3a5e5d3d683f6f8dcf57553284baac8692603dd7fd0cd".freeze
  BOSS_SEED="e41a1813cc5a96c0ef574fbd5bc096fd348e51bb9fcc6443706b105749885962".freeze
  EXPECTED_TEAM=[:MAGNEZONE,:SKELEDIRGE].freeze
  DONORS=[
    [:GARDEVOIR,61,:SYNCHRONIZE,[:MOONBLAST,:PSYCHIC,:MYSTICALFIRE,:SHADOWBALL].freeze,:MODEST].freeze,
    [:CROBAT,60,:INNERFOCUS,[:AIRSLASH,:CROSSPOISON,:GIGADRAIN,:UTURN].freeze,:TIMID].freeze
  ].freeze
  EVENT_KEY=:paldea_qa_caph_temp_coverage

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
    return false unless crew==:caph && [:bell,:boss].include?(role) &&
      (!Thread.current[EVENT_KEY]) && BlueKalosAndroidBoot.owned? &&
      Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      $game_map && $game_map.map_id==8062 && $game_player && $PokemonGlobal &&
      $player && $player.party.map(&:species)==EXPECTED_TEAM &&
      PaldeaStarfall.owned?(role,crew,$game_map,event,id,$game_player)
    st=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    k=PaldeaStarfall.method(:key)
    return false unless st[k.call(:caph,:guard)]==true && [:segin,:schedar,:navi].all?{|crew_key| st[k.call(crew_key,:tm)]==true}
    return false if role==:bell && st[k.call(:caph,:barrage)]==true
    return false if role==:boss && (st[k.call(:caph,:barrage)]!=true || st[k.call(:caph,:boss)]==true)
    PaldeaAndroidDisposableProfile.verify!(SLOT,role==:boss ? BOSS_SEED : SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("CAPH_QA_COVERAGE_CHECK_FAIL",e)
    false
  end

  module EventScope
    def on_event(id,event,role,crew=nil)
      return super unless PaldeaQACaphTemporaryCoverage.eligible?(role,crew,id,event)
      trainer=$player
      party=trainer.party
      team=PaldeaQACaphTemporaryCoverage::DONORS.map{|row|PaldeaQACaphTemporaryCoverage.make(row)}
      return super if team.any?(&:nil?)
      Thread.current[EVENT_KEY]=role
      begin
        trainer.party=team+party
        Paldea02.note("CAPH_QA_TEMP_TEAM #{role} #{trainer.party.map(&:species).inspect}")
        result=super
        Paldea02.note("CAPH_QA_EVENT_RESULT #{role} #{result.inspect}")
        result
      ensure
        trainer.party=party
        Thread.current[EVENT_KEY]=nil
        Paldea02.note("CAPH_QA_ORIGINAL_PARTY_RESTORED")
      end
    end

    def challenge(role,crew,**kw)
      return super unless crew==:caph && role==:bell && Thread.current[EVENT_KEY]==:bell
      origin=kw.fetch(:battle)
      count=0
      traced=kw.merge(battle:->(tag,party) do
        count+=1
        v=origin.call(tag,party)
        Paldea02.note("CAPH_QA_WAVE_RESULT #{count} #{v.inspect}")
        v
      end)
      super(role,crew,**traced)
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaStarfall)
    PaldeaStarfall.singleton_class.prepend(EventScope) unless PaldeaStarfall.singleton_class.ancestors.include?(EventScope)
    Paldea02.note("CAPH_QA_TEMP_TEAM_BOUND")
    true
  end
end
PaldeaQACaphTemporaryCoverage.bind!
