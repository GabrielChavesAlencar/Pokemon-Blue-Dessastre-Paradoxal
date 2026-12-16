# frozen_string_literal: true
require_relative "blue_opening_batch"
require_relative "blue_opening_state"

module Hisui
  # Connects the reviewed three-map batch to an admitted QA session only.
  # Does not register New Game, install maps, assign IDs or open save files.
  class BlueOpeningLoop
    def initialize(opening:, port:, base_digest:, map_assets:, bindings:, installed:,
                   current_map:, live_event:, permit:, persist:, render:,
                   verify_binding:, consume_receipt:, after_opening: nil)
      @opening, @port, @installed = opening, port, installed
      @current_map, @live_event, @permit = current_map, live_event, permit
      @consume_receipt, @verify_binding = consume_receipt, verify_binding
      @base_digest = base_digest
      @bindings = checked_bindings(map_assets, bindings)
      @special_witness = nil
      party = BlueOpeningParty.new(permit: method(:starter_event_live?))
      @runtime = OpeningNativePort.new(opening: opening, port: port, bindings: @bindings,
        witness: method(:witness?), render: render, grant_starter_once: party.method(:grant))
      @input = BlueOpeningInput.new(runtime: @runtime, save_stage: persist,
        find_binding: ->(id, event) { current_binding(id, event) },
        after_opening: ->(id, event, row) do
          after_opening&.call(id, event, row) if phase == :starter_chosen
        end)
      @specials = BlueOpeningSpecials.new(runtime: @runtime, bindings: @bindings,
        consume_proof: consume_receipt, save_stage: persist)
    end

    def with_input
      BlueOpeningInput.attach_qa_host(@input, qa_authorized: @permit.call)
      begin
        yield
      ensure
        BlueOpeningInput.detach_qa_host(@input)
      end
    end

    def phase
      @opening.snapshot.fetch(:phase)
    end

    def practice_target(map_id, event_id)
      row = current_binding(map_id, event_id)
      return nil unless row && row["trigger_kind"] == "native_throw"
      starter = Opening::STARTERS.find { |species| species.to_s == row["species"] }
      state = @opening.snapshot
      row if starter && state[:phase] == :practice && state[:practice_balls] > 0 &&
             !state[:practice_captures].include?(starter)
    end

    def practice_verdict(map_id, event_id, ticket, hit, proof)
      row = practice_target(map_id, event_id)
      return :unbound unless row
      accept(row, {"trigger_kind" => "native_throw", "ticket" => ticket,
                   "hit" => hit, "species" => row["species"], "proof" => proof}.freeze)
    end

    # Only the dedicated QA New Game path calls this after the transfer.
    # Walking to this cell is not a start signal.
    def start_arrival(pose, ticket)
      return :blocked unless phase == :unstarted && pose.is_a?(Array) && pose.size == 4
      row = @bindings.values.find { |binding| binding["trigger_kind"] == "start_receipt" }
      return :unbound unless row.values_at("map_id", "x", "y") == pose.first(3) &&
                             current_binding(row["map_id"], row["event_id"]).equal?(row)
      accept(row, {"trigger_kind" => "start_receipt", "ticket" => ticket, "pose" => pose}.freeze)
    end

    # Only the reciprocal door sends this call after matching its ticket and
    # landing. Generic native notifications cannot trigger quarters arrival.
    def quarters_arrival(pose, ticket)
      return :blocked unless phase == :wallflower && pose.is_a?(Array) && pose.size == 4
      row = @bindings.values.find { |binding| binding["trigger_kind"] == "arrival_receipt" }
      return :unbound unless row["map_id"] == pose.first &&
                             current_binding(row["map_id"], row["event_id"]).equal?(row)
      accept(row, {"trigger_kind" => "arrival_receipt", "ticket" => ticket, "pose" => pose}.freeze)
    end

    private

    def checked_bindings(map_assets, bindings)
      assets = BlueOpeningBatch::MAPS
      valid = map_assets.is_a?(Hash) && map_assets.keys.sort == assets.keys.sort &&
        map_assets.values.uniq.size == assets.size && map_assets.values.all? { |id| @installed.call(id) } &&
        @base_digest.to_s.match?(BlueOpeningBatch::SHA) && bindings.is_a?(Hash) &&
        bindings.size == BlueOpeningBatch::LAYOUT.size
      raise ArgumentError, "reviewed three-map opening required" unless valid
      seen = {}
      bindings.each_with_object({}) do |(key, row), verified|
        unless key.is_a?(Array) && key.length == 2 && row.is_a?(Hash)
          raise ArgumentError, "invalid opening event key"
        end
        id, event = key
        definition = BlueOpeningBatch::LAYOUT.find { |_, spec| spec[0] == row["logical_keys"] }
        expected_asset = case definition&.first
                         when "quarters_enter", "quarters_rest" then "I01"
                         when "cyllene_report", "laventon_choices" then "I02"
                         else "jubi"
                         end
        unless definition && !seen[definition.first] && map_assets[expected_asset] == id &&
               row.values_at("map_id", "event_id") == key && event.is_a?(Integer) && event.positive? &&
               row.values_at("action", "trigger_kind") == definition.last[1, 2] &&
               row["base_digest"] == @base_digest && row["owner"] == REGION &&
               row["source"] == "reviewed_hisui_opening" && row["proof"].to_s.match?(BlueOpeningBatch::SHA) &&
               Array(@port.bind(id)["places"]).include?(row["place"]) &&
               @verify_binding.call(id, event, row) == true
          raise ArgumentError, "unproven opening event placement"
        end
        seen[definition.first] = true
        verified[key.dup.freeze] = row.dup.freeze
      end.freeze
    end

    def current_binding(id, event)
      return nil unless @permit.call == true && @current_map.call == id && @installed.call(id)
      row = @bindings[[id, event]]
      row if row && @verify_binding.call(id, event, row) == true
    end

    def witness?(id, event, row)
      return false unless current_binding(id, event).equal?(row)
      if %w[npc_confirm local_touch].include?(row["trigger_kind"])
        @live_event.call(id, event) == true
      else
        @special_witness.equal?(row)
      end
    end

    def starter_event_live?
      return false unless phase == :starter_choice
      row = @bindings.values.find { |binding| binding["action"] == "hall_laventon" }
      row && witness?(row["map_id"], row["event_id"], row)
    end

    def accept(row, receipt)
      return :busy if @special_witness
      @special_witness = row
      begin
        @specials.accept(map_id: row["map_id"], event_id: row["event_id"], receipt: receipt)
      ensure
        @special_witness = nil
      end
    end
  end
end
