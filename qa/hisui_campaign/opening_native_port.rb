# frozen_string_literal: true
require_relative "../hisui_opening/opening"
require_relative "world_port"

module Hisui
  # Route the opening through audited local maps and a QA host, not from a global
  # button. The Ruby tutorial remains separate from the shared party and bag.
  class OpeningNativePort
    def initialize(opening:, port:, bindings:, witness:, render:, grant_starter_once:)
      @opening, @port, @bindings, @witness = opening, port, bindings, witness
      @render, @grant_starter_once = render, grant_starter_once
      @busy = false
    end

    def interact(map_id:, event_id:)
      event = verified_event(map_id, event_id)
      return :unbound unless event
      return :busy if @busy
      action = event.fetch("action").to_sym
      phase = @opening.snapshot.fetch(:phase)
      # One physical actor can serve two consecutive logical events.
      action = :begin_practice if action == :practice_laventon && phase == :arc_phone
      action = :refill if action == :practice_laventon && phase == :practice
      action = :speak_to_laventon if action == :hall_laventon && phase == :entry_trial
      if action == :hall_laventon && phase == :starter_choice
        return with_witness(map_id, event_id, event) { :awaiting_starter_choice }
      end
      if action == :refill
        return :blocked unless phase == :practice && @opening.snapshot.fetch(:practice_balls).zero?
      else
        return :blocked unless Opening::SEQUENCE[phase] == action
      end
      with_witness(map_id, event_id, event) do
        snapshot = action == :refill ? @opening.ask_laventon_for_balls : @opening.advance(action)
        @render.call(action, snapshot)
        :advanced
      end
    end

    # This callback comes from a verified target on the practice field and receives
    # the native throw verdict. It never calls the base game's battle/capture API.
    def practice_throw(map_id:, event_id:, species:, hit:)
      event = verified_event(map_id, event_id)
      return :unbound unless event && event["action"] == "practice_target" &&
                              event["species"] == species.to_s
      state = @opening.snapshot
      return :blocked unless state[:phase] == :practice && state[:practice_balls] > 0 &&
        Opening::STARTERS.include?(species) && !state[:practice_captures].include?(species) &&
        (hit == true || hit == false)
      with_witness(map_id, event_id, event) do
        outcome = @opening.throw(species, hit: hit)
        @render.call(outcome, @opening.snapshot)
        outcome
      end
    end

    def choose(map_id:, event_id:, species:)
      event = verified_event(map_id, event_id)
      permitted = event && case event["action"]
                           when "starter_selection" then event["species"] == species.to_s
                           when "hall_laventon" then Array(event["species_choices"]).include?(species.to_s)
                           else false
                           end
      return :unbound unless permitted
      return :blocked unless @opening.snapshot.fetch(:phase) == :starter_choice &&
                              Opening::STARTERS.include?(species)
      with_witness(map_id, event_id, event) do
        # Host must atomically persist the regional receipt and same selected
        # species with the native addition. A different previous pick is a conflict,
        # never an already-applied result. No permanent practice captures exist.
        result = @grant_starter_once.call(REGION, "hs01-permanent-starter", species)
        next result unless %i[applied already_applied_same_species].include?(result)
        snapshot = @opening.choose_starter(species)
        adopted = @port.progress.recover_opening(snapshot)
        next :handoff_required unless %i[opening_adopted already_applied].include?(adopted)
        @render.call(:permanent_starter, snapshot)
        :starter_chosen
      end
    end

    private

    def verified_event(map_id, event_id)
      scope = @port.bind(map_id)
      event = @bindings[[map_id, event_id]]
      return nil unless scope && event_id.is_a?(Integer) && event_id > 0 && event.is_a?(Hash) &&
        event["owner"] == REGION && event["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
        event["action"].is_a?(String) && Array(scope["places"]).include?(event["place"])
      event
    end

    def with_witness(map_id, event_id, event)
      return :busy if @busy
      @busy = true
      begin
        return :blocked unless @witness.call(map_id, event_id, event) == true
        yield
      ensure
        @busy = false
      end
    end
  end
end
