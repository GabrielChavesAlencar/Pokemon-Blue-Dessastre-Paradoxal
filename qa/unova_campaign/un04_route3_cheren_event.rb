# UN04 disposable route event; this file is not loaded by the campaign installer.
module BlueUnovaRoute3Cheren
  # An isolated alias uses the approved interim portrait without loading or replacing the donor's artwork.
  TYPE = :UNOVA_QA_KANTO_CHEREN_ROUTE3
  MAP_ID = 4048
  STAND = [24,15].freeze
  DONE = "ROUTE3_CHEREN_DEFEATED".freeze

  def self.build_foe(starter)
    return nil unless %w[SNIVY TEPIG OSHAWOTT].include?(starter)
    foe=NPCTrainer.new("Cheren",TYPE)
    # Staging follows the source table, not a claimed ROM lead order.
    foe.party.replace(BlueUnovaWellspringContract.cheren(starter.to_sym).map do |species,level,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=0
      mon.item=item if item
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe.lose_text="Cheren: Agora entendi o que preciso melhorar."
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
                        local.include?(BlueUnovaFennelFollowup::GEAR_DELIVERED) && !local.include?(DONE)
    prologue=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    return false unless prologue.is_a?(Hash)
    foe=build_foe(prologue["UNOVA_BW1_CHOSEN_STARTER"])
    return false unless foe
    @playing=true
    begin
      pbMessage("Cheren: Vamos ver como a nossa equipe cresceu desde Striaton.")
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1
      events["UNOVA"]=local+[DONE]
      true
    ensure
      @playing=false
    end
  end
end
