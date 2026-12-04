module BlueUnovaStarterGift
  DONE = "UNOVA_U07_STARTER_GIFT".freeze
  SPECIES_KEY = "UNOVA_BW1_CHOSEN_STARTER".freeze
  OPTIONS = [:SNIVY,:TEPIG,:OSHAWOTT].freeze
  APPROACH = [8,6].freeze
  LEVEL = 5
  LINE = "A professora Juniper preparou três Pokémon para você e seus amigos. Escolha com cuidado.".freeze

  def self.play
    return false if @playing || !$PokemonGlobal || !$player || $player.party_full?
    return false unless $game_map && $game_map.map_id==4000 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    raw=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    state=BlueUnovaBiancaScene.progress
    return false if !raw.nil? && !state
    return false if state && (state.key?(DONE) || state.key?(SPECIES_KEY))
    @playing=true
    begin
      names=OPTIONS.map { |species| GameData::Species.get(species).name }
      selected=pbMessage(LINE,names+["Voltar"],4)
      return false unless selected.is_a?(Integer) && selected.between?(0,OPTIONS.length-1)
      return false if $player.party_full?
      species=OPTIONS.fetch(selected)
      pokemon=Pokemon.new(species,LEVEL)
      return false unless pbAddPokemonSilent(pokemon,LEVEL,false) && $player.party.any? { |p| p.equal?(pokemon) }
      state ||= {}
      state[SPECIES_KEY]=species.to_s
      state[DONE]=true
      $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,state)
      true
    ensure
      @playing=false
    end
  end
end
