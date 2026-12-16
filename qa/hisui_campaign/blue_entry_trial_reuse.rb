# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # Shares the physical Cyllene/futon events with the opening. A return value
  # of nil means the opening input should handle the interaction as usual.
  class BlueEntryTrialReuse
    SHA = /\A[0-9a-f]{64}\z/
    ROUTES = {
      "report_to_cyllene" => ["report-trial", "galaxy-hall-1f", "Cyllene", "dialogue", "cyllene_report"].freeze,
      "rest" => ["outfit", "your-quarters", nil, "scene", "quarters_rest"].freeze
    }.freeze

    def initialize(port:, story_bindings:, base_digest:, live:, dispatch:)
      @port, @bindings, @base, @live, @dispatch = port, story_bindings, base_digest, live, dispatch
    end

    def call(map_id, event_id, opening)
      action = opening["action"]
      route = ROUTES[action]
      return nil unless route
      step, place, actor, kind, logical = route
      current = @port.progress.current_step(2)
      return nil unless current && current["key"] == step
      return :hisui_unbound unless current.values_at("place", "actor", "kind") == [place, actor, kind] &&
        opening.values_at("map_id", "event_id", "owner", "source", "base_digest", "place",
                          "trigger_kind", "logical_keys") ==
          [map_id, event_id, REGION, "reviewed_hisui_opening", @base, place, "npc_confirm", [logical]] &&
        opening["proof"].to_s.match?(SHA) && @base.to_s.match?(SHA)
      manifest = @bindings[[map_id, event_id]]
      return :hisui_unbound unless manifest.is_a?(Hash) &&
        manifest.values_at("owner", "mission", "step", "place", "base_digest", "opening_proof",
                           "source") == [REGION, 2, step, place, @base, opening["proof"], "reuse_hisui_opening"] &&
        manifest["proof"].to_s.match?(SHA)
      context = @port.bind(map_id)
      return :hisui_unbound unless context && Array(context["places"]).include?(place)
      return :blocked unless @live.call(map_id, event_id) == true
      # StoryRuntime checks inventory and persistence. The same scene verifies
      # the full uniform or actual equip, rather than counting a menu click.
      result = @dispatch.call(map_id: map_id, event_id: event_id)
      result.nil? ? :blocked : result
    end
  end
end
