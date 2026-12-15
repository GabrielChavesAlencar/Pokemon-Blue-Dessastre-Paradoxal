# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # A host must implement scoped callbacks: remember its own default BGM,
  # play a verified Hisui cue, fade only music owned by this session, and
  # resume the host's default for the current map. Files remain opt-in.
  class AudioRuntime
    def initialize(port:, catalog:, crossfade:, fade_owned:, resume_base:)
      @port, @router = port, AudioRouter.new(catalog)
      @crossfade, @fade_owned, @resume_base = crossfade, fade_owned, resume_base
      @playing = false
      @stack = []
      @map_id, @context = nil, nil
    end

    def enter(map_id:, time:)
      ctx = @port.bind(map_id)
      @stack.clear
      unless ctx
        release(map_id)
        return :pass_to_base
      end
      @map_id = map_id
      @context = ctx["audio_context"] || (ctx["setting"] == "cave" ? "other_caves" : WorldPort::REGION_MUSIC[ctx["map_region"]])
      refresh(time: time)
    end

    def refresh(time:)
      return :pass_to_base unless @map_id
      cue = @router.cue(region: REGION, context: @context, time: time, **(@stack.last || {}))
      case cue.fetch(:action)
      when :keep
        :hisui_unchanged
      when :crossfade
        if @crossfade.call(cue.fetch(:source), cue.fetch(:ms)) == true
          @playing = true
          :hisui_playing
        else
          use_base
        end
      when :fade_hisui_bgm_only
        @fade_owned.call(cue.fetch(:ms)) if @playing
        @playing = false
        :hisui_ambient
      else
        use_base
      end
    end

    def start_battle(time:, battle_context:, legendary: nil, intro_noble: nil)
      return :pass_to_base unless @map_id && battle_context
      @stack << { battle_context: battle_context, legendary: legendary, intro_noble: intro_noble }.freeze
      refresh(time: time)
    end

    def end_battle(time:)
      return :pass_to_base unless @map_id && !@stack.empty?
      @stack.pop
      refresh(time: time)
    end

    private

    def use_base
      @router.clear
      if @playing
        @fade_owned.call(450)
        @playing = false
      end
      @resume_base.call(@map_id)
      :hisui_base_fallback
    end

    def release(destination_map_id)
      @router.clear
      if @playing
        @fade_owned.call(450)
        @resume_base.call(destination_map_id)
      end
      @playing = false
      @map_id, @context = nil, nil
    end
  end
end
