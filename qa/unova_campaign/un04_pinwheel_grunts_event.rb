module BlueUnovaPinwheelGrunts
  TYPE=:UNOVA_QA_KANTO_PINWHEEL_GRUNT
  POS=[[23,17],[15,12],[18,8],[9,7]].map(&:freeze).freeze
  STEPS=%i[grunt1 grunt2 grunt3 grunt4].freeze
  def self.flag(step)
    "PINWHEEL_"+step.to_s.upcase+"_DEFEATED"
  end

  def self.build_foe(index)
    foe=NPCTrainer.new("Recruta Plasma",TYPE)
    foe.id=43110+index
    foe.party.replace(BlueUnovaPinwheelContract::PARTIES.fetch(STEPS.fetch(index)).map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe
  end

  def self.play(index)
    gate=BlueUnovaPinwheelGate
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count<1 ||
      !index.is_a?(Integer) || !(0...STEPS.size).cover?(index) || !gate.table($game_map) || !gate.open? ||
      !$game_player || POS[index]!=[$game_player.x,$game_player.y] || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    events=state.fetch("field_events")
    marks=events.fetch("UNOVA",[])
    return false unless STEPS.take(index).all? { |step| marks.include?(flag(step)) } &&
      STEPS.drop(index).none? { |step| marks.include?(flag(step)) } && GameData::TrainerType.exists?(TYPE)
    @playing=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(build_foe(index))==1
      events["UNOVA"]=marks+[flag(STEPS[index])]
      true
    ensure
      @playing=false
    end
  end
end
