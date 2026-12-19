# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BlueDisasterQuest
    SCENES = {
      "rift" => ["your-quarters", nil, "see_red_rift"],
      "banishment" => ["galaxy-hall-3f", "Kamado", "escort_out_of_jubilife"],
      "lian" => ["grandtree-arena", "Lian", "appeal_to_lian"],
      "mai" => ["deertrack-heights", "Mai", "appeal_to_mai"],
      "retreat" => ["ancient-retreat", "Volo", "arrive_with_volo"],
      "cogita" => ["cogita-tent", "Cogita", "cogita_lake_guidance"]
    }.freeze
    ALLIES = {"Adaman" => "diamond", "Irida" => "pearl"}.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, inventory:, live:, reviewed:, scene:, verify_scene:, verify_escort:, choose:)
      @port, @inventory, @live, @reviewed = port, inventory, live, reviewed
      @scene, @verify_scene, @verify_escort, @choose = scene, verify_scene, verify_escort, choose
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[scene dialogue choice].each do |kind|
        routes[kind] = lambda do |args|
          if args[:mission] == 13
            exile_step(args, kind)
          elsif args[:mission] == 17 && args[:key] == "rejoin" && kind == "dialogue"
            readmit(args)
          else
            fallback[kind]&.call(args)
          end
        end
      end
      routes.freeze
    end

    private

    def exile_step(args, kind)
      return nil unless @port.progress.completed.include?(12)
      return ally(args) if kind == "choice" && args[:key] == "ally"
      key = args[:key]
      row = SCENES[key]
      return nil unless row && %w[scene dialogue].include?(kind)
      place, actor, action = row
      map, event = args.values_at(:map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :map_id, :event_id]
      identity = [13, key.dup.freeze, place, actor, map, event]
      return nil unless args.values_at(*keys) == identity
      digest = map_digest(args)
      return nil unless digest && reviewed?(args, place, actor, action) &&
                        args.values_at(*keys) == identity && map_digest(args) == digest
      needs_exile = %w[lian mai retreat cogita].include?(key)
      return nil if needs_exile && !@port.progress.fact?("jubilife_banished")
      proof = scene_receipt(args, action)
      return nil unless proof && args.values_at(*keys) == identity
      if %w[banishment retreat].include?(identity[1])
        # Escort scenes deliberately end on a different map; validate the
        # destination receipt without requiring the player to remain at source.
        return nil unless proof["arrived"] == true && proof["safe_exit"] == true && @verify_escort.call(args, proof) == true
      else
        return nil unless reviewed?(args, place, actor, action)
      end
      return nil unless args.values_at(*keys) == identity && map_digest(args) == digest
      progress = @port.progress
      return nil unless progress.completed.include?(12)
      return nil if needs_exile && !progress.fact?("jubilife_banished")
      {"confirmed" => true}.freeze
    end

    def ally(args)
      return nil unless @port.progress.fact?("jubilife_banished") &&
                        reviewed?(args, "ancient-retreat", nil, "choose_clan_ally")
      map_sha = map_digest(args)
      return nil unless map_sha
      stamp = "hisui:mission:13:choose_clan_ally"
      receipt = @choose.call(args, ALLIES.keys.freeze, stamp)
      return nil unless receipt.is_a?(Hash) && receipt["stamp"] == stamp &&
                        receipt["action"] == "choose_clan_ally" && receipt["confirmed"] == true &&
                        receipt["proof"].to_s.match?(SHA) && @verify_scene.call(args, receipt) == true &&
                        reviewed?(args, "ancient-retreat", nil, "choose_clan_ally") && map_digest(args) == map_sha
      clan = ALLIES[receipt["advisor"]]
      return nil unless clan && (!@port.progress.clan || @port.progress.clan == clan)
      {"confirmed" => true, "clan" => clan}.freeze
    end

    def readmit(args)
      site = readmission_site(args)
      return nil unless site && readmission_ready? && readmission_site(args) == site
      return nil unless scene_receipt(args, "readmit_jubilife") && readmission_ready? &&
                        readmission_site(args) == site
      {"confirmed" => true}.freeze
    end

    def readmission_ready?
      progress = @port.progress
      [14, 15, 16].all? { |id| progress.completed.include?(id) } &&
        progress.fact?("red_chain") && @inventory.has_all_story_items?(["red_chain"])
    end

    def readmission_site(args)
      map, event = args.values_at(:map_id, :event_id)
      keys = [:mission, :key, :place, :actor, :map_id, :event_id]
      identity = [17, "rejoin", "galaxy-hall-1f", "Cyllene", map, event]
      return nil unless args.values_at(*keys) == identity
      digest = map_digest(args)
      return nil unless digest && reviewed?(args, "galaxy-hall-1f", "Cyllene", "readmit_jubilife") &&
                        args.values_at(*keys) == identity && map_digest(args) == digest
      [map, event, digest].freeze
    end

    def scene_receipt(args, action)
      map_sha = map_digest(args)
      return nil unless map_sha
      stamp = "hisui:mission:#{args[:mission]}:#{action}"
      row = @scene.call(args, action, stamp)
      if row.is_a?(Hash) && row["stamp"] == stamp && row["action"] == action && row["confirmed"] == true &&
         row["proof"].to_s.match?(SHA) && @verify_scene.call(args, row) == true && map_digest(args) == map_sha
        row
      end
    end

    def map_digest(args)
      sha = @port.bind(args[:map_id])&.fetch("map_sha256", nil)
      sha.dup.freeze if sha.is_a?(String) && sha.match?(SHA)
    end

    def reviewed?(args, place, actor, action)
      map = @port.bind(args[:map_id])
      map && args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place) &&
        @live.call(args[:map_id], args[:event_id]) == true && @reviewed.call(args, action) == true
    end
  end
end
