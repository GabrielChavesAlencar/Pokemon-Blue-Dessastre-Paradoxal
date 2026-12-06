module BlueUnovaR4Cheren
  TYPE=:UNOVA_QA_KANTO_ROUTE4_CHEREN
  STAND=[24,27].freeze
  DONE="ROUTE4_CHEREN_DESERT_DEFEATED".freeze
  REQUIRED=%w[CASTELIA_MUNNA_RETURNED CASTELIA_BURGH_DEFEATED ROUTE4_BIANCA_CASTELIA_GATE_DEFEATED].freeze

  def self.records
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("INSECT")
    events=state.fetch("field_events")
    events if REQUIRED.all? { |flag| events.fetch("UNOVA",[]).include?(flag) }
  end
  def self.at?(point)
    $game_map && $game_map.map_id==4049 && $game_player && [$game_player.x,$game_player.y]==point
  end
  def self.foe(chosen)
    return nil unless %w[SNIVY TEPIG OSHAWOTT].include?(chosen)
    rival=NPCTrainer.new("Cheren",TYPE)
    rival.party.replace(BlueUnovaRoute4Rivals.party(:cheren,chosen.to_sym).map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    rival
  end
  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count<1 ||
      !at?(STAND) || $game_player.direction!=8 || !GameData::TrainerType.exists?(TYPE)
    events=records
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false if marks.include?(DONE)
    row=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    opponent=foe(row["UNOVA_BW1_CHOSEN_STARTER"]) if row.is_a?(Hash)
    return false unless opponent
    @playing=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(opponent)==1
      events["UNOVA"]=marks+[DONE]
      true
    ensure
      @playing=false
    end
  end
end
