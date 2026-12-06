module BlueUnovaNimbasaDaycare
  TYPE=:UNOVA_QA_KANTO_NIMBASA_GRUNT
  ITEM=:BICYCLE
  PLASMA="NIMBASA_DAYCARE_PLASMA_DEFEATED".freeze
  BIKE="NIMBASA_DAYCARE_BICYCLE_GIVEN".freeze
  ARRIVED="ROUTE4_JUNIPER_NIMBASA_GATE_ULTRABALLS".freeze

  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("INSECT")
    flags=state.fetch("field_events")
    flags if flags.fetch("UNOVA",[]).include?(ARRIVED)
  end
  def self.at?(pos)
    !$DEBUG && $game_map && $game_map.map_id==4038 && $game_player &&
      [$game_player.x,$game_player.y]==pos && $game_player.direction==8
  end
  def self.fight
    return false if @running || !at?([21,31]) || !$player || $player.able_pokemon_count<1 ||
      !GameData::TrainerType.exists?(TYPE)
    records=local
    return false unless records
    flags=records.fetch("UNOVA",[])
    return false if flags.include?(PLASMA)
    rival=NPCTrainer.new("Recruta Plasma",TYPE)
    rival.party.replace(BlueUnovaNimbasaBW1::PARTIES.fetch(:daycare_plasma).map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    @running=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(rival)==1
      records["UNOVA"]=flags+[PLASMA]
      true
    ensure
      @running=false
    end
  end
  def self.gift
    return false if @running || !at?([23,32]) || !$bag || !GameData::Item.exists?(ITEM)
    records=local
    return false unless records
    flags=records.fetch("UNOVA",[])
    return false unless flags.include?(PLASMA) && !flags.include?(BIKE)
    @running=true
    begin
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      records["UNOVA"]=flags+[BIKE]
      pbMessage("Criador: Você me ajudou muito. Aceite esta bicicleta.")
      true
    ensure
      @running=false
    end
  end
end
