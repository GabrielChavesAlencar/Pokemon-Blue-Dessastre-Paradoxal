# BW1 Route 7 after Skyla: Cheren first, then Alder hands over the stock HM03.
module BlueUnovaRoute7Surf
  TYPE=:UNOVA_QA_KANTO_ROUTE7_CHEREN
  ITEM=:HM03
  CHEREN=[34,15].freeze
  ALDER=[36,15].freeze
  WON="ROUTE7_CHEREN_TWIST_DEFEATED".freeze
  PAID="ROUTE7_ALDER_SURF_HM_DELIVERED".freeze

  def self.at?(point)
    !$DEBUG && $game_map && $game_map.map_id==4052 && $game_player &&
      [$game_player.x,$game_player.y]==point && $game_player.direction==8
  end

  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("JET")
    f=state.fetch("field_events")
    f if f.fetch("UNOVA",[]).include?("MISTRALTON_SKYLA_DEFEATED")
  end

  def self.foe(choice)
    return nil unless %w[SNIVY TEPIG OSHAWOTT].include?(choice)
    n=NPCTrainer.new("Cheren",TYPE)
    n.party.replace(BlueUnovaRoute7CherenBW1.party(choice.to_sym).map do |species,level,gender,ability,item,moves|
      m=Pokemon.new(species,level)
      m.gender=gender
      m.ability=ability
      m.item=item if item
      m.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      m
    end)
    n
  end

  def self.fight
    return false if @busy || !at?(CHEREN) || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
    events=local
    return false unless events
    flags=events.fetch("UNOVA",[])
    return false if flags.include?(WON)
    row=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    opponent=foe(row["UNOVA_BW1_CHOSEN_STARTER"]) if row.is_a?(Hash)
    return false unless opponent
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(opponent)==1
      events["UNOVA"]=flags+[WON]
      true
    ensure
      @busy=false
    end
  end

  def self.gift
    return false if @busy || !at?(ALDER) || !$bag
    events=local
    return false unless events
    flags=events.fetch("UNOVA",[])
    item=GameData::Item.try_get(ITEM)
    return false unless flags.include?(WON) && !flags.include?(PAID) && item && item.move==:SURF && item.field_use==4
    @busy=true
    begin
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      events["UNOVA"]=flags+[PAID]
      pbMessage("Alder: Levem este HM de Surf para a próxima parte da viagem.")
      true
    ensure
      @busy=false
    end
  end
end
