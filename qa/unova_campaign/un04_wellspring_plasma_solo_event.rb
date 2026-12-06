# QA-only first Wellspring encounter. The partner battle and return stay separate.
module BlueUnovaWellspringPlasmaSolo
  TYPE=:UNOVA_QA_KANTO_WELLSPRING_PLASMA
  MAP_ID=4076
  STAND=[22,9].freeze
  PREVIOUS="ROUTE3_CHEREN_DEFEATED".freeze
  DONE="WELLSPRING_PLASMA_SINGLE_DEFEATED".freeze

  def self.build_foe
    foe=NPCTrainer.new("Recruta Plasma",TYPE)
    foe.party.replace(BlueUnovaWellspringContract.opponents(:plasma_single).map do |species,level,_item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=0
      mon.ability=:RUNAWAY
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe.lose_text="Recruta Plasma: Meus colegas ainda não chegaram?"
    foe
  end

  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count < 1
    return false unless $game_map && $game_map.map_id==MAP_ID && $game_player &&
                        [$game_player.x,$game_player.y]==STAND && $game_player.direction==8
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    events=state.fetch("field_events")
    local=events.fetch("UNOVA",[])
    return false unless local.include?(BlueUnovaFennelFollowup::RESCUED) &&
                        local.include?(BlueUnovaFennelFollowup::GEAR_DELIVERED) &&
                        local.include?(PREVIOUS) && !local.include?(DONE)
    @playing=true
    begin
      pbMessage("Recruta Plasma: Não vou deixar você avançar.")
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(build_foe)==1
      events["UNOVA"]=local+[DONE]
      true
    ensure
      @playing=false
    end
  end
end
