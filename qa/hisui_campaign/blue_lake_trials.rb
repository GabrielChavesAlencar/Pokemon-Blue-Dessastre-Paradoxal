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
      return nil unless args[:place] == place && args[:actor] == guardian &&
                        @port.progress.fact?(alpha) && @port.progress.fact?("clan_ally") &&
                        verified?(args, :lake_trial)
      @busy = true
      session = nil
      begin
        session = @open_scene.call(args, guardian)
        return nil unless session
        case guardian
        when "Mesprit"
          submitted = @ask.call(session, :emotions, nil)
          return nil unless submitted == :answered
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
      ensure
        begin
          @close_scene.call(session) if session
        ensure
          @busy = false
        end
      end
    end

    def forge(args)
      return nil if @busy || args[:mission] != 17 || args[:key] != "forge" ||
                    args[:place] != "shrouded-ruins" || !verified?(args, :red_chain) ||
                    ![14, 15, 16].all? { |m| @port.progress.completed.include?(m) } ||
                    !GIFTS.all? { |key| @port.progress.fact?(key) } ||
                    @inventory.has_all_story_items?(GIFTS) != true
      @busy = true
      begin
        # The story reward has its own delivery receipt. The cutscene must not
        # separately grant the Red Chain or trigger an unrelated transfer.
        @forge_animation.call(args, GIFTS) == :finished ? {"confirmed" => true}.freeze : nil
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

    def verified?(args, action)
      context = @port.bind(args[:map_id])
      context && Array(context["places"]).include?(args[:place]) &&
        args[:event_id].is_a?(Integer) && args[:event_id].positive? &&
        @verify_event.call(args, action) == true
    end
  end
end
