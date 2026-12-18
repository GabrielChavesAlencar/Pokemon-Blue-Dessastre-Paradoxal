# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueRegigigasGate
    REQUIRED = %w[stone_plate icicle_plate iron_plate].freeze
    CHAMBER = "snowpoint-temple-b1f".freeze
    FLAG = "snowpoint_regigigas_door_open".freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, inventory:, verify_event:, open_door:, door_open:)
      @port, @inventory, @verify_event, @open_door, @door_open =
        port, inventory, verify_event, open_door, door_open
      @busy = false
    end

    def open(args)
      return nil if @busy || args[:key] != "open-door"
      @busy = true
      begin
        site = reviewed_site(args, :pressure_door)
        return nil unless site && REQUIRED.all? { |key| @port.progress.fact?(key) } &&
                          @inventory.has_all_story_items?(REQUIRED) == true &&
                          reviewed_site(args, :pressure_door) == site
        receipt = @open_door.call(args, REQUIRED)
        return nil unless [:opened, :already_open].include?(receipt) &&
                          reviewed_site(args, :pressure_door) == site &&
                          @door_open.call(site[0]) == true &&
                          reviewed_site(args, :pressure_door) == site
        {"confirmed" => true}.freeze
      ensure
        @busy = false
      end
    end

    def capture_ready?(args)
      return false unless args[:key] == "regigigas" && @port.progress.fact?(FLAG)
      site = reviewed_site(args, :regigigas_chamber)
      !site.nil? && @door_open.call(site[0]) == true &&
        reviewed_site(args, :regigigas_chamber) == site && @port.progress.fact?(FLAG)
    end

    def story_handlers(fallback)
      fallback.merge(
        "puzzle" => lambda do |args|
          args[:mission] == 24 && args[:key] == "open-door" ? open(args) : fallback["puzzle"]&.call(args)
        end,
        "capture" => lambda do |args|
          if args[:mission] != 24 || capture_ready?(args)
            fallback["capture"]&.call(args)
          end
        end
      ).freeze
    end

    private

    def reviewed_site(args, action)
      key = action == :pressure_door ? "open-door" : "regigigas"
      map_id, event_id = args.values_at(:map_id, :event_id)
      identity = [24, CHAMBER, key, map_id, event_id]
      keys = [:mission, :place, :key, :map_id, :event_id]
      return nil unless args.values_at(*keys) == identity && event_id.is_a?(Integer) && event_id.positive?
      context = @port.bind(map_id)
      sha = context && context["map_sha256"]
      return nil unless sha.is_a?(String) && sha.match?(SHA) && Array(context["places"]).include?(CHAMBER)
      sha = sha.dup.freeze
      return nil unless @verify_event.call(args, action) == true && args.values_at(*keys) == identity
      live = @port.bind(map_id)
      return nil unless live && live["map_sha256"] == sha && Array(live["places"]).include?(CHAMBER)
      [map_id, event_id, sha].freeze
    end
  end
end
