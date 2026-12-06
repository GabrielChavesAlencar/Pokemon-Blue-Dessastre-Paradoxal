module BlueUnovaCasteliaHarlequins
  TYPE=:UNOVA_QA_KANTO_CASTELIA_HARLEQUIN
  VISIBLE={jack:[12,44],kerry:[12,37]}.freeze
  # Authored placements for the two concealed battles, not claims of ROM coordinates/identities.
  HIDDEN={ [2,:right].freeze=>:rick, [4,:left].freeze=>:louis }.freeze
  def self.flag(role)
    "CASTELIA_HARLEQUIN_#{role.to_s.upcase}_DEFEATED"
  end
  def self.fight(role)
    sw=BlueUnovaCasteliaSwitches
    return false if @fighting || $DEBUG || !$player || $player.able_pokemon_count<1 ||
      !sw.table($game_map) || !GameData::TrainerType.exists?(TYPE)
    records=sw.records
    return false unless records
    local=records.fetch("UNOVA",[])
    return true if local.include?(flag(role))
    foe=NPCTrainer.new(role.to_s.capitalize,TYPE)
    foe.party.replace(BlueUnovaCasteliaContract::HARLEQUINS.fetch(role).map do |species,level,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=0
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    @fighting=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1
      records["UNOVA"]=local+[flag(role)]
      true
    ensure
      @fighting=false
    end
  end
  def self.challenge(role)
    return false unless VISIBLE.key?(role) && $game_player && $game_player.direction==8 &&
      [$game_player.x,$game_player.y]==VISIBLE.fetch(role)
    fight(role)
  end
  def self.switch(index,side)
    sw=BlueUnovaCasteliaSwitches
    return false unless $game_player && [$game_player.x,$game_player.y]==sw.plate(index,side)
    records=sw.records
    return false unless records
    marks=records.fetch("UNOVA",[])
    return false unless (0...index).all? { |k| sw.complete?(marks,k) }
    hidden=HIDDEN[[index,side]]
    return false if hidden && !fight(hidden)
    sw.press(index,side)
  end
end
