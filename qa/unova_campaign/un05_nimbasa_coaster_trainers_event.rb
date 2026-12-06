module BlueUnovaNimbasaCoasterTrainers
  TYPE=:UNOVA_QA_KANTO_NIMBASA_GYM_TRAINER
  RIDES={entry: :magnolia,loop: :colette}.freeze
  SWITCH={a: :cody,b: :rolan}.freeze
  def self.flag(name)
    "NIMBASA_COASTER_#{name.to_s.upcase}_DEFEATED"
  end

  def self.fight(name)
    return false if @running || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
    record=BlueUnovaNimbasaCoaster.state
    return false unless record
    local=record.fetch("UNOVA",[])
    return true if local.include?(flag(name))
    actor=NPCTrainer.new(name.to_s.capitalize,TYPE)
    actor.party.replace(BlueUnovaNimbasaBW1::GYM_TRAINERS.fetch(name).map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    @running=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(actor)==1
      record["UNOVA"]=local+[flag(name)]
      true
    ensure
      @running=false
    end
  end

  def self.ride?(section)
    return false unless BlueUnovaNimbasaCoaster.ride?(section)
    guardian=RIDES[section]
    guardian.nil? || fight(guardian)
  end

  def self.press(section)
    return false unless SWITCH.key?(section) && BlueUnovaNimbasaCoaster.at?(BlueUnovaNimbasaCoaster::SWITCHES.fetch(section))
    record=BlueUnovaNimbasaCoaster.state
    return false unless record
    local=record.fetch("UNOVA",[])
    return false if section==:b && !local.include?(BlueUnovaNimbasaCoaster::MARKS[:a])
    return false unless fight(SWITCH.fetch(section))
    BlueUnovaNimbasaCoaster.press(section)
  end
end
