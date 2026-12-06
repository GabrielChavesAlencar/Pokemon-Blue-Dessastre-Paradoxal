module BlueUnovaNacreneN
  TYPE=:UNOVA_QA_KANTO_NACRENE_N
  MAP_ID=4035
  STAND=[19,9].freeze
  REQUIRED=%w[DREAMYARD_C_GEAR_DELIVERED ROUTE3_CHEREN_DEFEATED WELLSPRING_PLASMA_SINGLE_DEFEATED
              WELLSPRING_PLASMA_PARTNER_DEFEATED WELLSPRING_RETURN_COMPLETE].freeze
  DONE="NACRENE_N_DEFEATED".freeze

  def self.build_foe
    foe=NPCTrainer.new("N",TYPE)
    foe.party.replace(BlueUnovaNacreneContract::PARTIES.fetch(:n).map do |species,level,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=0
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe.lose_text="N: Ainda vou encontrar as respostas que procuro."
    foe
  end

  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count<1 ||
      !$game_map || $game_map.map_id!=MAP_ID || !$game_player ||
      [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    events=state.fetch("field_events")
    local=events.fetch("UNOVA",[])
    return false unless REQUIRED.all? { |flag| local.include?(flag) } && !local.include?(DONE)
    return false unless GameData::TrainerType.exists?(TYPE)
    @playing=true
    begin
      pbMessage("N: Quero ouvir mais uma vez o que seus Pokémon têm a dizer.")
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(build_foe)==1
      events["UNOVA"]=local+[DONE]
      true
    ensure
      @playing=false
    end
  end
end
