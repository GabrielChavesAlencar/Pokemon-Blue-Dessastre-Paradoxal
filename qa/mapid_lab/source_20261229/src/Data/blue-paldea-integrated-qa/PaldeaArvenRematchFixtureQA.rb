# QA battle fixture only: preserves all quest flags and temporary opponents.
# Never release this module or compose it into a normal Paldea build.
module PaldeaArvenRematchFixtureQA
  SLOT="UserData/Paldea02-20261219-8f61-File D.rxdata".freeze
  SEED="7f25096f146d1fd622578a0490f100a1aa949be53fdb0341eeb481933fbe1a18".freeze
  EXTRA=[
    [:TALONFLAME,66,:FLAMEBODY,[:FLAREBLITZ,:BRAVEBIRD,:ROOST,:QUICKATTACK],:JOLLY],
    [:AZUMARILL,67,:HUGEPOWER,[:PLAYROUGH,:LIQUIDATION,:AQUAJET,:BRICKBREAK],:ADAMANT],
    [:GARCHOMP,67,:SANDVEIL,[:EARTHQUAKE,:DRAGONCLAW,:CRUNCH,:SWORDSDANCE],:JOLLY],
    [:GARDEVOIR,67,:SYNCHRONIZE,[:MOONBLAST,:PSYCHIC,:SHADOWBALL,:CALMMIND],:MODEST]
  ].freeze
  def self.eligible?(team)
    return false unless BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      team.equal?(PaldeaLegendsTrail::TEAM) && $game_map && $game_player && $PokemonGlobal && $player &&
      [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==[8028,23,12,4] &&
      $player.party.map(&:species)==[:MAGNEZONE,:SKELEDIRGE]
    st=PaldeaTreasureHunt::A.current_state($PokemonGlobal)
    return false unless st[PaldeaLegendsTrail::LAB]=="Scarlet" && !st[PaldeaLegendsTrail::FINAL] &&
      PaldeaLegendsTrail.ready?($PokemonGlobal)
    PaldeaAndroidDisposableProfile.verify!(SLOT,SEED,BlueMapIDKalosStartSeal.crypto,1_000_000)
    true
  rescue StandardError=>e
    Paldea02.fail_at("ARVEN_QA_REMATCH_SEED_FAIL",e)
    false
  end
  def self.specialist(row)
    species,level,ability,moves,nature=row
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
      GameData::Nature.exists?(nature) && moves.all?{|m|GameData::Move.exists?(m)}
    m=Pokemon.new(species,level,$player)
    m.nature=nature
    m.ability=ability
    m.moves.clear
    moves.each{|s|m.learn_move(s)}
    m.calc_stats
    m.heal
    return m if m.species==species && m.level==level && m.ability_id==ability &&
      m.moves.map(&:id)==moves && m.hp==m.totalhp
    nil
  end
  module BattleOnly
    def native_finale(team)
      return super unless PaldeaArvenRematchFixtureQA.eligible?(team)
      extra=PaldeaArvenRematchFixtureQA::EXTRA.map{|r|PaldeaArvenRematchFixtureQA.specialist(r)}
      unless extra.all?
        Paldea02.note("ARVEN_QA_REMATCH_BUILD_REFUSED")
        return super
      end
      original=$player.party
      copy=original.map(&:clone)
      field=extra.take(1)+copy+extra.drop(1)
      context_player=$player
      begin
        context_player.party=field
        Paldea02.note("ARVEN_QA_REMATCH_TEMP_TEAM "+field.map{|m|[m.species,m.level].join(':')}.join(','))
        outcome=super
        Paldea02.note("ARVEN_QA_REMATCH_OUTCOME #{outcome.inspect}")
        outcome
      ensure
        context_player.party=original
        Paldea02.note("ARVEN_QA_REMATCH_ORIGINAL_PARTY_RESTORED")
      end
    end
  end
end
PaldeaLegendsTrail.singleton_class.prepend(PaldeaArvenRematchFixtureQA::BattleOnly) if BlueKalosAndroidBoot.owned?
