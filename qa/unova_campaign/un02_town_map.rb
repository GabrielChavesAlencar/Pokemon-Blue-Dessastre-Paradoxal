module BlueUnovaTownMap
  LAB = BlueUnovaJuniperLab::DONE
  DONE = "UNOVA_U07_MOM_TOWN_MAP".freeze
  ITEM = :TOWNMAP
  APPROACH = [24,11].freeze
  MESSAGE = "Mãe: Não esqueça de levar um mapa para descobrir novas cidades.".freeze

  def self.play
    return false if @playing
    state=BlueUnovaBiancaScene.progress
    return false unless state && state[LAB]==true && state[DONE].nil?
    return false unless $game_map && $game_map.map_id==4002 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    return false unless $bag && $bag.respond_to?(:has?) && $bag.respond_to?(:can_add?) && $bag.respond_to?(:add)
    return false unless $bag.has?(ITEM) || $bag.can_add?(ITEM,1)
    @playing=true
    begin
      pbMessage(MESSAGE)
      return false unless $bag.has?(ITEM) || $bag.add(ITEM,1)
      return false unless $bag.has?(ITEM)
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
