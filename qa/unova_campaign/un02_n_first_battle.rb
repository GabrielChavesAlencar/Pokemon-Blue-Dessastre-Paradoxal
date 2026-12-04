module BlueUnovaFirstN
  PREVIOUS = BlueUnovaPlasmaSpeech::DONE
  DONE = "UNOVA_U07_N_FIRST_BATTLE".freeze
  APPROACH = [20,15].freeze
  TYPE = :KANTOIAN_FRLG_RUIN_MANIAC # Authorized provisional art/type; never a BW2 roster.
  SPECIES = :PURRLOIN
  LEVEL = 7
  MOVES = [:SCRATCH,:GROWL].freeze
  CHALLENGE = "N: Quero ouvir o que seus Pokémon têm a dizer durante uma batalha.".freeze

  def self.build_foe
    foe=NPCTrainer.new("N",TYPE)
    pokemon=Pokemon.new(SPECIES,LEVEL)
    pokemon.gender=0
    pokemon.moves.replace(MOVES.map { |id| Pokemon::Move.new(id) })
    pokemon.calc_stats
    foe.party.replace([pokemon])
    foe.items=[]
    foe.lose_text="N: Ainda preciso ouvir mais Pokémon."
    foe
  end

  def self.battle_outcome
    setBattleRule("single","canlose","nomoney")
    TrainerBattle.start_core(build_foe)
  end

  def self.play
    return false if @playing
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[PREVIOUS]==true && state[DONE].nil?
    return false unless $game_map && $game_map.map_id==4005 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    return false if $DEBUG || !$player || $player.able_pokemon_count<1
    @playing=true
    begin
      pbMessage(CHALLENGE)
      return false unless battle_outcome==1
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
