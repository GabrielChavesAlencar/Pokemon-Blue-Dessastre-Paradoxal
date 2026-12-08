# OFFLINE TEST ONLY. Proposed physical grant primitive; not wired to a runtime map or story.
module BlueUnovaMomHardenedQA
  MAP, SLOT = 4001, 3
  ACTOR, APPROACH = [11,7].freeze, [11,8,8].freeze
  ITEM = :XTRANSCEIVER
  DONE = "UNOVA_U07_MOM_XTRANSCEIVER".freeze
  COMMAND = "BlueUnovaMomHardenedQA.handover".freeze

  def self.action_context?
    return false unless defined?(BlueRegions) && $game_map&.map_id == MAP && $game_player
    region = BlueRegions.snapshot
    return false unless region.is_a?(Hash) && region.values_at("initial","current") == ["UNOVA","UNOVA"]
    return false unless [$game_player.x,$game_player.y,$game_player.direction] == APPROACH
    actor = $game_map.events[SLOT]
    interp = pbMapInterpreter
    return false unless actor && actor.id == SLOT && actor.map_id == MAP &&
                        [actor.x,actor.y] == ACTOR && actor.trigger == 0 &&
                        interp.is_a?(Interpreter) && interp.running? && interp.get_self.equal?(actor)
    page = actor.list
    return false unless interp.instance_variable_get(:@event_id) == SLOT &&
                        interp.instance_variable_get(:@map_id) == MAP &&
                        interp.instance_variable_get(:@index) == 0 &&
                        interp.instance_variable_get(:@list).equal?(page) &&
                        page.is_a?(Array) && page.map(&:code) == [355,0] &&
                        page.first.parameters == [COMMAND] && page.last.parameters == []
    # A console/helper call does not count even if the engine already selected e3.
    stack = caller_locations(1,12)
    [[:execute_script,"execute_script"],[:command_355,"command_355"]].all? do |m,label|
      method_path = interp.method(m).source_location&.first
      method_path && stack.any? { |frame| frame.base_label == label && frame.path == method_path }
    end
  end

  def self.handover
    return false if @granting || !action_context? || !$bag
    # This primitive does not accept a story authorization flag. A production caller
    # would still have to authenticate previous battles before exposing the event.
    progress = BlueUnovaBiancaScene.progress
    return false unless progress.is_a?(Hash) && !progress.frozen? && !progress.key?(DONE)
    item = GameData::Item.try_get(ITEM)
    return false unless item && item.id == ITEM && item.is_key_item? &&
                        $bag.quantity(ITEM) == 0 && $bag.can_add?(ITEM,1) == true
    @granting = true
    begin
      # Do not call stock pbReceiveItem: it announces receipt before adding.
      return false unless $bag.add(ITEM,1) == true && $bag.quantity(ITEM) == 1
      progress[DONE] = true
      pbMessage("Você recebeu o Xtransceiver.")
      true
    ensure
      @granting = false
    end
  end
end
