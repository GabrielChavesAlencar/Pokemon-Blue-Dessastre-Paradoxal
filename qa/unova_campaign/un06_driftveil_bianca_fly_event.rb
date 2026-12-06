# BW1 seam between Clay and Route 6; gives the stock HM without enabling field flight.
module BlueUnovaDriftveilBiancaFly
  TYPE=:UNOVA_QA_KANTO_DRIFTVEIL_BIANCA
  ITEM=:HM02
  STAND=[4,14].freeze
  WON="DRIFTVEIL_BIANCA_POST_CLAY_DEFEATED".freeze
  PAID="DRIFTVEIL_BIANCA_FLY_HM_DELIVERED".freeze

  def self.at?(point)
    !$DEBUG && $game_map && $game_map.map_id==4019 && $game_player &&
      [$game_player.x,$game_player.y]==point
  end

  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    f=state.fetch("field_events")
    f if f.fetch("UNOVA",[]).include?(BlueUnovaDriftveilClay::WON)
  end

  def self.route_open?
    f=local
    at?([0,14]) && f && [WON,PAID].all? { |flag| f.fetch("UNOVA",[]).include?(flag) }
  end

  def self.foe(chosen)
    return nil unless %w[SNIVY TEPIG OSHAWOTT].include?(chosen)
    rival=NPCTrainer.new("Bianca",TYPE)
    rival.party.replace(BlueUnovaDriftveilBiancaBW1.party(chosen.to_sym).map do |species,level,gender,ability,item,moves|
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
    return false if @running || !at?(STAND) || $game_player.direction!=8 || !$bag
    events=local
    return false unless events
    flags=events.fetch("UNOVA",[])
    reward=GameData::Item.try_get(ITEM)
    return false if flags.include?(PAID) || !reward || reward.move!=:FLY || reward.field_use!=4
    @running=true
    begin
      unless flags.include?(WON)
        return false unless $player && $player.able_pokemon_count>0 && GameData::TrainerType.exists?(TYPE)
        row=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
        rival=foe(row["UNOVA_BW1_CHOSEN_STARTER"]) if row.is_a?(Hash)
        return false unless rival
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(rival)==1
        flags=flags+[WON]
        events["UNOVA"]=flags
      end
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      events["UNOVA"]=flags+[PAID]
      pbMessage("Bianca: Pode ficar com este HM de Fly.")
      true
    ensure
      @running=false
    end
  end
end
