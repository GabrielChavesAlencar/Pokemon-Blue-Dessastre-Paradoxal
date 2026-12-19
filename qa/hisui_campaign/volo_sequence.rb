# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # One locked engine session across all three rounds. The host must also
  # suppress captures and automatic healing during this particular fight.
  class VoloSequence
    ORDER = %w[VOLO GIRATINA GIRATINA_ORIGIN].freeze

    def initialize(port:, catalog:, permit:, plates:, open_chain:, round:, close_chain:)
      @port, @catalog, @permit, @plates = port, catalog, permit, plates
      @open_chain, @round, @close_chain = open_chain, round, close_chain
      @busy = false
    end

    def play(args)
      return nil if @busy || args[:mission] != 26 || args[:key] != "volo" ||
                    args[:battle_key] != "volo_final" || args[:place] != "temple-of-sinnoh"
      site = chain_site(args)
      return nil unless site
      @busy = true
      token = nil
      begin
        row = @catalog.trainer("volo_giratina")
        teams = row && row["teams"]
        return nil unless teams.is_a?(Array) && teams.size == 3 &&
                          teams.all? { |team| team.is_a?(Array) && team.all? { |entry| entry.is_a?(Hash) } } &&
                          teams[0].size == 6 && teams[1].map { |e| e["species"] } == ["GIRATINA"] &&
                          teams[2].map { |e| e["species"] } == ["GIRATINA_ORIGIN"] &&
                          row["heal_between_teams"] == false
        return nil unless current_plates
        # Hold the chain lock while the native bag/permit callbacks run.
        # Re-entry must not open a second battle or alter the Plate receipt.
        return nil unless @permit.call(args, teams) == true && chain_site(args) == site && current_plates
        token = @open_chain.call(args)
        return nil unless token
        ORDER.zip(teams).each do |key, party|
          return nil unless chain_site(args) == site
          result = @round.call(token, key, party)
          return nil unless result.is_a?(Hash) && result[:outcome] == :win &&
                            result[:round] == key && result[:session] == token &&
                            result[:automatic_heal] == false && result[:capture_enabled] == false
        end
        plate_ids = current_plates
        return nil unless plate_ids && chain_site(args) == site
        {"hisui_volo_chain" => true, "outcome" => "win", "rounds" => ORDER.dup.freeze,
         "heal_between_rounds" => false, "plate_ids" => plate_ids}.freeze
      ensure
        begin
          @close_chain.call(token) if token
        ensure
          @busy = false
        end
      end
    end

    def story_handlers(fallback)
      fallback.merge("battle" => lambda do |args|
        if args[:mission] == 26 && args[:key] == "volo"
          play(args)
        else
          fallback["battle"]&.call(args)
        end
      end).freeze
    end

    private

    def chain_site(args)
      mission, step, battle, place, map_id, event_id =
        args.values_at(:mission, :key, :battle_key, :place, :map_id, :event_id)
      map = @port.bind(map_id)
      return nil unless [mission, step, battle, place] == [26, "volo", "volo_final", "temple-of-sinnoh"] && map
      [map_id, event_id, map["proof"].to_s.dup.freeze, map["map_sha256"].to_s.dup.freeze].freeze
    end

    def current_plates
      owned = @plates.call
      return nil unless owned.is_a?(Array) && owned.all? { |id| id.is_a?(String) } &&
                        @port.progress.hisui_plates_ready?(owned)
      owned.map { |id| id.dup.freeze }.freeze
    end
  end
end
