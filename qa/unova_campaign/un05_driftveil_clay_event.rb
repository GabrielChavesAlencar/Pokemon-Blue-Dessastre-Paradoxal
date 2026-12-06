# The Driftveil badge/later Chargestone gift are different events in BW1.
module BlueUnovaDriftveilClay
  TYPE=:UNOVA_QA_KANTO_DRIFTVEIL_CLAY
  STAND=[10,5].freeze
  WON="DRIFTVEIL_CLAY_GYM_DEFEATED".freeze
  LIFTS=%w[DRIFTVEIL_LIFT_ENTRY DRIFTVEIL_LIFT_MINE DRIFTVEIL_LIFT_BEAM DRIFTVEIL_LIFT_LOWER].freeze

  def self.build
    trainer=NPCTrainer.new("Clay",TYPE)
    trainer.party.replace(BlueUnovaDriftveilBW1::PARTY.map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    trainer
  end

  def self.play
    return false if @active || $DEBUG || !$game_map || $game_map.map_id!=4021 ||
      !$game_player || [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8 ||
      !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    badges=BlueRegions.local_achievements(state,"UNOVA")
    return false unless badges.include?("BOLT") && !badges.include?("QUAKE")
    events=state.fetch("field_events")
    marks=events.fetch("UNOVA",[])
    return false if marks.include?(WON) ||
      !([BlueUnovaDriftveilPlasmaClimax::RELEASED]+LIFTS).all? { |mark| marks.include?(mark) }
    @active=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(build)==1
      return false unless BlueRegions.award(state,"UNOVA","QUAKE")
      events["UNOVA"]=marks+[WON]
      true
    ensure
      @active=false
    end
  end
end
