module BlueUnovaCasteliaRaid
  TYPE=:UNOVA_QA_KANTO_CASTELIA_GRUNT
  STAND=[17,16].freeze
  DONE="CASTELIA_PLASMA_GATE_DEFEATED".freeze

  def self.foe
    rival=NPCTrainer.new("Recruta Plasma",TYPE)
    rival.party.replace(BlueUnovaCasteliaContract::RAID.map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    rival
  end

  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count<1 ||
      !$game_map || $game_map.map_id!=4010 || !$game_player || [$game_player.x,$game_player.y]!=STAND ||
      $game_player.direction!=8 || !BlueUnovaPinwheelGate.open? || !GameData::TrainerType.exists?(TYPE)
    records=BlueUnovaFennelCut.regional_state.fetch("field_events")
    local=records.fetch("UNOVA",[])
    return false unless ["PINWHEEL_DRAGON_SKULL_RETURNED",BlueUnovaCasteliaIntro::INTRO,BlueUnovaCasteliaIntro::PIER].
      all? { |k| local.include?(k) } && !local.include?(DONE)
    @playing=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1
      records["UNOVA"]=local+[DONE]
      true
    ensure
      @playing=false
    end
  end
end
