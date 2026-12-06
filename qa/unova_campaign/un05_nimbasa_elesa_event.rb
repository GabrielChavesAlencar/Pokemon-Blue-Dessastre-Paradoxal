module BlueUnovaNimbasaElesa
  TYPE=:UNOVA_QA_KANTO_NIMBASA_ELESA
  ITEM=:UNOVA_QA_TM_VOLT_SWITCH
  STAND=[10,5].freeze
  WON="NIMBASA_ELESA_DEFEATED".freeze
  PAID="NIMBASA_VOLT_SWITCH_TM_DELIVERED".freeze
  def self.build_foe
    foe=NPCTrainer.new("Elesa",TYPE)
    foe.party.replace(BlueUnovaNimbasaBW1::PARTIES.fetch(:elesa).map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe
  end

  def self.play
    return false if @running || $DEBUG || !BlueUnovaNimbasaCoaster.at?(STAND) || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    records=BlueUnovaNimbasaCoaster.state
    return false unless state && records
    local=records.fetch("UNOVA",[])
    require_flags=BlueUnovaNimbasaCoaster::MARKS.values+
      BlueUnovaNimbasaBW1::GYM_TRAINERS.keys.map { |k| BlueUnovaNimbasaCoasterTrainers.flag(k) }
    return false unless require_flags.all? { |mark| local.include?(mark) } && !local.include?(PAID)
    reward=GameData::Item.try_get(ITEM)
    return false unless reward && reward.is_TM? && reward.move==:VOLTSWITCH && $bag
    @running=true
    begin
      badge=BlueRegions.local_achievements(state,"UNOVA").include?("BOLT")
      unless local.include?(WON)
        return false if badge || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(build_foe)==1 && BlueRegions.award(state,"UNOVA","BOLT")
        local=local+[WON]
        records["UNOVA"]=local
      else
        return false unless badge
      end
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      records["UNOVA"]=local+[PAID]
      pbMessage("Elesa: Fique com esta máquina de Volt Switch.")
      true
    ensure
      @running=false
    end
  end
end
