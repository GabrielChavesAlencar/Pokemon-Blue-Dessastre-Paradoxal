module BlueUnovaCaptureTutorial
  GROUP = BlueUnovaRouteGroup::DONE
  PROOF = "UNOVA_BW1_JUNIPER_DEMO_COMPLETED".freeze
  DONE = "UNOVA_U07_JUNIPER_CAPTURE_TUTORIAL".freeze
  APPROACH = [10,16].freeze
  ITEM = :POKEBALL
  COUNT = 5
  MESSAGE = "Professora Juniper: Agora vocês podem praticar. Levem estas cinco Poké Bolas.".freeze

  def self.play
    return false if @playing
    state=BlueUnovaBiancaScene.progress
    # Walking here, seeing the group, or finishing Canal does not mint PROOF.
    return false unless state && state[GROUP]==true && state[DONE].nil?
    return false unless $game_map && $game_map.map_id==4004 && $game_player &&
                        [$game_player.x,$game_player.y]==APPROACH && $game_player.direction==8
    return false unless $bag && $bag.respond_to?(:quantity) && $bag.respond_to?(:can_add?) && $bag.respond_to?(:add)
    return false unless $bag.can_add?(ITEM,COUNT)
    @playing=true
    begin
      unless state[PROOF]==true
        return false unless defined?(BlueUnovaCaptureDemo) && BlueUnovaCaptureDemo.run==true
        state[PROOF]=true
      end
      pbMessage(MESSAGE)
      before=$bag.quantity(ITEM)
      return false unless $bag.add(ITEM,COUNT) && $bag.quantity(ITEM)==before+COUNT
      state[DONE]=true
      true
    ensure
      @playing=false
    end
  end
end
