# J20 optional local console; deliberately not loaded or registered here.
# The stock Essentials 21.1 minigame owns play, scoring and virtual Coins.
module BlueJohtoVoltorbFlip
  ART = %w[tiles cursor explosion flipAnimation numbersSmall numbersScore].freeze
  GRAPHICS_ROOT = "Graphics/UI/Voltorb Flip/".freeze

  def self.play(map_id, event_id, x, y, stand_x, stand_y)
    return false if @playing || !console?(map_id, event_id, x, y, stand_x, stand_y)
    return false unless native_screen_ready?
    @playing = true
    begin
      return false unless pbConfirmMessage(_INTL("Jogar Voltorb Flip nesta mesa?"))
      return false unless console?(map_id, event_id, x, y, stand_x, stand_y) && native_screen_ready?
      pbVoltorbFlip
      true
    ensure
      @playing = false
    end
  end

  def self.console?(map_id, event_id, x, y, stand_x, stand_y)
    return false unless [map_id, event_id, x, y, stand_x, stand_y].all? { |id| id.is_a?(Integer) } &&
                        map_id > 0 && event_id > 0 && [x, y, stand_x, stand_y].all? { |id| id >= 0 } &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        defined?(BlueJohtoPilot) && $game_map && $game_map.map_id == map_id &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    state = BlueJohtoPilot.regional_state
    flags = state["johto_pilot"] if state
    return false unless flags.is_a?(Hash) && flags["ilex_passed"] == true
    console = $game_map.events[event_id]
    return false unless console && console.id == event_id && console.x == x && console.y == y &&
                        $game_player.x == stand_x && $game_player.y == stand_y &&
                        $game_player.pbFacingEvent(true).equal?(console)
    commands = console.list if console.respond_to?(:list)
    script = "BlueJohtoVoltorbFlip.play(#{map_id},#{event_id},#{x},#{y},#{stand_x},#{stand_y})"
    commands.is_a?(Array) && commands.length == 2 && commands[0].code == 355 &&
      commands[0].parameters == [script] && commands[1].code == 0
  end

  def self.native_screen_ready?
    return false unless defined?(::VoltorbFlip) && defined?(::VoltorbFlipScreen) &&
                        defined?(::Settings::MAX_COINS) && Settings::MAX_COINS.is_a?(Integer) &&
                        Settings::MAX_COINS > 0 &&
                        defined?(::Graphics) && Graphics.width >= 512 && Graphics.height >= 384 &&
                        respond_to?(:pbVoltorbFlip, true) && respond_to?(:pbResolveBitmap, true) &&
                        defined?(GameData::Item) && GameData::Item.respond_to?(:try_get) &&
                        $bag && $bag.respond_to?(:has?) && $player && $player.respond_to?(:coins)
    item = GameData::Item.try_get(:COINCASE)
    return false unless item && item.respond_to?(:is_key_item?) && item.is_key_item? &&
                        $bag.has?(:COINCASE)
    coins = $player.coins
    return false unless coins.is_a?(Integer) && (0...Settings::MAX_COINS).cover?(coins)
    (ART + [_INTL("Voltorb Flip bg"), _INTL("memo")]).all? do |stem|
      !!pbResolveBitmap(GRAPHICS_ROOT + stem)
    end
  end

  private_class_method :console?, :native_screen_ready?
end
