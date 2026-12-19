# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # Keyed side-scenes, separate from the postgame trio captures.
  class BlueLakeTrials
    TRIALS = {
      14 => ["verity-cavern", "Mesprit", "resolved:alpha_hisuian_goodra"],
      15 => ["valor-cavern", "Azelf", "resolved:alpha_overqwil"],
      16 => ["acuity-cavern", "Uxie", "resolved:alpha_hisuian_zoroark"]
    }.freeze
    GIFTS = %w[mesprits_plume azelfs_fang uxies_claw].freeze
    UXIE_SPECIES = %w[COMBEE ZUBAT UNOWN MAGNETON DUSCLOPS].freeze
    YES_NO = [:continue, :leave].freeze

    def initialize(port:, verify_event:, open_scene:, ask:, throw_balm:, close_scene:,
                   inventory:, forge_animation:)
      @port, @verify_event, @open_scene = port, verify_event, open_scene
      @ask, @throw_balm, @close_scene = ask, throw_balm, close_scene
      @inventory, @forge_animation = inventory, forge_animation
      @busy = false
    end

    def trial(args)
      row = TRIALS[args[:mission]]
      return nil if @busy || !row || args[:key] != "trial"
      place, guardian, alpha = row
      @busy = true
      begin
        site = trial_site(args, place, guardian, alpha)
        return nil unless site
        session = @open_scene.call(args, guardian)
        return nil unless session
        begin
          return nil unless trial_site(args, place, guardian, alpha) == site
          result = trial_answer(session, guardian)
        ensure
          @close_scene.call(session)
        end
        return nil unless result && trial_site(args, place, guardian, alpha) == site
        result
      ensure
        @busy = false
      end
    end

    def forge(args)
      return nil if @busy
      @busy = true
      begin
        origin = forge_site(args)
        return nil unless origin && forge_requirements?
        # The inventory lookup can hand control back to the native host.
        # Recheck the ruin before starting the scene, then again before
        # allowing the story to queue the Red Chain at that same event.
        return nil unless forge_site(args) == origin
        return nil unless @forge_animation.call(args, GIFTS) == :finished
        return nil unless forge_requirements? && forge_site(args) == origin
        {"confirmed" => true}.freeze
      ensure
        @busy = false
      end
    end

    def story_handlers(fallback)
      fallback.merge(
        "trial" => lambda { |args| TRIALS.key?(args[:mission]) ? trial(args) : fallback["trial"]&.call(args) },
        "scene" => lambda do |args|
          args[:mission] == 17 && args[:key] == "forge" ? forge(args) : fallback["scene"]&.call(args)
        end
      ).freeze
    end

    private

    def trial_site(args, place, guardian, alpha)
      mission, map_id, event_id = args.values_at(:mission, :map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :map_id, :event_id]
      identity = [mission, "trial", place, guardian, map_id, event_id]
      return nil unless args.values_at(*keys) == identity && TRIALS[mission] == [place, guardian, alpha]
      row = @port.bind(map_id)
      digest = row && row["map_sha256"]
      return nil unless digest.is_a?(String) && digest.match?(/\A[0-9a-f]{64}\z/)
      digest = digest.dup.freeze
      return nil unless verified?(args, :lake_trial) && args.values_at(*keys) == identity &&
                        @port.bind(map_id)&.fetch("map_sha256", nil) == digest
      progress = @port.progress
      return nil unless progress.fact?(alpha) && progress.fact?("clan_ally")
      [mission, map_id, event_id, digest].freeze
    end

    def trial_answer(session, guardian)
      case guardian
      when "Mesprit"
        return nil unless @ask.call(session, :emotions, nil) == :answered
        {"confirmed" => true, "emotions_answered" => true}.freeze
      when "Azelf"
        3.times do
          return nil unless @throw_balm.call(session, :dodge) == :miss
          return nil unless @ask.call(session, :persist, YES_NO) == :continue
        end
        return nil unless @throw_balm.call(session, :final_opening) == :hit
        {"confirmed" => true, "persevered" => true}.freeze
      when "Uxie"
        answer = @ask.call(session, :eyes_in_order, UXIE_SPECIES)
        return nil unless answer == "60131" || answer == 60131
        {"confirmed" => true, "answer" => "60131"}.freeze
      end
    end

    def forge_requirements?
      [14, 15, 16].all? { |m| @port.progress.completed.include?(m) } &&
        GIFTS.all? { |key| @port.progress.fact?(key) } &&
        @inventory.has_all_story_items?(GIFTS) == true
    end

    def forge_site(args)
      return nil unless args[:mission] == 17 && args[:key] == "forge" && args[:place] == "shrouded-ruins"
      map_id, event_id = args.values_at(:map_id, :event_id)
      context = @port.bind(map_id)
      sha = context && context["map_sha256"]
      return nil unless sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/)
      origin = [map_id, event_id, sha.dup.freeze].freeze
      origin if verified?(args, :red_chain)
    end

    def verified?(args, action)
      context = @port.bind(args[:map_id])
      context && Array(context["places"]).include?(args[:place]) &&
        args[:event_id].is_a?(Integer) && args[:event_id].positive? &&
        @verify_event.call(args, action) == true
    end
  end
end
