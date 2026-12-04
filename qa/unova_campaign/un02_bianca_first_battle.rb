module BlueUnovaFirstBianca
  DONE = "UNOVA_U07_BIANCA_FIRST_BATTLE".freeze
  APPROACH = [10,6].freeze
  TYPE = :UNOVAIAN_B1W1_BIANCA
  COUNTER = {"SNIVY"=>:OSHAWOTT,"TEPIG"=>:SNIVY,"OSHAWOTT"=>:TEPIG}.freeze
  LEVEL = 5
  CHALLENGE = "Bianca: Vamos conhecer nossos parceiros numa batalha!".freeze

  def self.build_foe(species)
    foe=NPCTrainer.new("Bianca",TYPE)
    foe.party.replace([Pokemon.new(species,LEVEL)])
    foe.items=[]
    foe.lose_text="Bianca: Foi a nossa primeira batalha!"
    foe
  end

  def self.play
    return false if @playing || $DEBUG || !$player || $player.able_pokemon_count<1
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[BlueUnovaStarterGift::DONE]==true && !state.key?(DONE)
    species=COUNTER[state[BlueUnovaStarterGift::SPECIES_KEY]]
    return false unless species && $game_map && $game_map.map_id==4000 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    @playing=true
    begin
      pbMessage(CHALLENGE)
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
