module BlueUnovaFirstCheren
  DONE = "UNOVA_U07_CHEREN_FIRST_BATTLE".freeze
  APPROACH = [12,6].freeze
  TYPE = :UNOVAIAN_B1W1_CHEREN
  COUNTER = {"SNIVY"=>:TEPIG,"TEPIG"=>:OSHAWOTT,"OSHAWOTT"=>:SNIVY}.freeze
  LEVEL = 5
  CHALLENGE = "Cheren: Agora é minha vez. Antes, vou cuidar dos seus Pokémon.".freeze

  def self.build_foe(species)
    foe=NPCTrainer.new("Cheren",TYPE)
    foe.party.replace([Pokemon.new(species,LEVEL)])
    foe.items=[]
    foe.lose_text="Cheren: Ainda temos muito que aprender."
    foe
  end

  def self.play
    return false if @playing || $DEBUG || !$player
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[BlueUnovaStarterGift::DONE]==true &&
                        state[BlueUnovaFirstBianca::DONE]==true && !state.key?(DONE)
    species=COUNTER[state[BlueUnovaStarterGift::SPECIES_KEY]]
    return false unless species && $game_map && $game_map.map_id==4000 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    ready=$player.party.reject(&:egg?)
    return false if ready.empty?
    @playing=true
    begin
      pbMessage(CHALLENGE)
      ready.each(&:heal)
      setBattleRule("single","canlose","nomoney")
      result=TrainerBattle.start_core(build_foe(species))
      return false unless [1,2].include?(result)
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
