# Original Blue dialogue and an isolated BW1 battle; never a Striaton transfer.
module BlueUnovaRoute2Bianca
  MAP_ID = 4047
  APPROACH = [12, 2].freeze
  DONE = "UNOVA_U08_BIANCA_ROUTE2".freeze
  TYPE = :UNOVAIAN_B1W1_BIANCA
  PARTNER = {
    "SNIVY"=>[:OSHAWOTT,[:TACKLE,:TAILWHIP,:WATERGUN].freeze].freeze,
    "TEPIG"=>[:SNIVY,[:TACKLE,:LEER,:VINEWHIP].freeze].freeze,
    "OSHAWOTT"=>[:TEPIG,[:TACKLE,:TAILWHIP,:EMBER].freeze].freeze
  }.freeze
  LEAD = [:LEER,:TACKLE,:ODORSLEUTH].freeze

  def self.build_mon(species, level, moves)
    mon = Pokemon.new(species,level)
    mon.moves.replace(moves.map { |id| Pokemon::Move.new(id) })
    mon
  end

  def self.build_foe(starter)
    return nil unless PARTNER.key?(starter)
    species,moves = PARTNER.fetch(starter)
    foe = NPCTrainer.new("Bianca",TYPE)
    foe.party.replace([build_mon(:LILLIPUP,6,LEAD),build_mon(species,7,moves)])
    foe.items = [:POTION]
    foe.lose_text = "Bianca: Foi uma boa batalha. Até a próxima!"
    foe
  end

  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count < 1
    return false unless $game_map && $game_map.map_id == MAP_ID && $game_player &&
                        [$game_player.x,$game_player.y] == APPROACH && $game_player.direction == 8
    state = BlueUnovaBiancaScene.progress
    return false unless state && state[BlueUnovaFirstN::DONE] == true && !state.key?(DONE)
    foe = build_foe(state[BlueUnovaStarterGift::SPECIES_KEY])
    return false unless foe
    @playing = true
    begin
      pbMessage("Bianca: Antes de Striaton, vamos ver como nossos parceiros se saem?")
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe) == 1
      state[DONE] = true
      true
    ensure
      @playing = false
    end
  end
end
