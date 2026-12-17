# frozen_string_literal: true
require_relative "blue_battles"
require_relative "native_zone_bindings"

module Hisui
  # Anchored to Essentials' verified map-player path: update_event_triggering
  # calls pbOnStepTaken only after the player is no longer moving/jumping; after
  # status and transfer handlers, the base calls pbBattleOnStepTaken. We only
  # intercept the latter from this wrapped, successful player step. Turning uses
  # the stock global callback; opt-in requires no stock encounter tables on
  # these exact Hisui maps so that turning cannot create a second encounter.
  class BluePlayerSteps
    def initialize(port:, runtime:, activation:, terrain_role:, mount_for:, enable_step:)
      @port, @runtime, @activation = port, runtime, activation
      @terrain_role, @mount_for, @enable_step = terrain_role, mount_for, enable_step
      @serial, @last_stamp = 0, nil
    end

    def authorized?(player)
      return false unless player.equal?($game_player) && $game_map && $PokemonGlobal && $game_temp
      id = $game_map.map_id
      row = @activation.call(id)
      @port.bind(id) && row.is_a?(Hash) && row["owner"] == REGION &&
        row["reviewed_step_hook"] == true && row["stock_encounters_empty"] == true &&
        row["isolated_qa"] == true && row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/)
    end

    def finish_step(player, before, from_x, from_y, moved_frame, native_clock, repel_active)
      return :hisui_suppressed unless authorized?(player) && before == $game_map.map_id
      return :hisui_suppressed unless moved_frame == true && !player.moving? && !player.jumping? &&
                                      !player.move_route_forcing && !$game_temp.in_menu
      return :hisui_suppressed unless [from_x, from_y, player.x, player.y].all? { |v| v.is_a?(Integer) }
      return :hisui_suppressed unless (from_x - player.x).abs + (from_y - player.y).abs == 1
      map = $game_map
      x, y = player.x, player.y
      return :hisui_suppressed unless $player && $player.able_pokemon_count > 0 &&
                                      $PokemonGlobal.respond_to?(:stepcount) &&
                                      $PokemonGlobal.stepcount.is_a?(Integer)
      return :hisui_suppressed if $game_system.respond_to?(:encounter_disabled) &&
                                  $game_system.encounter_disabled
      step_count = $PokemonGlobal.stepcount
      stamp = [before, x, y, step_count]
      return :hisui_suppressed if stamp == @last_stamp
      @last_stamp = stamp
      return :hisui_suppressed unless @enable_step.call(before, x, y) == true &&
                                      live_landing?(player, map, x, y, step_count)

      tag = player.pbTerrainTag(true)
      return :hisui_suppressed unless tag && tag.respond_to?(:can_surf)
      surface = @terrain_role.call(before, x, y, tag)
      return :hisui_suppressed unless surface.is_a?(Symbol) &&
        %i[grass sand soil path rock snow mud cave shallow_water deep_water river lake sea
           bridge cliff door altar transfer void].include?(surface)
      water = %i[shallow_water deep_water river lake sea].include?(surface)
      return :hisui_suppressed if water && (tag.can_surf != true || !$PokemonGlobal.surfing)
      # A bridge remains ineligible, and sea graphics alone cannot masquerade
      # as land if the engine considers this actual surf terrain.
      return :hisui_suppressed if !water && surface != :bridge && tag.can_surf == true
      mode = @mount_for.call(before, x, y)
      return :hisui_suppressed unless %i[foot wyrdeer ursaluna basculegion sneasler braviary].include?(mode)
      return :hisui_suppressed if water && mode != :basculegion
      return :hisui_suppressed if !water && (mode == :basculegion || mode == :braviary)
      time = period(native_clock)
      return :hisui_suppressed unless time
      return :hisui_suppressed unless $PokemonEncounters && $PokemonEncounters.respond_to?(:allow_encounter?)

      return :hisui_suppressed unless live_landing?(player, map, x, y, step_count)

      @serial += 1
      @runtime.landed(map_id: before, x: x, y: y, surface: surface, mode: mode,
                      time: time, has_party: true, step_token: @serial, moved: true, passable: true,
                      encounter_guard: lambda { |intent|
                        row = intent[:native_species]
                        level = intent[:encounter][:level]
                        row.is_a?(Hash) && row[:native].nil? && row["native"].is_a?(Symbol) &&
                          live_landing?(player, map, x, y, step_count) &&
                          $PokemonEncounters.allow_encounter?([row["native"], level], repel_active == true) == true &&
                          live_landing?(player, map, x, y, step_count)
                      })
    end

    private

    # Terrain, mount lookup and Repel checks use native callbacks. A new
    # step, map reload or menu transition invalidates the old roll.
    def live_landing?(player, map, x, y, step_count)
      player.equal?($game_player) && map.equal?($game_map) && $PokemonGlobal &&
        $PokemonGlobal.stepcount == step_count && player.x == x && player.y == y &&
        !player.moving? && !player.jumping? && !player.move_route_forcing &&
        $game_temp && !$game_temp.in_menu && $player && $player.able_pokemon_count > 0 &&
        !($game_system.respond_to?(:encounter_disabled) && $game_system.encounter_disabled)
    end

    def period(time)
      return nil unless time && time.respond_to?(:hour) && time.hour.is_a?(Integer) &&
                        time.hour.between?(0, 23) && defined?(PBDayNight)
      if PBDayNight.isNight?(time)
        time.hour < 5 ? :deep_night : :night
      elsif PBDayNight.isMorning?(time)
        :dawn
      elsif PBDayNight.isDay?(time)
        :day
      end
    end
  end

  module BluePlayerStepHook
    class << self
      attr_reader :qa_host

      def install(host, permit:)
        raise ArgumentError, "independent Hisui QA hook confirmation required" unless
          permit.call(:hisui_player_step_hook) == true && host.is_a?(BluePlayerSteps) && defined?(Game_Player)
        raise ArgumentError, "another Hisui step hook is live" if @qa_host
        @qa_host = host
        Game_Player.prepend(self) unless Game_Player.ancestors.include?(self)
      end

      def detach(host)
        @qa_host = nil if @qa_host.equal?(host)
      end
    end

    private

    def pbOnStepTaken(event_triggered)
      host = BluePlayerStepHook.qa_host
      return super unless host && host.authorized?(self)
      old = @hisui_step_envelope
      @hisui_step_envelope = [$game_map.map_id, @move_initial_x, @move_initial_y, @moved_this_frame]
      begin
        super
      ensure
        @hisui_step_envelope = old
      end
    end

    def pbBattleOnStepTaken(repel_active)
      host = BluePlayerStepHook.qa_host
      return super unless host && @hisui_step_envelope
      # Never fall back to stock spawning after a failed or ineligible Hisui roll.
      host.finish_step(self, *@hisui_step_envelope, pbGetTimeNow, repel_active)
    end
  end
end
