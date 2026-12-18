# frozen_string_literal: true
require_relative "blue_actor_bindings"

module Hisui
  # Builds new action-button events in a disposable map, not the production map index.
  # Coordinates come only from a native placement review, never from the atlas marker.
  class BlueNPCPages
    NAME = /\Ahs_npc_[a-z0-9_]+\z/
    FACING = [2, 4, 6, 8].freeze
    IDENTIFIER = /\A[a-z][a-z0-9_]*\z/
    COMMAND = "HisuiBlueNPC.dispatch(self)".freeze

    def initialize(port:, actors:, player_state:, readable_tile:, say:, run_action:, live_event: nil)
      @port, @actors, @player_state = port, actors, player_state
      @readable_tile, @say, @run_action = readable_tile, say, run_action
      @live_event = live_event
    end

    # Returns a replacement copy of the events hash, or nil. Caller applies
    # only to the explicitly verified QA map after the entire batch is built.
    def stage(map:, map_id:, placements:)
      return nil unless @port.bind(map_id) && placements.is_a?(Array) && map.events.is_a?(Hash)
      return nil unless defined?(RPG::Event::Page) && defined?(RPG::EventCommand)
      events = map.events.dup
      identities = {}
      names = events.values.map(&:name)
      occupied = events.values.map { |event| [event.x, event.y] }
      placements.each do |row|
        return nil unless reviewed?(map, map_id, row)
        id, x, y, key = row.values_at("event_id", "x", "y", "actor")
        return nil unless key.is_a?(String) && key.match?(IDENTIFIER)
        identity = @actors.demand(key)
        sprite = @actors.overworld(key)
        name = "hs_npc_#{key}"
        return nil unless identity && sprite && name.match?(NAME) && !names.include?(name)
        return nil if identities.key?(identity) || events.key?(id) || occupied.include?([x, y])
        event = RPG::Event.new(x, y)
        event.id, event.name = id, name
        page = RPG::Event::Page.new
        page.graphic.character_name = sprite
        page.graphic.direction = row.fetch("facing")
        page.trigger, page.through = 0, false
        page.list = [RPG::EventCommand.new(355, 0, [COMMAND]), RPG::EventCommand.new(0, 0, [])]
        event.pages.replace([page])
        events[id] = event
        identities[identity] = true
        names << name
        occupied << [x, y]
      end
      events
    end

    # Router for the fixed command: caller supplies the actual current
    # native event; compiled action/dialogue comes from the scoped manifest.
    def interact(map_id:, event_id:, event_name:, bindings:)
      return :blocked unless event_id.is_a?(Integer) && event_id.positive? && event_name.to_s.match?(NAME)
      slot = [map_id, event_id].freeze
      origin = npc_revision(map_id)
      row = bindings[slot]
      return :blocked unless origin && row.is_a?(Hash) && event_name == "hs_npc_#{row["actor"]}"
      state = @player_state.call(map_id, event_id)
      return :blocked unless state && state[:eligible] == true && state[:adjacent] == true &&
                             state[:facing_event] == true && !state[:busy]
      # Eligibility may yield while the host changes maps or event pages.
      # A replaced binding must be handled by a fresh player interaction.
      return :blocked if @live_event && @live_event.call(map_id, event_id) != true
      return :blocked unless npc_revision(map_id) == origin && bindings[slot].equal?(row) &&
                             event_name == "hs_npc_#{row["actor"]}"
      return @run_action.call(row, state) if row["action"]
      line = row["dialogue"]
      return :blocked unless line.is_a?(String) && !line.empty?
      @say.call(line)
      :dialogue
    end

    private

    def npc_revision(map_id)
      sha = @port.bind(map_id)&.fetch("map_sha256", nil)
      sha.dup.freeze if sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/)
    end

    def reviewed?(map, map_id, row)
      return false unless row.is_a?(Hash) && row["map_id"] == map_id && row["reviewed"] == true
      id, x, y = row.values_at("event_id", "x", "y")
      id.is_a?(Integer) && id.positive? && x.is_a?(Integer) && x.between?(0, map.width - 1) &&
        y.is_a?(Integer) && y.between?(0, map.height - 1) && FACING.include?(row["facing"]) &&
        @readable_tile.call(map, map_id, x, y, row) == true
    end
  end
end

# Installed only by the Hisui QA host. The generic event command contains no
# mutable payload; native event identity is checked against the active host.
module HisuiBlueNPC
  def self.dispatch(interpreter)
    return :blocked unless $game_map && interpreter && interpreter.respond_to?(:running?) && interpreter.running?
    dispatcher = @qa_dispatcher
    return :blocked unless dispatcher
    map_id = interpreter.instance_variable_get(:@map_id)
    event_id = interpreter.instance_variable_get(:@event_id)
    return :blocked unless map_id == $game_map.map_id && event_id.is_a?(Integer) && event_id.positive?
    event = $game_map.events[event_id]
    return :blocked unless event
    record = event.instance_variable_get(:@event)
    name = event.respond_to?(:name) ? event.name : (record.name if record.respond_to?(:name))
    return :blocked unless name.is_a?(String)
    dispatcher.call(map_id, event_id, name)
  end

  def self.with_qa_dispatcher(dispatcher)
    raise ArgumentError, "invalid or nested dispatcher" unless dispatcher.respond_to?(:call) && !@qa_dispatcher
    begin
      @qa_dispatcher = dispatcher
      yield
    ensure
      @qa_dispatcher = nil
    end
  end
end
