# frozen_string_literal: true
require_relative "opening_native_port"

module Hisui
  # Blue interpreter adapter for the audited opening maps only. Inert until
  # attached by a scoped QA bootstrap. No alias, prepend, global input hook, save
  # write or New Game replacement is installed by loading this file.
  class BlueOpeningInput
    STARTERS = %i[rowlet cyndaquil oshawott].freeze
    CHOICES = ["Rowlet", "Cyndaquil", "Oshawott", "Voltar"].freeze

    def self.dispatch(interpreter)
      @qa_host ? @qa_host.interpret(interpreter) : :unbound
    end

    def self.attach_qa_host(host, qa_authorized:)
      raise ArgumentError, "unverified Hisui QA session" unless qa_authorized == true && host.is_a?(self)
      raise ArgumentError, "existing Hisui interpreter host" if @qa_host
      @qa_host = host
    end

    def self.detach_qa_host(host)
      @qa_host = nil if @qa_host.equal?(host)
    end

    def initialize(runtime:, find_binding:, save_stage:, after_opening: nil)
      @runtime, @find_binding, @save_stage = runtime, find_binding, save_stage
      @after_opening = after_opening
      @busy = false
    end

    def interpret(interpreter)
      return :blocked if @busy || !$game_map || !interpreter || !interpreter.respond_to?(:running?)
      return :blocked unless interpreter.running?
      id = interpreter.instance_variable_get(:@event_id)
      declared_map = interpreter.instance_variable_get(:@map_id)
      native_map = $game_map
      real_map_id = native_map.map_id
      return :unbound unless id.is_a?(Integer) && id > 0 && declared_map == real_map_id
      native_event = native_map.events[id]
      return :unbound unless native_event
      row = @find_binding.call(real_map_id, id)
      return :unbound unless row.is_a?(Hash) && row["owner"] == REGION &&
                             row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                             row["source"] == "reviewed_hisui_opening" &&
                             %w[npc_confirm local_touch].include?(row["trigger_kind"])
      begin
        @busy = true
        # Match an audited follow-up before showing the old rest prompt.
        followup = @after_opening&.call(real_map_id, id, row)
        return followup unless followup.nil?
        if row["action"] == "rest"
          picked = pbMessage("Descansar até o amanhecer?", ["Descansar", "Voltar"], 2)
          return :cancelled unless picked == 0
        end
        return :blocked unless same_native_event?(interpreter, native_map, real_map_id, id, native_event)
        result = @runtime.interact(map_id: real_map_id, event_id: id)
        if result == :awaiting_starter_choice
          picked = pbMessage("Qual Pokémon vai com você?", CHOICES.dup, CHOICES.length)
          return :cancelled unless picked.is_a?(Integer) && picked.between?(0, STARTERS.length - 1)
          # A message can yield while the map reloads or the interpreter is reused.
          return :blocked unless same_native_event?(interpreter, native_map, real_map_id, id, native_event)
          result = @runtime.choose(map_id: real_map_id, event_id: id, species: STARTERS.fetch(picked))
        end
        @save_stage.call(:hisui_opening_session) if %i[advanced starter_chosen handoff_required].include?(result)
        result
      ensure
        @busy = false
      end
    end

    private

    def same_native_event?(interpreter, native_map, map_id, event_id, native_event)
      $game_map.equal?(native_map) && native_map.map_id == map_id && interpreter.running? &&
        interpreter.instance_variable_get(:@map_id) == map_id &&
        interpreter.instance_variable_get(:@event_id) == event_id &&
        native_map.events[event_id].equal?(native_event)
    end
  end

  # Produces a disconnected event object for the map assembler, never appends it
  # to a native map. The list is constant script, not executable JSON strings.
  class BlueOpeningEvent
    CODE_END = 0
    CODE_SCRIPT = 355
    ENTRY = "Hisui::BlueOpeningInput.dispatch(self)".freeze
    TRIGGERS = {"npc_confirm" => 0, "local_touch" => 1}.freeze
    SAFE_ACTIONS = %w[meet_laventon recover_arc_phone practice_laventon enter_jubilife visit_wallflower
                      rest report_to_cyllene hall_laventon].freeze

    def self.detached(row, physical_check:)
      trigger = TRIGGERS[row["trigger_kind"]]
      id, map_id, x, y = row.values_at("event_id", "map_id", "x", "y")
      unless row["owner"] == REGION && row["source"] == "reviewed_hisui_opening" &&
             SAFE_ACTIONS.include?(row["action"]) && trigger &&
             row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
             [map_id, id, x, y].all? { |v| v.is_a?(Integer) } &&
             id > 0 && map_id > 0 && x >= 0 && y >= 0 &&
             physical_check.call(map_id, id, x, y, row) == true
        raise ArgumentError, "only an empty and proven Hisui event slot can be authored"
      end
      event = RPG::Event.new(x, y)
      event.id = id
      event.name = "HISUI_HS01_#{row.fetch("action").upcase}"
      page = event.pages.first
      page.trigger = trigger
      page.list = [RPG::EventCommand.new(CODE_SCRIPT, 0, [ENTRY]), RPG::EventCommand.new(CODE_END, 0, [])]
      event
    end
  end
end
