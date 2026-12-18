# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # A host must implement scoped callbacks: remember its own default BGM,
  # play a verified Hisui cue, fade only music owned by this session, and
  # resume the host's default for the current map. Files remain opt-in.
  class AudioRuntime
    def initialize(port:, catalog:, crossfade:, fade_owned:, resume_base:)
      @port, @catalog, @router = port, catalog, AudioRouter.new(catalog)
      @crossfade, @fade_owned, @resume_base = crossfade, fade_owned, resume_base
      @playing = false
      @stack = []
      @map_id, @context = nil, nil
    end

    def enter(map_id:, time:, installed: true)
      # Keep the actual destination for the stock BGM handoff, even when
      # admission fails or the destination is outside Hisui.
      ctx = @port.bind(map_id) if installed == true
      # Each map entry owns a fresh stack, even on reload of the same MapID.
      @stack = []
      unless ctx
        release(map_id)
        return :pass_to_base
      end
      @map_id = map_id
      @context = ctx["audio_context"] ||
                 (ctx["setting"].to_s == "cave" ? "other_caves" : WorldPort::REGION_MUSIC[@catalog.region(ctx["map_region"])])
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
      @stack << battle_frame(battle_context, legendary, intro_noble)
      refresh(time: time)
    end

    def end_battle(time:)
      return :pass_to_base unless @map_id && !@stack.empty?
      @stack.pop
      refresh(time: time)
    end

    # The engine still owns battle start/end. A context only overlays audio
    # while the same reviewed map is active, even if native battle code raises.
    def with_battle(map_id:, clock:, battle_context:, legendary: nil)
      return yield unless map_id && @map_id == map_id && battle_context
      stack = @stack
      now = clock.call
      return yield unless @stack.equal?(stack) && @map_id == map_id

      frame = battle_frame(battle_context, legendary, nil)
      stack << frame
      begin
        refresh(time: now)
        yield
      ensure
        if @stack.equal?(stack) && stack.last.equal?(frame)
          restore_time = clock.call
          end_battle(time: restore_time) if @stack.equal?(stack) && stack.last.equal?(frame)
        end
      end
    end

    private

    def battle_frame(battle_context, legendary, intro_noble)
      {battle_context: battle_context, legendary: legendary, intro_noble: intro_noble}.freeze
    end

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
