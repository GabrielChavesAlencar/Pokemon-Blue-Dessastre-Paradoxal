# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueRegigigasGate
    REQUIRED = %w[stone_plate icicle_plate iron_plate].freeze
    CHAMBER = "snowpoint-temple-b1f".freeze
    FLAG = "snowpoint_regigigas_door_open".freeze

    def initialize(port:, inventory:, verify_event:, open_door:, door_open:)
      @port, @inventory, @verify_event, @open_door, @door_open =
        port, inventory, verify_event, open_door, door_open
      @busy = false
    end

    def open(args)
      return nil if @busy || args[:key] != "open-door" || !verified?(args, :pressure_door)
      return nil unless REQUIRED.all? { |key| @port.progress.fact?(key) } &&
                        @inventory.has_all_story_items?(REQUIRED) == true
      @busy = true
      begin
        receipt = @open_door.call(args, REQUIRED)
        return nil unless [:opened, :already_open].include?(receipt) && @door_open.call(args[:map_id]) == true
        {"confirmed" => true}.freeze
      ensure
        @busy = false
      end
    end

    def capture_ready?(args)
      args[:key] == "regigigas" && verified?(args, :regigigas_chamber) &&
        @port.progress.fact?(FLAG) && @door_open.call(args[:map_id]) == true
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

    def verified?(args, action)
      return false unless args[:mission] == 24 && args[:place] == CHAMBER &&
                          args[:event_id].is_a?(Integer) && args[:event_id].positive?
      context = @port.bind(args[:map_id])
      context && Array(context["places"]).include?(CHAMBER) && @verify_event.call(args, action) == true
    end
  end
end
