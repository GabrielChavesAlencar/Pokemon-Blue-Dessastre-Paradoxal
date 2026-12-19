# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # An audited map supplies horizontal spans in RPG Maker tile coordinates.
  # Each span is [first_x, last_x, zone, kind]. No distance-based guessing at run time.
  class ZoneGrid
    KINDS = %w[wild safe no_encounters].freeze

    attr_reader :map_sha256

    def initialize(width:, height:, rows:, map_sha256: nil)
      unless map_sha256.nil? || (map_sha256.is_a?(String) && map_sha256.match?(/\A[0-9a-f]{64}\z/))
        raise ArgumentError, "invalid reviewed map revision"
      end
      @map_sha256 = map_sha256&.dup&.freeze
      raise ArgumentError, "invalid grid size" unless width.is_a?(Integer) && width > 0 &&
                                                     height.is_a?(Integer) && height > 0
      raise ArgumentError, "invalid grid rows" unless rows.is_a?(Hash)
      @width, @height = width, height
      @rows = {}
      rows.each do |key, spans|
        raise ArgumentError, "invalid row" unless key.to_s.match?(/\A(?:0|[1-9][0-9]*)\z/)
        y = key.to_i
        raise ArgumentError, "invalid row" unless y.between?(0, height - 1) && !@rows.key?(y) && spans.is_a?(Array)
        last = -1
        @rows[y] = spans.map do |span|
          raise ArgumentError, "invalid span" unless span.is_a?(Array) && span.length == 4
          left, right, zone, kind = span
          unless left.is_a?(Integer) && right.is_a?(Integer) && left > last &&
                 right.between?(left, width - 1) && KINDS.include?(kind) &&
                 zone.is_a?(String) && (kind != "wild" || !zone.empty?)
            raise ArgumentError, "invalid or overlapping span"
          end
          last = right
          [left, right, zone.dup.freeze, kind.dup.freeze].freeze
        end.freeze
      end
      @rows.freeze
    end

    def at(x, y)
      return nil unless x.is_a?(Integer) && y.is_a?(Integer) &&
                        x.between?(0, @width - 1) && y.between?(0, @height - 1)
      row = @rows[y]
      match = row && row.bsearch { |span| span[1] >= x }
      return nil unless match && match[0] <= x
      { area: match[2], kind: match[3] }.freeze
    end
  end

  # One instance per play session. The map engine must feed the real successful
  # landing, surface and clock; menu movement and teleports are not steps.
  # Hook installation stays outside this file and must not change non-Hisui behavior.
  class StepRuntime
    def initialize(port:, grids:, launch_wild:)
      @port, @grids, @launch_wild = port, grids.dup.freeze, launch_wild
      @serial = 0
      @last_step_token = nil
      @dispatching = false
    end

    def landed(map_id:, x:, y:, surface:, mode:, time:, has_party:,
               step_token:, moved:, passable:, busy: false, encounter_disabled: false,
               encounter_guard: nil)
      map = @port.bind(map_id)
      return :pass_to_base unless map
      return :hisui_suppressed if @dispatching || busy || encounter_disabled ||
                                  moved != true || passable != true || step_token.nil?
      # The engine must send a monotonic movement token, not a map/frame coordinate.
      return :hisui_suppressed unless step_token.is_a?(Integer)
      return :hisui_suppressed if @last_step_token && step_token <= @last_step_token
      @last_step_token = step_token
      grid = @grids[map_id]
      return :hisui_suppressed unless grid
      revision = grid.map_sha256 if grid.respond_to?(:map_sha256)
      return :hisui_suppressed if revision && map["map_sha256"] != revision
      location = grid.at(x, y)
      return :hisui_suppressed unless location && location.fetch(:kind) == "wild"

      # The species resolver and native Repel check can call back into
      # movement before battle launch. Own the entire roll, not only launch.
      map_proof = binding_identity(map)
      @dispatching = true
      begin
        @serial += 1
        intent = @port.player_step(map_id: map_id, area: location.fetch(:area), surface: surface,
                                   step_serial: @serial, moved: true, has_party: has_party,
                                   time: time, mode: mode)
        return :hisui_suppressed unless intent.fetch(:operation) == :wild_battle_intent
        return :hisui_suppressed if encounter_guard && encounter_guard.call(intent) != true
        current = @port.bind(map_id)
        return :hisui_suppressed unless current && binding_identity(current) == map_proof
        accepted = @launch_wild.call(intent.fetch(:native_species), intent.fetch(:encounter).fetch(:level),
                                     intent.fetch(:encounter))
        accepted == true ? :hisui_battle_dispatched : :hisui_suppressed
      ensure
        @dispatching = false
      end
    end
    private

    def binding_identity(map)
      map.values_at("owner", "proof", "map_sha256", "map_region", "setting")
         .map { |value| value.is_a?(String) ? value.dup.freeze : value }.freeze
    end
  end

  # Walk-up trainer events and dialogue are deliberately separate from step encounters.
  # Action IDs originate in installed events, not arbitrary roster strings. A verified
  # event binding scopes the place and action to its map.
  class EventRuntime
    def initialize(port:, event_bindings:, show_dialogue:, launch_trainer:)
      @port, @bindings = port, event_bindings
      @show_dialogue, @launch_trainer = show_dialogue, launch_trainer
      @dispatching = false
    end

    def interact(map_id:, event_id:)
      return :pass_to_base unless @port.bind(map_id)
      row = @bindings[[map_id, event_id]]
      return :hisui_unbound unless row.is_a?(Hash) && row["owner"] == REGION &&
                                  row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
      return :hisui_busy if @dispatching
      place = row.fetch("place")
      @dispatching = true
      begin
        key = row["trainer"]
        if key
          fight = @port.trainer_battle(map_id: map_id, key: key, place: place)
          return :hisui_inactive unless fight
          result = @launch_trainer.call(fight)
          return @port.trainer_result(map_id: map_id, key: key, place: place,
                                      battle_id: fight.fetch("key"), result: result)
        end
        actor = @port.interaction(map_id: map_id, place: place).find do |npc|
          (npc["key"] || npc["id"]) == row["actor"]
        end
        return :hisui_inactive unless actor
        @show_dialogue.call(actor)
        :hisui_dialogue
      ensure
        @dispatching = false
      end
    end
  end
end
