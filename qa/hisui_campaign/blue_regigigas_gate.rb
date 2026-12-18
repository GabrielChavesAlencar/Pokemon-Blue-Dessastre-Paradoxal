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
        map_sha = reviewed_sha(args, :pressure_door)
        return nil unless map_sha && REQUIRED.all? { |key| @port.progress.fact?(key) } &&
                          @inventory.has_all_story_items?(REQUIRED) == true &&
                          reviewed_sha(args, :pressure_door) == map_sha
        receipt = @open_door.call(args, REQUIRED)
        return nil unless [:opened, :already_open].include?(receipt) &&
                          @door_open.call(args[:map_id]) == true &&
                          reviewed_sha(args, :pressure_door) == map_sha
        {"confirmed" => true}.freeze
      ensure
        @busy = false
      end
    end

    def capture_ready?(args)
      return false unless args[:key] == "regigigas" && @port.progress.fact?(FLAG)
      map_sha = reviewed_sha(args, :regigigas_chamber)
      !map_sha.nil? && @door_open.call(args[:map_id]) == true &&
        reviewed_sha(args, :regigigas_chamber) == map_sha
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

    def reviewed_sha(args, action)
      return nil unless args[:mission] == 24 && args[:place] == CHAMBER &&
                        args[:event_id].is_a?(Integer) && args[:event_id].positive?
      context = @port.bind(args[:map_id])
      sha = context && context["map_sha256"]
      return nil unless sha.is_a?(String) && sha.match?(SHA) && Array(context["places"]).include?(CHAMBER)
      sha = sha.dup.freeze
      sha if @verify_event.call(args, action) == true && @port.bind(args[:map_id])&.fetch("map_sha256", nil) == sha
    end
  end
end
