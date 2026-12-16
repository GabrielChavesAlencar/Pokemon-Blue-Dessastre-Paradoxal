# frozen_string_literal: true
require_relative "campaign"

module Hisui
  # Engine-facing contract. Nothing in this file registers a global handler.
  # The engine adapter must supply evidence-backed bindings, terrain/region/presence
  # and source-verified species and files. The committed data never enables it.
  class WorldPort
    attr_reader :progress

    REGION_MUSIC = {
      "jubilife"=>"jubilife_village", "obsidian"=>"obsidian_fieldlands",
      "crimson"=>"crimson_mirelands", "cobalt"=>"cobalt_coastlands",
      "coronet"=>"coronet_highlands", "alabaster"=>"alabaster_icelands",
      "retreat"=>"ancient_retreat"
    }.freeze

    def initialize(catalog, registry:, resolve_species:, dice: Random.new, restored_progress: nil)
      @catalog, @registry, @resolve_species = catalog, registry, resolve_species
      unless restored_progress.nil? || restored_progress.is_a?(Progress)
        raise ArgumentError, "Hisui campaign state required"
      end
      @progress = restored_progress || Progress.new(catalog)
      @encounters = Encounters.new(catalog, rng: dice)
      @audio = AudioRouter.new(catalog)
    end

    def bind(map_id)
      return nil unless map_id.is_a?(Integer) && map_id > 0 && @registry.is_a?(Hash)
      candidate = @registry[map_id]
      return nil unless candidate.is_a?(Hash) && candidate["owner"] == REGION &&
                        candidate["mapid_verified"] == true && candidate["passability_verified"] == true &&
                        candidate["regional_scope_verified"] == true &&
                        candidate["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
      candidate
    end

    def player_step(map_id:, area:, surface:, step_serial:, moved:, has_party:,
                    time:, mode: :foot, cutscene: false, safe: false, no_encounter: false)
      ctx = bind(map_id)
      return {operation: :pass_to_base} unless ctx
      if mode.to_s == "basculegion" && !@progress.abilities.include?("ride:basculegion")
        return {operation: :hisui_no_encounter, reason: :mount_not_available}
      end
      proposal = @encounters.on_step(
        region: REGION, map_region: ctx.fetch("map_region"), area: area, setting: ctx.fetch("setting"),
        surface: surface, serial: step_serial, moved: moved, has_party: has_party,
        can_encounter: !no_encounter, time: time, mode: mode, scripted: cutscene, safe: safe
      )
      return {operation: :hisui_no_encounter} unless proposal
      native = @resolve_species.call(proposal.fetch(:species))
      return {operation: :hisui_no_encounter, reason: :unbound_species_form} unless native
      {operation: :wild_battle_intent, native_species: native, encounter: proposal}
    end

    def player_audio(map_id:, time:, context: nil, battle_context: nil, legendary: nil, intro_noble: nil)
      ctx = bind(map_id)
      unless ctx
        @audio.clear
        return {action: :inherit}
      end
      chosen = context || ctx["audio_context"] ||
               (ctx["setting"].to_s == "cave" ? "other_caves" : REGION_MUSIC[@catalog.region(ctx["map_region"])])
      cue = @audio.cue(region: REGION, context: chosen, time: time,
                       battle_context: battle_context, legendary: legendary, intro_noble: intro_noble)
      # With :inherit, Blue's base audio may replace the last Hisui cue.
      # A later authorized cue must be offered again instead of returning :keep.
      @audio.clear if cue[:action] == :inherit
      cue
    end

    # place is symbolic and must belong to this MapID in the separately audited manifest.
    def interaction(map_id:, place:)
      ctx = bind(map_id)
      return [] unless ctx && Array(ctx["places"]).include?(place.to_s)
      @progress.visible_npcs(place)
    end

    def story_result(map_id:, mission:, step_key:, place:, kind:, evidence:, actor: nil)
      ctx = bind(map_id)
      return :binding_required unless ctx && Array(ctx["places"]).include?(place.to_s)
      @progress.acknowledge(mission, step_key: step_key, place: place, kind: kind, evidence: evidence, actor: actor)
    end

    def trainer_result(map_id:, key:, place:, battle_id:, result:)
      ctx = bind(map_id)
      return :binding_required unless ctx && Array(ctx["places"]).include?(place.to_s)
      @progress.trainer_result(key, place: place, battle_id: battle_id, result: result)
    end

    def trainer_battle(map_id:, key:, place:)
      ctx = bind(map_id)
      return nil unless ctx && Array(ctx["places"]).include?(place.to_s)
      @progress.available_battle(key, place)
    end
  end
end
