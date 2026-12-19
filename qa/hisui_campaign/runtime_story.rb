# frozen_string_literal: true
require_relative "runtime_events"

module Hisui
  # Calls the host-neutral campaign logic from audited native events. The host
  # supplies synchronous handlers, which return evidence only after real engine actions.
  class StoryRuntime
    CRAFTWORKS_RIVAL_STEPS = {
      "craftworks" => "dialogue", "craft" => "craft"
    }.freeze
    def initialize(port:, catalog:, bindings:, handlers:, ready:, after_commit: nil)
      @port, @catalog, @bindings, @handlers, @ready = port, catalog, bindings, handlers, ready
      @after_commit = after_commit
      @busy = false
    end

    def interact(map_id:, event_id:)
      map = @port.bind(map_id)
      return :pass_to_base unless map
      return :hisui_busy if @busy
      row = @bindings[[map_id, event_id]]
      return :hisui_unbound unless row.is_a?(Hash) && row["owner"] == REGION &&
                                   row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
      id, step_key, place = row.values_at("mission", "step", "place")
      mission = @catalog.missions[id]
      return :hisui_unbound unless mission && Array(map["places"]).include?(place)
      steps = mission.fetch("steps")
      if row.key?("native_story_route")
        step_key = craftworks_rival_step(row, map, steps)
        return :hisui_unbound unless step_key
        return :hisui_completed if step_key == :done
      end
      step = steps.find { |candidate| candidate["key"] == step_key && candidate["place"] == place }
      return :hisui_unbound unless step
      return :hisui_completed if @port.progress.completed.include?(id)

      kind = step.fetch("kind")
      action = @handlers[kind]
      return :hisui_handler_missing unless action.respond_to?(:call)

      current = @port.progress.current_step(id)
      if current.nil?
        return :hisui_not_ready unless step.equal?(steps.first) || (id == 21 && steps.first(3).include?(step))
        return :hisui_not_ready unless @port.progress.begin_mission(id) == :started
        current = @port.progress.current_step(id)
      end
      if id == 21 && steps.first(3).include?(step) && steps.first(3).include?(current)
        return :hisui_completed if @port.progress.fact?("caught:#{step.fetch('battle')}")
      else
        return :hisui_not_ready unless current.equal?(step)
      end

      battle_key = step["battle"]
      fight = if id == 21
                # Bind the reviewed cave event to its own pending opponent.
                # If no match exists, stop before native preflight or battle.
                @port.progress.selected_fight(id, step_key: step_key)
              else
                @catalog.fight(battle_key, clan: @port.progress.clan)
              end
      return :hisui_unbound if id == 21 && !(fight.is_a?(Hash) && fight["species"] == battle_key.to_s.upcase)

      args = {
        mission: id, key: step_key, map_id: map_id, event_id: event_id, place: place, actor: step["actor"],
        requirements: Array(step["requires"]).dup.freeze, grants: Array(step["grant"]).dup.freeze,
        battle_key: battle_key, fight: fight
      }.freeze
      @busy = true
      begin
        # Read-only preflight checks native inventory, clock, battle ownership and
        # other preconditions BEFORE awarding items, consuming resources or battling.
        return :hisui_not_ready unless @ready.call(args, @port.progress) == true
        evidence = action.call(args)
        return :hisui_cancelled unless evidence.is_a?(Hash)
        result = if id == 26 && step_key == "volo"
                   @port.progress.finish_volo_chain(evidence)
                 else
                   @port.story_result(map_id: map_id, mission: id, step_key: step_key, place: place,
                                      kind: kind, evidence: evidence, actor: step["actor"])
                 end
        @after_commit&.call(args, result) if [:advanced, :completed].include?(result)
        result
      ensure
        @busy = false
      end
    end

    private

    # A single reviewed rival event can teach the recipe, then open the first
    # craft on a later interaction. Laventon's Pokédex event remains separate.
    # Unknown routes are rejected rather than interpreting arbitrary step lists.
    def craftworks_rival_step(row, map, steps)
      return nil unless row.values_at("native_story_route", "mission", "step", "place", "actor") ==
                        ["craftworks-rival", 3, "craftworks", "craftworks", "Rei/Akari"] &&
                        map["map_region"] == "jubilife" &&
                        row["map_sha256"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                        row["map_sha256"] == map["map_sha256"]
      expected = CRAFTWORKS_RIVAL_STEPS.map { |key, kind| [key, kind, "craftworks", "Rei/Akari"] }
      return nil unless steps.first(2).map { |step| step.values_at("key", "kind", "place", "actor") } == expected
      return :done if @port.progress.completed.include?(3)
      current = @port.progress.current_step(3)
      return "craftworks" unless current
      key = current.fetch("key")
      CRAFTWORKS_RIVAL_STEPS.key?(key) ? key : :done
    end
  end

  # A stepping portal is separate from the encounter trigger. The adapter submits
  # the actual position; neither the player's next map nor coordinates are user input.
  class GateRuntime
    DIRECTIONS = [2, 4, 6, 8].freeze

    def initialize(port:, gates:, passable:, transfer:, verified_map: nil)
      @port, @gates, @passable, @transfer = port, gates, passable, transfer
      @verified_map = verified_map
      @busy = false
    end

    def cross(map_id:, event_id:, x:, y:, &live_source)
      return :pass_to_base unless @port.bind(map_id)
      return :hisui_busy if @busy
      @busy = true
      begin
        cross_once(map_id, event_id, x, y, live_source)
      ensure
        @busy = false
      end
    end

    private

    def cross_once(map_id, event_id, x, y, live_source)
      return :hisui_unbound unless event_id.is_a?(Integer) && event_id.positive? && cell?([x, y])
      gate = @gates[[map_id, event_id]]
      return :hisui_unbound unless verified?(gate) && gate["source"] == [x, y]
      target = gate["arrival"]
      return :hisui_blocked unless arrival?(target)
      destination, tx, ty, direction = target
      back_id = gate["return_event"]
      return :hisui_blocked unless @port.bind(destination) && back_id.is_a?(Integer) && back_id.positive? &&
                                   [destination, back_id] != [map_id, event_id]
      back = @gates[[destination, back_id]]
      return :hisui_blocked unless verified?(back) && back["return_event"] == event_id &&
                                   cell?(back["source"]) && arrival?(back["arrival"]) && back["arrival"].first == map_id
      pair = [gate_identity(gate), gate_identity(back)].freeze
      if @verified_map && !(verified_map?(map_id, gate) && verified_map?(destination, back))
        return :hisui_blocked
      end
      _, rx, ry, = back.fetch("arrival")
      return :hisui_not_ready unless unlocked?(gate)
      # Both directions need a real landing tile. A return pointer alone
      # would let the player through a one-way trap into the other map.
      return :hisui_blocked unless @passable.call(destination, tx, ty) == true &&
                                   @passable.call(map_id, rx, ry) == true

      if @verified_map
        # Source and destination must still be the same reviewed revisions.
        return :hisui_blocked unless verified_map?(map_id, gate) && verified_map?(destination, back) &&
                                     live_source && live_source.call == true
      end
      forward = @gates[[map_id, event_id]]
      reverse = @gates[[destination, back_id]]
      return :hisui_blocked unless [gate_identity(forward), gate_identity(reverse)] == pair
      return :hisui_not_ready unless unlocked?(forward)
      @transfer.call(destination, tx, ty, direction) == true ? :hisui_transferred : :hisui_blocked
    end

    def unlocked?(gate)
      Array(gate["requires_facts"]).all? { |v| @port.progress.fact?(v) } &&
        Array(gate["requires_missions"]).all? { |v| @port.progress.completed.include?(v) }
    end

    def gate_identity(row)
      return nil unless verified?(row)
      fields = %w[owner physical_return_verified proof map_sha256 source arrival return_event requires_facts requires_missions]
      fields.map do |field|
        value = row[field]
        if value.is_a?(Array)
          value.map { |entry| entry.is_a?(String) ? entry.dup.freeze : entry }.freeze
        else
          value.is_a?(String) ? value.dup.freeze : value
        end
      end.freeze
    end

    def verified_map?(id, gate)
      digest = gate["map_sha256"]
      digest.is_a?(String) && digest.match?(/\A[0-9a-f]{64}\z/) && @verified_map.call(id, digest) == true
    end

    def cell?(value)
      value.is_a?(Array) && value.length == 2 && value.all? { |v| v.is_a?(Integer) && v >= 0 }
    end

    def arrival?(value)
      value.is_a?(Array) && value.length == 4 && value[0].is_a?(Integer) && value[0].positive? &&
        cell?(value[1, 2]) && DIRECTIONS.include?(value[3])
    end

    def verified?(row)
      row.is_a?(Hash) && row["owner"] == REGION && row["physical_return_verified"] == true &&
        row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
    end
  end
end
