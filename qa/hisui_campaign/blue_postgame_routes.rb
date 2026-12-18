# frozen_string_literal: true
require_relative "world_port"

module Hisui
  class BluePostgameRoutes
    CAPTURES = {
      [21, "mesprit"] => ["verity-cavern", "Mesprit", "MESPRIT", "lake_open:verity"],
      [21, "azelf"] => ["valor-cavern", "Azelf", "AZELF", "lake_open:valor"],
      [21, "uxie"] => ["acuity-cavern", "Uxie", "UXIE", "lake_open:acuity"],
      [22, "heatran"] => ["lava-dome-sanctum", "Heatran", "HEATRAN", "ride:basculegion"],
      [23, "cresselia"] => ["moonview-arena", "Cresselia", "CRESSELIA", nil],
      [24, "regigigas"] => ["snowpoint-temple-b1f", "Regigigas", "REGIGIGAS", "snowpoint_regigigas_door_open"]
    }.freeze
    SCENES = {
      [19, "wake"] => ["your-quarters", nil, "wake_after_credits", "credits_rolled"],
      [19, "survey"] => ["galaxy-hall-1f", "Cyllene", "postgame_survey", nil],
      [20, "heights"] => ["heights-camp", "Volo", "myths_start", nil],
      [20, "consult"] => ["cogita-tent", "Cogita", "listen_to_plate_leads", "stone_plate"],
      [25, "report"] => ["cogita-tent", "Cogita", "report_fist_plate", "fist_plate"]
    }.freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, battles:, captures:, inventory:, live:, reviewed:, scene:, verify_scene:,
                   prepare_encounter:, verify_encounter:)
      @port, @battles, @captures, @inventory = port, battles, captures, inventory
      @live, @reviewed, @scene, @verify_scene = live, reviewed, scene, verify_scene
      @prepare_encounter, @verify_encounter = prepare_encounter, verify_encounter
    end

    def story_handlers(fallback)
      routes = fallback.dup
      %w[scene dialogue battle-or-capture capture puzzle battle].each do |kind|
        routes[kind] = lambda do |args|
          (19..25).include?(args[:mission]) ? play(args, kind, fallback[kind]) : fallback[kind]&.call(args)
        end
      end
      routes.freeze
    end

    private

    def play(args, kind, previous)
      m, key = args.values_at(:mission, :key)
      return nil unless key.is_a?(String) && postgame_open?(m)
      key = key.dup.freeze
      # Native scenes and encounters may yield while progress is reloaded.
      # Accept a result only if its mission still has the required unlocks.
      result = play_step(args, kind, previous, m, key)
      return nil unless result && args.values_at(:mission, :key) == [m, key] && postgame_open?(m)
      result
    end

    def postgame_open?(mission)
      progress = @port.progress
      return false unless progress.completed.include?(18) && progress.fact?("credits_rolled")
      return progress.completed.include?(19) if mission == 20
      return progress.completed.include?(20) && progress.fact?("plate_investigations_open") if mission >= 21
      true
    end

    def play_step(args, kind, previous, m, key)
      return scene_step(args) if SCENES.key?([m, key]) && %w[scene dialogue].include?(kind)
      return capture_step(args, previous) if CAPTURES.key?([m, key]) && kind == "capture"
      case [m, kind, key]
      when [20, "battle-or-capture", "alpha"]
        return nil unless args[:battle_key] == "alpha_vespiquen"
        site = encounter_site(args, "grueling-grove", nil, "vespiquen_alpha")
        return nil unless site
        result = previous&.call(args)
        # A native battle or capture may yield to the engine. An outcome from
        # a replaced event or map cannot advance Volo's investigation.
        return nil unless encounter_site(args, "grueling-grove", nil, "vespiquen_alpha") == site
        result
      when [24, "puzzle", "open-door"]
        site = encounter_site(args, "snowpoint-temple-b1f", nil, "regigigas_pressure_door")
        return nil unless site
        # Let the native gate check the three actual Plates and open the door.
        # A callback from a replaced floor or event cannot confirm this step.
        result = previous&.call(args)
        return nil unless encounter_site(args, "snowpoint-temple-b1f", nil, "regigigas_pressure_door") == site
        result
      when [25, "battle", "rematch"]
        rematch(args)
      end
    end

    def capture_step(args, previous)
      place, actor, species, fact = CAPTURES.fetch([args[:mission], args[:key]])
      return nil if fact && !@port.progress.fact?(fact)
      battle_key = species.downcase
      capture_action = "capture_#{battle_key}"
      return nil unless capture_spec?(args, battle_key, species)
      location = encounter_site(args, place, actor, capture_action)
      return nil unless location
      # A previous capture receipt can close a pending step without replaying
      # the shield or approach, but cannot create a new opponent.
      if [22, 23].include?(args[:mission])
        result = @captures.encounter(args, :capture, allow_new: false)
        unless result
          action = species == "HEATRAN" ? "heatran_shield_open" : "cresselia_approach_clear"
          return nil unless encounter_site(args, place, actor, capture_action) == location
          receipt = @prepare_encounter.call(args, action)
          return nil unless receipt.is_a?(Hash) && receipt["action"] == action && receipt["ready"] == true &&
                            receipt["proof"].to_s.match?(SHA) && @verify_encounter.call(args, receipt) == true
          # Opening the shield or approaching the opponent can run an async
          # native scene. Do not launch a fresh encounter on a replaced map.
          return nil unless encounter_site(args, place, actor, capture_action) == location &&
                            capture_spec?(args, battle_key, species)
          return nil if fact && !@port.progress.fact?(fact)
          result = previous&.call(args)
        end
      else
        result = previous&.call(args)
      end
      return nil unless result.is_a?(Hash) && result.values_at("battle", "capture_confirmed", "species") ==
                        [battle_key, true, [species]]
      # A verified capture can be resumed later, but a replaced encounter
      # site must not confirm this story step or unlock its rewards.
      return nil if fact && !@port.progress.fact?(fact)
      return nil unless encounter_site(args, place, actor, capture_action) == location &&
                        capture_spec?(args, battle_key, species)
      result
    end

    def capture_spec?(args, battle_key, species)
      fight = args[:fight]
      args[:battle_key] == battle_key && fight.is_a?(Hash) && fight["species"] == species && fight["level"] == 70
    end

    def encounter_site(args, place, actor, action)
      mission, step, map_id, event_id = args.values_at(:mission, :key, :map_id, :event_id)
      map = @port.bind(map_id)
      digest = map && map["map_sha256"]
      return nil unless digest.is_a?(String) && digest.match?(SHA) && step.is_a?(String)
      location = [mission, step.dup.freeze, map_id, event_id, digest.dup.freeze].freeze
      return nil unless args[:place] == place && args[:actor] == actor && Array(map["places"]).include?(place)
      return nil unless @live.call(map_id, event_id) == true && @reviewed.call(args, action) == true
      # Review hooks can yield to native logic. Don't return the pre-review
      # identity if the event arguments or installed map changed during review.
      return nil unless args.values_at(:mission, :key, :map_id, :event_id, :place, :actor) ==
                        [mission, location[1], map_id, event_id, place, actor]
      current = @port.bind(map_id)
      return nil unless current && current["map_sha256"] == location[4] && Array(current["places"]).include?(place)
      location
    end

    def scene_step(args)
      place, actor, action, fact = SCENES.fetch([args[:mission], args[:key]])
      return nil if fact && !@port.progress.fact?(fact)
      return nil if %w[stone_plate fist_plate].include?(fact) && !@inventory.has_all_story_items?([fact])
      location = encounter_site(args, place, actor, action)
      return nil unless location
      stamp = "hisui:postgame:#{action}"
      row = @scene.call(args, action, stamp)
      return nil unless row.is_a?(Hash) && row["stamp"] == stamp && row["action"] == action &&
                        row["confirmed"] == true && row["proof"].to_s.match?(SHA)
      return nil unless encounter_site(args, place, actor, action) == location && @verify_scene.call(args, row) == true
      # Cogita must still be in the reviewed scene and the Plate must remain in
      # the bag before the consultation/report advances story progress.
      return nil if fact && !@port.progress.fact?(fact)
      return nil if %w[stone_plate fist_plate].include?(fact) && !@inventory.has_all_story_items?([fact])
      return nil unless encounter_site(args, place, actor, action) == location
      {"confirmed" => true}.freeze
    end

    def rematch(args)
      return nil unless args[:battle_key] == "kamado_rematch"
      site = encounter_site(args, "prelude-beach", "Kamado", "kamado_rematch")
      return nil unless site
      party = [["GOLEM", 65], ["BRAVIARY_HISUI", 65], ["CLEFABLE", 65], ["SNORLAX", 66]]
      fight = args[:fight]
      return nil unless fight.is_a?(Hash) && fight.values_at("key", "kind", "trainer", "mission") ==
                        ["kamado_prelude", "trainer", "Kamado", 25] &&
                        fight["teams"] == [party.map { |species, level| {"species" => species, "level" => level} }]
      return nil unless encounter_site(args, "prelude-beach", "Kamado", "kamado_rematch") == site
      return nil unless @battles.launch_trainer(fight) == :win
      # Only the event that actually began the rematch can release the Plate.
      return nil unless encounter_site(args, "prelude-beach", "Kamado", "kamado_rematch") == site
      {"outcome" => "win", "battle" => "kamado_rematch"}.freeze
    end

  end
end
