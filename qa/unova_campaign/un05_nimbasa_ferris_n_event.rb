module BlueUnovaNimbasaFerrisN
  TYPE=:UNOVA_QA_KANTO_NIMBASA_N
  ARRIVED="ROUTE4_JUNIPER_NIMBASA_GATE_ULTRABALLS".freeze
  RESCUE="NIMBASA_DAYCARE_PLASMA_DEFEATED".freeze
  BIKE="NIMBASA_DAYCARE_BICYCLE_GIVEN".freeze
  REVEAL="NIMBASA_FERRIS_REVEAL".freeze
  WON="NIMBASA_FERRIS_N_DEFEATED".freeze
  LINES=[
    "N: Da roda-gigante, a cidade vista de cima parece outra. Posso contar algo que poucos sabem.",
    "N: Sou o rei da Equipe Plasma. Ghetsis e eu trabalhamos para separar humanos e Pokémon."
  ].freeze
  def self.at?(point)
    !$DEBUG && $game_map && $game_map.map_id==4038 && $game_player &&
      [$game_player.x,$game_player.y]==point && $game_player.direction==8
  end
  def self.field
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("INSECT")
    record=state.fetch("field_events")
    record if [ARRIVED,RESCUE,BIKE].all? { |mark| record.fetch("UNOVA",[]).include?(mark) }
  end
  def self.reveal
    return false if @busy || !at?([34,25])
    all=field
    return false unless all
    marks=all.fetch("UNOVA",[])
    return false if marks.include?(REVEAL) || marks.include?(WON)
    @busy=true
    begin
      LINES.each { |line| pbMessage(line) }
      all["UNOVA"]=marks+[REVEAL]
      true
    ensure
      @busy=false
    end
  end
  def self.fight
    return false if @busy || !at?([37,25]) || !$player || $player.able_pokemon_count<1 ||
      !GameData::TrainerType.exists?(TYPE)
    all=field
    return false unless all
    marks=all.fetch("UNOVA",[])
    return false unless marks.include?(REVEAL) && !marks.include?(WON)
    foe=NPCTrainer.new("N",TYPE)
    foe.party.replace(BlueUnovaNimbasaBW1::PARTIES.fetch(:ferris_n).map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1
      all["UNOVA"]=marks+[WON]
      true
    ensure
      @busy=false
    end
  end
end
