module BlueUnovaRouteGroup
  MOM = BlueUnovaTownMap::DONE
  DONE = "UNOVA_U07_ROUTE1_GROUP".freeze
  CUE = [5,18].freeze
  LINES = [
    "Bianca: Vamos dar o primeiro passo juntos nesta jornada!",
    "Cheren: A Rota 1 nos leva a Accumula. Vamos em frente."
  ].freeze

  def self.play
    return false if @playing
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[MOM]==true && state[DONE].nil?
    return false unless $bag && $bag.respond_to?(:has?) && $bag.has?(BlueUnovaTownMap::ITEM)
    return false unless $game_map && $game_map.map_id==4004 && $game_player &&
                        [$game_player.x,$game_player.y]==CUE
    @playing=true
    begin
      LINES.each { |line| pbMessage(line) }
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
