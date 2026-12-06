module BlueUnovaCasteliaBurgh
  TYPE=:UNOVA_QA_KANTO_CASTELIA_BURGH
  ITEM=:UNOVA_QA_TM_STRUGGLE_BUG
  STAND=[15,4].freeze
  WON="CASTELIA_BURGH_DEFEATED".freeze
  PAID="CASTELIA_BURGH_TM_DELIVERED".freeze
  INSECT="INSECT".freeze

  def self.build_foe
    foe=NPCTrainer.new("Burgh",TYPE)
    foe.party.replace(BlueUnovaCasteliaContract::BURGH.map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe
  end

  def self.play
    switches=BlueUnovaCasteliaSwitches
    return false if @playing || $DEBUG || !switches.table($game_map) || !$game_player ||
      [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    records=switches.records
    return false unless state && records
    local=records.fetch("UNOVA",[])
    return false unless (0...BlueUnovaCasteliaSwitches::ROWS.size).all? { |i| switches.complete?(local,i) } &&
      BlueUnovaCasteliaSwitches::ROWS.all? { |y| switches.table($game_map)[15,y,1]==0 } && !local.include?(PAID)
    item=GameData::Item.try_get(ITEM)
    return false unless item && item.is_TM? && item.move==:STRUGGLEBUG && $bag
    @playing=true
    begin
      already_won=BlueRegions.local_achievements(state,"UNOVA").include?(INSECT)
      if !local.include?(WON)
        return false if already_won || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(build_foe)==1 && BlueRegions.award(state,"UNOVA",INSECT)
        local=local+[WON]
        records["UNOVA"]=local
      else
        return false unless already_won
      end
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      records["UNOVA"]=local+[PAID]
      pbMessage("Burgh: Esta máquina ensina Struggle Bug. Você pode usá-la na sua equipe.")
      true
    ensure
      @playing=false
    end
  end
end
