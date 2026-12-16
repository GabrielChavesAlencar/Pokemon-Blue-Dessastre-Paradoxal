# frozen_string_literal: true

module Hisui
  # Generates four detached touch pages and links them only during QA.
  # No hardcoded MapID, event position, raw transfer command or file write.
  class BlueOpeningDoorEvents
    SCRIPT = "Hisui::BlueOpeningDoorEvents.dispatch(self)".freeze
    TOUCH = 1

    def self.compose(links:, maps:, attest_slot:)
      routes = links.endpoints
      return nil unless routes && routes.size == 4 && maps.is_a?(Hash) &&
                        maps.keys.sort == routes.keys.map(&:first).uniq.sort
      staged = {}
      routes.each do |(id, eid), (key, row)|
        map = maps.fetch(id)
        x, y, = row.fetch("threshold")
        return nil unless map.events.is_a?(Hash) &&
                          x.between?(0, map.width - 1) && y.between?(0, map.height - 1)
        events = (staged[id] ||= map.events.dup)
        return nil if events.key?(eid) || events.values.any? { |e| e.x == x && e.y == y }
        return nil unless attest_slot.call(id, eid, key, row, map) == true
        event = RPG::Event.new(x, y)
        event.id = eid
        event.name = event_name(key)
        page = event.pages.first
        page.trigger = TOUCH
        page.through = true
        page.list = [RPG::EventCommand.new(355, 0, [SCRIPT]), RPG::EventCommand.new(0, 0, [])]
        events[eid] = event
      end
      staged.transform_values(&:freeze).freeze
    end

    def self.with_dispatch(dispatcher)
      raise ArgumentError, "existing Hisui door session" if @dispatcher
      @dispatcher = dispatcher
      begin
        yield
      ensure
        @dispatcher = nil
      end
    end

    def self.event_name(key)
      "HISUI_DOOR_#{key.upcase.tr('-', '_')}"
    end

    def self.dispatch(interpreter)
      return :blocked unless @dispatcher && $game_map && interpreter && interpreter.respond_to?(:running?) &&
                             interpreter.running?
      id = interpreter.instance_variable_get(:@event_id)
      map_id = interpreter.instance_variable_get(:@map_id)
      return :unbound unless id.is_a?(Integer) && id.positive? && map_id == $game_map.map_id &&
                             $game_map.events.key?(id)
      @dispatcher.call(map_id, id)
    end
  end
end
