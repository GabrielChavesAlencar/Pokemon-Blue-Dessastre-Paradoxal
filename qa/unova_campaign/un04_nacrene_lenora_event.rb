module BlueUnovaNacreneLenora
  TYPE=:UNOVA_QA_KANTO_NACRENE_LENORA
  ITEM=:UNOVA_QA_TM_RETALIATE
  STAND=[15,6].freeze
  WON="NACRENE_LENORA_DEFEATED".freeze
  PAID="NACRENE_LENORA_RETALIATE_DELIVERED".freeze
  BASIC="BASIC".freeze

  def self.build_foe
    foe=NPCTrainer.new("Lenora",TYPE)
    foe.party.replace(BlueUnovaNacreneContract::PARTIES.fetch(:lenora).map do |species,level,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=1
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe
  end

  def self.play
    lib=BlueUnovaNacreneLibrary
    return false if @playing || $DEBUG || !lib.table($game_map) || !$game_player ||
      [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    events=lib.records
    return false unless state && events && lib.table($game_map)[*BlueUnovaNacreneLibrary::GATE]==0
    local=events.fetch("UNOVA",[])
    return false unless local.include?(BlueUnovaNacreneLibrary::N_DONE) && local.include?(BlueUnovaNacreneLibrary::HAWES) &&
      BlueUnovaNacreneLibrary::STEPS.all? { |step| local.include?(lib.flag(step)) } && !local.include?(PAID)
    @playing=true
    begin
      has_badge=BlueRegions.local_achievements(state,"UNOVA").include?(BASIC)
      if !local.include?(WON)
        return false if has_badge || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(build_foe)==1 && BlueRegions.award(state,"UNOVA",BASIC)
        local=local+[WON]
        events["UNOVA"]=local
      else
        return false unless has_badge
      end
      reward=GameData::Item.try_get(ITEM)
      return false unless reward && reward.is_TM? && reward.move==:RETALIATE && $bag && $bag.quantity(ITEM)==0
      return false unless $bag.add_all(ITEM,1)
      events["UNOVA"]=local+[PAID]
      pbMessage("Lenora: Esta máquina ensina Retaliate. Use-a no momento certo.")
      true
    ensure
      @playing=false
    end
  end
end
