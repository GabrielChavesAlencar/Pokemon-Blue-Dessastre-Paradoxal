# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # A 2D adaptation: frame windows are defined by the verified arena host.
  # A Pokémon-battle win opens a balm opportunity; it never clears a Noble.
  class NobleArena
    PROFILES = {
      "noble_kleavor" => [7, "grandtree-arena", "KLEAVOR", "balm:kleavor"],
      "noble_lilligant" => [8, "brava-arena", "LILLIGANT_HISUI", "balm:lilligant"],
      "noble_arcanine" => [10, "molten-arena", "ARCANINE_HISUI", "balm:arcanine"],
      "noble_electrode" => [11, "moonview-arena", "ELECTRODE_HISUI", "balm:electrode"],
      "noble_avalugg" => [12, "icepeak-arena", "AVALUGG_HISUI", "balm:avalugg"]
    }.freeze
    TICKS = 20_000

    def initialize(port:, permit:, open_scene:, next_frame:, verify_frame:, run_duel:, close_scene:)
      @port, @permit, @open_scene, @next_frame = port, permit, open_scene, next_frame
      @verify_frame, @run_duel, @close_scene = verify_frame, run_duel, close_scene
      @busy = false
    end

    def play(args)
      key = args[:battle_key]
      profile = PROFILES[key]
      fit = args[:fight]
      return nil if @busy || !profile || !fit.is_a?(Hash)
      mission, place, species, balm = profile
      entry = fit.dig("teams", 0, 0)
      return nil unless entry && entry["species"] == species && fit["kind"] == "noble" &&
                        args[:key] == "quell" && args[:mission] == mission && args[:place] == place &&
                        @port.bind(args[:map_id]) && @port.progress.fact?(balm) &&
                        args[:requirements].all? { |fact| @port.progress.fact?(fact) } &&
                        @permit.call(args, entry) == true
      @busy = true
      token = nil
      begin
        token = @open_scene.call(args, species)
        return nil unless token
        gauge, vitality, last_frame, dazed_until = 100, 3, -1, nil
        used_openings, counted_projectiles, counted_attacks = {}, {}, {}
        TICKS.times do
          frame = @next_frame.call(token)
          return nil unless frame.is_a?(Hash) && frame[:number].is_a?(Integer) &&
                            frame[:number] > last_frame && @verify_frame.call(token, frame) == true
          last_frame = frame[:number]
          # Hosts may omit idle frames. A gap must still use up the
          # three-frame stagger granted by a duel win.
          dazed = dazed_until && last_frame <= dazed_until
          case frame[:action]
          when :cancel
            return nil
          when :hit_player
            # An attack can overlap the player for several frames. The host
            # assigns one verified ID to the impact, not one ID per frame.
            attack = frame[:attack_id]
            return nil unless valid_action_id?(attack)
            unless counted_attacks.key?(attack)
              counted_attacks[attack] = true
              vitality -= 1
              return nil if vitality.zero?
            end
          when :duel
            if frame[:battle_opening] == true
              opening = frame[:opening_id]
              return nil unless valid_action_id?(opening)
              # The host verifier must bind this ID to one actual opening
              # in the active arena. Repeated callbacks have no new effect.
              if !dazed && !used_openings.key?(opening)
                used_openings[opening] = true
                decision = @run_duel.call(token, entry)
                return nil unless decision == :win
                dazed_until = last_frame + 3
              end
            end
          when :balm
            if frame[:projectile_hit] == true
              projectile = frame[:projectile_id]
              return nil unless valid_action_id?(projectile)
              unless counted_projectiles.key?(projectile)
                counted_projectiles[projectile] = true
                gauge -= dazed ? 20 : 10
                return {"battle" => key, "noble_cleared" => true}.freeze if gauge <= 0
              end
            end
          end
        end
        nil
      ensure
        begin
          @close_scene.call(token) if token
        ensure
          @busy = false
        end
      end
    end

    # IDs are local to an arena token and vetted by verify_frame; a new
    # frame number alone does not prove a new opening, projectile or impact.
    def valid_action_id?(id)
      id.is_a?(Integer) && id.positive?
    end
    private :valid_action_id?

    def story_handlers(fallback)
      fallback.merge("noble" => lambda do |args|
        if PROFILES.key?(args[:battle_key])
          play(args)
        else
          fallback["noble"]&.call(args)
        end
      end).freeze
    end
  end
end
