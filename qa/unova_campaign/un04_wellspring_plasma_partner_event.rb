# First BW1 Multi Battle; scoped partner and two independent foe trainers.
module BlueUnovaWellspringPlasmaPartner
  TYPE=:UNOVA_QA_KANTO_WELLSPRING_PLASMA
  ALLY=:UNOVA_QA_KANTO_WELLSPRING_CHEREN
  MAP_ID=4076
  STAND=[22,9].freeze
  PREVIOUS="ROUTE3_CHEREN_DEFEATED".freeze
  SOLO="WELLSPRING_PLASMA_SINGLE_DEFEATED".freeze
  DONE="WELLSPRING_PLASMA_PARTNER_DEFEATED".freeze
  ALLIES={
    "SNIVY"=>[:TEPIG,:BLAZE,%i[EMBER DEFENSECURL ODORSLEUTH].freeze].freeze,
    "TEPIG"=>[:OSHAWOTT,:TORRENT,%i[WATERGUN TAILWHIP WATERSPORT].freeze].freeze,
    "OSHAWOTT"=>[:SNIVY,:OVERGROW,%i[TACKLE LEER VINEWHIP GROWTH].freeze].freeze
  }.freeze
  PURRLOIN=%i[SCRATCH GROWL ASSIST SANDATTACK].freeze

  def self.pokemon(species,level,item,moves,ability)
    mon=Pokemon.new(species,level)
    mon.gender=0
    mon.item=item if item
    mon.ability=ability
    mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
    mon
  end

  def self.ally_party(starter)
    return nil unless ALLIES.key?(starter)
    species,ability,moves=ALLIES.fetch(starter)
    [pokemon(species,14,:ORANBERRY,moves,ability),pokemon(:PURRLOIN,12,nil,PURRLOIN,:UNBURDEN)]
  end

  def self.foes
    BlueUnovaWellspringContract.opponents(:plasma_partner_double).each_with_index.map do |row,i|
      species,level,item,moves=row
      foe=NPCTrainer.new("Recruta Plasma",TYPE)
      foe.id=42081+i
      foe.party.replace([pokemon(species,level,item,moves,:RUNAWAY)])
      foe.lose_text="Recruta Plasma: Vamos embora."
      foe
    end
  end

  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count < 1
    return false unless $game_map && $game_map.map_id==MAP_ID && $game_player &&
                        [$game_player.x,$game_player.y]==STAND && $game_player.direction==8
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    events=state.fetch("field_events")
    local=events.fetch("UNOVA",[])
    return false unless [BlueUnovaFennelFollowup::RESCUED,BlueUnovaFennelFollowup::GEAR_DELIVERED,
                         PREVIOUS,SOLO].all? { |name| local.include?(name) } && !local.include?(DONE)
    return false unless GameData::TrainerType.exists?(TYPE) && GameData::TrainerType.exists?(ALLY)
    previous_partner=$PokemonGlobal.partner
    return false unless previous_partner.nil?
    prologue=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    party=ally_party(prologue["UNOVA_BW1_CHOSEN_STARTER"]) if prologue.is_a?(Hash)
    return false unless party
    @playing=true
    begin
      pbMessage("Cheren: Eu cuido de um deles. Vamos juntos.")
      $PokemonGlobal.partner=[ALLY,"Cheren",42080,party]
      setBattleRule("double","canlose","nomoney")
      return false unless TrainerBattle.start_core(*foes)==1
      events["UNOVA"]=local+[DONE]
      true
    ensure
      $PokemonGlobal.partner=previous_partner
      @playing=false
    end
  end
end
