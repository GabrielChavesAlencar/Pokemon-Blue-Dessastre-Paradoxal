# frozen_string_literal: true
require "json"
require "set"
require "digest"

module Hisui
  REGION = "hisui"
  CLANS = %w[diamond pearl].freeze
  STARTERS = %w[ROWLET CYNDAQUIL OSHAWOTT].freeze
  # Symbols are stable at the campaign layer; an engine build must map them explicitly.
  REGIONS = {
    "jubi" => "jubilife", "obs" => "obsidian", "mire" => "crimson",
    "cobalt" => "cobalt", "coronet" => "coronet", "alab" => "alabaster",
    "retreat" => "retreat"
  }.freeze
  MISSION_GATES = {
    1 => [], 14 => [13], 15 => [13], 16 => [13], 17 => [14,15,16],
    20 => [19], 21 => [20], 22 => [20], 23 => [20], 24 => [20], 25 => [20],
    26 => [21,22,23,24,25], 27 => [26]
  }.freeze

  class Catalog
    attr_reader :missions, :actors, :battles, :wild, :music, :track_map, :locations, :scripted
    def initialize(folder, tracks: {})
      @folder = folder
      @missions = load_file("story.json").fetch("missions").to_h { |m| [Integer(m.fetch("id")), m] }
      actors_blob = load_file("actors.json")
      @actors = actors_blob.fetch("npcs")
      @battles = actors_blob.fetch("trainer_battles")
      @wild = %w[encounters_west.json encounters_east.json].each_with_object({}) do |name, h|
        load_file(name).each { |k, v| h[k] = v if REGIONS.value?(k) }
      end
      @music = load_file("music.json")
      @track_map = tracks
      @locations = load_file("locations.json").fetch("regions")
      @scripted = load_file("story_battles.json")
    end

    def load_file(name)
      JSON.parse(File.binread(File.join(@folder, name)))
    end

    def requires(id)
      return MISSION_GATES.fetch(id) if MISSION_GATES.key?(id)
      row = @missions.fetch(id)
      return Array(row["requires"]).map { |v| Integer(v) } if row.key?("requires")
      [id - 1]
    end

    def region(key)
      REGIONS.fetch(key.to_s, key.to_s)
    end

    def provisional_zone(map_region, x, y, radius: 22)
      layer = @locations[region(map_region)]
      return nil unless layer && x.is_a?(Integer) && y.is_a?(Integer)
      w, h = layer.fetch("size")
      return nil unless x >= 0 && y >= 0 && x < w && y < h
      found = layer.fetch("markers").min_by { |m| (m.fetch("tile")[0] - x)**2 + (m.fetch("tile")[1] - y)**2 }
      return nil unless found
      tx, ty = found.fetch("tile")
      return nil if (tx - x)**2 + (ty - y)**2 > radius * radius
      found.fetch("name")
    end

    def encounter_table(region_key, area, setting)
      area = area.to_s
      zone = @wild[region(region_key)]
      return nil unless zone && !area.empty?
      table = zone[setting == :cave ? "cave_tables" : "location_tables"] || {}
      # Names are tied to the approved location inventory; do not guess another pool.
      table[area]
    end

    def fight(key, clan: nil)
      id = key.to_s
      a = @scripted.fetch("aliases")[id]
      return @scripted.fetch("scripted")[id] if a.nil?
      return Array(a).filter_map { |group| trainer(group) } if a.is_a?(Array)
      if a.is_a?(Hash)
        return trainer(a[clan]) if a.key?("diamond")
        return @scripted.fetch("scripted")[a["scripted"]] if a["scripted"]
        row = trainer(a["trainer"])
        return row && row.merge("teams" => a.fetch("rounds").map { |i| row.fetch("teams").fetch(i) },
                                "script_key" => id)
      end
      trainer(a)
    end

    def trainer(key)
      @battles.find { |t| t.fetch("key").to_s == key.to_s }
    end
  end

  class Progress
    attr_reader :active, :completed, :abilities, :starter, :clan, :won_trainers, :grants
    def initialize(catalog, porter: nil)
      @catalog, @porter = catalog, porter
      @active, @completed, @abilities = {}, Set.new, Set.new
      @won_trainers, @grants, @facts = Set.new, Set.new, Set.new
      @starter, @clan = nil, nil
    end

    # An adapter may translate an existing HS01 snapshot. This never writes a shared save.
    def recover_opening(snapshot)
      return :invalid unless snapshot.is_a?(Hash)
      starter = (snapshot[:starter] || snapshot["starter"]).to_s.upcase
      phase = (snapshot[:phase] || snapshot["phase"]).to_s
      return :invalid unless phase == "starter_chosen" && STARTERS.include?(starter)
      return :invalid if @starter && @starter != starter
      if @completed.include?(1) && @starter == starter
        @active.delete(1) # Repair an overlapping cursor left by a prior handoff.
        return :already_applied
      end
      @starter = starter
      @active.delete(1)
      @completed.add(1)
      @facts.merge(%w[arc_phone practice_complete first_night starter])
      if @catalog.missions.key?(2) && !@completed.include?(2)
        # HS01 has covered the initial Cyllene/Laventon steps. Move forward
        # to Volo without undoing any progress already recorded beyond him.
        offset = @catalog.missions.fetch(2).fetch("steps").index { |row| row["key"] == "first-volo" }
        @active[2] = [@active.fetch(2, 0), offset].max if offset
        grant_values("mission:2:hs01-reward", "poke_ball:20")
      end
      :opening_adopted
    end

    def regional_snapshot
      {
        "schema" => "hisui-state-v1", "starter" => @starter&.dup, "clan" => @clan&.dup,
        "active" => @active.dup, "completed" => @completed.to_a.sort,
        "abilities" => @abilities.to_a.sort.map(&:dup), "grants" => @grants.to_a.sort.map(&:dup),
        "trainers_won" => @won_trainers.to_a.sort.map(&:dup), "facts" => @facts.to_a.sort.map(&:dup)
      }.freeze
    end

    # Load only the Hisui namespace. A malformed snapshot never partially mutates progress.
    def restore_regional_snapshot(data)
      return :invalid unless data.is_a?(Hash) && data["schema"] == "hisui-state-v1"
      starter, clan = data.values_at("starter", "clan")
      return :invalid unless (starter.nil? || STARTERS.include?(starter)) &&
                             (clan.nil? || CLANS.include?(clan))
      active, completed = data.values_at("active", "completed")
      return :invalid unless active.is_a?(Hash) && completed.is_a?(Array) &&
                             completed.uniq.size == completed.size &&
                             completed.all? { |id| id.is_a?(Integer) && @catalog.missions.key?(id) }
      next_active = {}
      active.each do |key, index|
        return :invalid unless key.to_s.match?(/\A[1-9][0-9]*\z/)
        id = key.to_i
        mission = @catalog.missions[id]
        return :invalid unless mission && !completed.include?(id) && !next_active.key?(id) &&
                               index.is_a?(Integer) && index.between?(0, mission.fetch("steps").size - 1)
        next_active[id] = index
      end
      completed_set = Set.new(completed)
      return :invalid unless (completed + next_active.keys).all? do |id|
        @catalog.requires(id).all? { |dependency| completed_set.include?(dependency) }
      end
      names = %w[abilities grants trainers_won facts]
      return :invalid unless names.all? do |name|
        list = data[name]
        list.is_a?(Array) && list.all? { |v| v.is_a?(String) && !v.empty? } &&
          list.uniq.size == list.size
      end
      return :invalid unless data["abilities"].all? { |v| v.start_with?("ride:") && data["facts"].include?(v) } &&
                             data["trainers_won"].all? { |key| @catalog.trainer(key) }
      return :invalid unless restored_choice?(2, "starter", starter, "starter", data["facts"], next_active, completed_set) &&
                             restored_choice?(13, "ally", clan, "clan_ally", data["facts"], next_active, completed_set,
                                              allow_pending: true)
      @active, @completed = next_active, completed_set
      @abilities, @grants, @won_trainers, @facts = names.map { |name| Set.new(data.fetch(name).map(&:dup)) }
      @starter, @clan = starter&.dup, clan&.dup
      :restored
    end

    def fact?(key)
      @facts.include?(key.to_s)
    end

    def begin_mission(id)
      id = Integer(id)
      return :unknown unless @catalog.missions.key?(id)
      return :done if @completed.include?(id)
      return :active if @active.key?(id)
      return :blocked unless @catalog.requires(id).all? { |d| @completed.include?(d) }
      @active[id] = 0
      :started
    end

    def current_step(id)
      return nil unless @active.key?(id)
      @catalog.missions.fetch(id).fetch("steps")[@active.fetch(id)]
    end

    def select_clan(clan)
      name = clan.to_s.downcase
      return :invalid unless CLANS.include?(name)
      return :selected if @completed.include?(13) && @clan == name
      return :invalid unless current_step(13)&.fetch("key", nil) == "ally"
      return :invalid if @clan && @clan != name
      @clan = name
      @facts.add("clan_ally")
      :selected
    end

    def origin_pair
      return nil unless @clan
      @clan == "diamond" ? %w[DIALGA PALKIA_ORIGIN] : %w[PALKIA DIALGA_ORIGIN]
    end

    # Evidence is provided by a verified, region-only game adapter. A defeat never advances.
    def hisui_plates_ready?(ids)
      ids.is_a?(Array) && PLATES.all? { |plate| ids.include?(plate) }
    end

    def finish_volo_chain(evidence)
      return :blocked if @applying_volo_chain || @completed.include?(26)
      return :blocked unless current_step(26)&.fetch("key") == "volo" &&
                             evidence.is_a?(Hash) && evidence["hisui_volo_chain"] == true &&
                             evidence["rounds"] == %w[VOLO GIRATINA GIRATINA_ORIGIN] &&
                             evidence["outcome"] == "win" && evidence["heal_between_rounds"] == false &&
                             hisui_plates_ready?(evidence["plate_ids"])
      snapshot = regional_snapshot
      @applying_volo_chain = true
      committed = false
      begin
        first = acknowledge(26, step_key: "volo", place: "temple-of-sinnoh", kind: "battle", actor: "Volo",
                            evidence: {"outcome" => "win", "battle" => "volo_final",
                                       "plate_ids" => evidence["plate_ids"]})
        return :blocked unless first == :advanced
        second = acknowledge(26, step_key: "giratina", place: "temple-of-sinnoh", kind: "battle-sequence",
                             actor: "Giratina", evidence: {"outcome" => "win",
                             "battle" => "giratina_altered_then_origin", "rounds" => %w[GIRATINA GIRATINA_ORIGIN],
                             "heal_between_rounds" => false})
        committed = second == :completed
        committed ? :completed : :blocked
      ensure
        restore_regional_snapshot(snapshot) unless committed
        @applying_volo_chain = false
      end
    end

    def acknowledge(id, step_key:, place:, kind:, evidence: {}, actor: nil)
      id = Integer(id)
      return :blocked if id == 26 && %w[volo giratina].include?(step_key.to_s) && !@applying_volo_chain
      index = @active[id]
      step = current_step(id)
      # The lake trio can be sought in any order. The Plate is still gated by all three.
      if id == 21 && index && index < 3
        trio = @catalog.missions.fetch(id).fetch("steps").first(3)
        picked_index = trio.index { |row| row.fetch("key").to_s == step_key.to_s }
        if picked_index
          index = picked_index
          step = trio[index]
          return :already_applied if fact?("caught:#{step.fetch('battle')}")
        end
      end
      return :blocked unless step && step.fetch("key").to_s == step_key.to_s &&
                             step.fetch("place").to_s == place.to_s &&
                             step.fetch("kind").to_s == kind.to_s
      return :blocked if step["kind"] == "system-award"
      return :wrong_actor if step["actor"] && step["actor"].to_s != actor.to_s
      return :invalid unless evidence.is_a?(Hash)
      ev = evidence.transform_keys(&:to_s)
      return :blocked unless prerequisites_met?(step["requires"], ev)
      if id == 26 && step["key"] == "giratina" && ev["outcome"] == "loss"
        # The in-game sequence restarts with Volo and never heals between phases.
        @facts.delete("volo_final")
        @active[id] = @catalog.missions.fetch(id).fetch("steps").index { |s| s["key"] == "volo" }
        return :retry_from_volo
      end
      return :retry unless result_ok?(step, ev)
      apply_step_grants(id, step, ev, index)
      if id == 21 && index < 3
        trio = @catalog.missions.fetch(id).fetch("steps").first(3)
        remaining = trio.index { |row| !fact?("caught:#{row.fetch('battle')}") }
        if remaining
          @active[id] = remaining
        else
          award = @catalog.missions.fetch(id).fetch("steps").fetch(3)
          if award["kind"] == "system-award" && prerequisites_met?(award["requires"], {})
            apply_step_grants(id, award, {}, 3)
            @active[id] = 4
          else
            @active[id] = 3
          end
        end
      else
        @active[id] += 1
      end
      return :advanced if current_step(id)
      @active.delete(id)
      @completed.add(id)
      grant_values("mission:#{id}", @catalog.missions.fetch(id)["unlock"])
      :completed
    end

    # Mission 21 exposes three separate capture events. A reviewed cave event
    # may explicitly choose its own pending lake step rather than using the
    # default cursor, which only indicates the first remaining capture.
    def selected_fight(id, step_key: nil)
      step = current_step(id)
      if step_key
        if id == 21 && @active[id] && @active[id] < 3
          trio = @catalog.missions.fetch(id).fetch("steps").first(3)
          step = trio.find { |row| row.fetch("key") == step_key.to_s }
          return nil unless step && !fact?("caught:#{step.fetch('battle')}")
        else
          return nil unless step && step.fetch("key") == step_key.to_s
        end
      end
      return nil unless step && step["battle"]
      @catalog.fight(step["battle"], clan: @clan)
    end

    def visible_npcs(place)
      @catalog.actors.select do |a|
        a.fetch("place").to_s == place.to_s && eligible?(a["availability"] || {})
      end
    end

    def available_battle(key, place)
      row = @catalog.trainer(key)
      return nil unless row && row.fetch("place").to_s == place.to_s
      return nil if row.fetch("repeatable", false) != true && @won_trainers.include?(key.to_s)
      return nil if row["mission"] && !@active.key?(row["mission"].to_i)
      return nil unless eligible?(row["availability"] || {})
      row
    end

    def trainer_result(key, place:, battle_id:, result:)
      row = available_battle(key, place)
      return :blocked unless row && battle_id.to_s == row.fetch("key").to_s
      return :retry unless result.to_s == "win"
      @won_trainers.add(key.to_s)
      grant_values("trainer:#{key}", row["grant"])
      :won
    end

    def eligible?(data)
      completed = Array(data["mission_complete"]).map(&:to_i)
      return false unless completed.all? { |id| @completed.include?(id) }
      return true unless data["mission_min"]
      maximum_reached = ([@completed.to_a.max, @active.keys.max].compact.max || 0)
      maximum_reached >= data["mission_min"].to_i
    end

    private

    # A checkpoint cannot pass a mandatory choice with no selection, or
    # bring a future selection forward. Clan confirmation may be retried
    # while the ally scene is still open; it can never change that clan.
    def restored_choice?(mission, step_key, value, fact, facts, active, completed, allow_pending: false)
      return false unless facts.include?(fact) == !value.nil?
      steps = @catalog.missions.dig(mission, "steps")
      position = steps&.index { |step| step["key"] == step_key }
      return true unless position
      cursor = active[mission]
      return !value.nil? if completed.include?(mission) || (cursor && cursor > position)
      value.nil? || (allow_pending && cursor == position)
    end

    PLATES = %w[fist_plate sky_plate toxic_plate earth_plate stone_plate insect_plate
                flame_plate splash_plate meadow_plate zap_plate mind_plate icicle_plate
                draco_plate dread_plate iron_plate pixie_plate blank_plate].freeze

    def prerequisites_met?(values, ev)
      Array(values).all? do |v|
        if v.is_a?(Integer)
          @completed.include?(v)
        elsif !v.is_a?(String)
          false
        elsif @facts.include?(v)
          true
        elsif v.start_with?("mode:")
          ev["mode"].to_s == v.split(":",2)[1]
        elsif v.start_with?("time:")
          ev["time"].to_s == v.split(":",2)[1]
        elsif v.start_with?("research_points:")
          ev["research_points"].is_a?(Integer) && ev["research_points"] >= v.split(":",2)[1].to_i
        elsif v == "answer_eyes_60131"
          ev["answer"].to_s == "60131"
        elsif v == "answer_emotions"
          ev["emotions_answered"] == true
        elsif v == "persist_with_balms"
          ev["persevered"] == true
        elsif v == "hisui_dex:all_non_mythicals_caught"
          ev["hisui_dex_all_non_mythicals"] == true
        elsif v == "plates:17"
          PLATES.all? { |plate| Array(ev["plate_ids"]).include?(plate) }
        elsif %w[apricorn tumblestone wood:3].include?(v)
          bag = ev["bag"]
          item, count = v.split(":",2)
          bag.is_a?(Hash) && bag[item].is_a?(Integer) && bag[item] >= (count || 1).to_i
        else
          false
        end
      end
    end

    def result_ok?(step, ev)
      kind = step.fetch("kind").to_s
      battle = step["battle"].to_s
      case kind
      when "battle"
        ev["outcome"] == "win" && ev["battle"].to_s == battle &&
          (battle != "firespit_sisters" || ev["rounds"] == %w[clover_firespit coin_firespit charm_firespit])
      when "battle-sequence"
        ev["outcome"] == "win" && ev["battle"].to_s == battle &&
          ev["rounds"] == %w[GIRATINA GIRATINA_ORIGIN] && ev["heal_between_rounds"] == false
      when "noble", "origin-noble"
        return false unless ev["battle"].to_s == battle && ev["noble_cleared"] == true
        return ev["capture_confirmed"] == true && ev["credits_confirmed"] == true &&
          origin_pair && ev["species"] == origin_pair[1] if kind == "origin-noble"
        true
      when "battle-or-capture"
        ev["battle"].to_s == battle &&
          (ev["outcome"] == "win" || ev["capture_confirmed"] == true)
      when "capture"
        target = battle == "first_legend" ? origin_pair&.first : battle.upcase
        target && ev["capture_confirmed"] == true && Array(ev["species"]).include?(target)
      when "choice"
        if step["key"] == "starter"
          ev["confirmed"] == true && STARTERS.include?(ev["species"]) && (!@starter || @starter == ev["species"])
        else
          ev["confirmed"] == true && select_clan(ev["clan"]) != :invalid
        end
      when "rank"
        target = Array(step["grant"]).find { |entry| entry.to_s.start_with?("survey_rank:") }.to_s.split(":")[1].to_i
        ev["rank"].is_a?(Integer) && ev["rank"] >= target
      when "item"
        ev["item_received"] == true
      when "tutorial"
        ev["practice_complete"] == true
      when "craft"
        ev["crafted"] == true
      when "trade"
        ev["trade_confirmed"] == true
      when "puzzle", "trial", "dex", "research", "expedition", "gate", "ride", "dialogue", "scene"
        ev["confirmed"] == true
      else
        false
      end
    end

    def apply_step_grants(id, step, evidence, index)
      kind, battle = step.fetch("kind").to_s, step["battle"].to_s
      if step["key"] == "starter"
        @starter = evidence["species"]
        @facts.add("starter")
      end
      unless battle.empty?
        @facts.add(battle)
        @facts.add("resolved:#{battle}")
        if %w[capture battle-or-capture origin-noble].include?(kind) && evidence["capture_confirmed"] == true
          @facts.add("caught:#{battle}")
          Array(evidence["species"]).each { |s| @facts.add("caught:#{s.downcase}") if s.is_a?(String) }
          @facts.add("first_legend") if battle == "first_legend"
        end
      end
      grants = Array(step["grant"]).reject do |value|
        value.to_s.start_with?("starter:rowlet_or", "first_legend:adaman_", "counterpart:adaman_", "clan_ally:adaman_")
      end
      @facts.merge(grants.map(&:to_s))
      grant_values("mission:#{id}:#{index}:#{step['key']}", grants)
    end

    def grant_values(prefix, data)
      (data.is_a?(Array) ? data : [data]).compact.each do |v|
        key = v.is_a?(Hash) ? (v["key"] || v["ability"] || v["item"] || v["flag"]) : v.to_s
        next unless key && !key.empty?
        stamp = "#{prefix}:#{key}"
        next if @grants.include?(stamp)
        # Recording a pending grant leaves delivery and persistence to the future adapter.
        @grants.add(stamp)
        @facts.add(key)
        @abilities.add(key) if key.start_with?("ride:")
      end
    end
  end

  class Encounters
    # Per-thousand on a landed, unblocked step. No grass check.
    RATE = {land: 110, cave: 120, water: 95}.freeze
    WATER_SURFACES = %w[water shoal shallow_water deep_water sea river lake].freeze
    SAFE_SURFACES = %w[cliff void door altar bridge transfer].freeze
    SAFE_AREAS = /\b(?:Base Camp|Fieldlands Camp|Heights Camp|Mirelands Camp|Bogbound Camp|Beachside Camp|Coastlands Camp|Highlands Camp|Mountain Camp|Summit Camp|Snowfields Camp|Icepeak Camp|Diamond Settlement|Pearl Settlement)\b/i
    def initialize(catalog, rng: Random.new)
      @catalog, @rng = catalog, rng
      @last_serial, @cooldown = nil, 0
    end

    def on_step(region:, map_region:, area:, setting:, surface:, serial:, moved:,
                can_encounter:, has_party:, time:, mode: :foot, scripted: false, safe: false)
      return nil unless region.to_s == REGION && moved == true && serial.is_a?(Integer)
      return nil if @last_serial && serial <= @last_serial
      @last_serial = serial
      return nil unless can_encounter == true && has_party == true && !scripted && !safe
      area, surface, setting = area.to_s, surface.to_s, setting.to_s.to_sym
      return nil if area.empty? || SAFE_AREAS.match?(area) || SAFE_SURFACES.include?(surface)
      return nil unless %i[outdoor cave].include?(setting)
      return nil if %w[jubilife retreat].include?(@catalog.region(map_region))
      water = WATER_SURFACES.include?(surface)
      return nil if water && mode.to_s != "basculegion"
      return nil if !water && mode.to_s == "braviary"
      data = @catalog.encounter_table(map_region, area, setting)
      return nil unless data && data["habitat"] != "safe"
      return nil if water != (data["habitat"] == "water")
      slot_source = data.fetch("slots")
      period = %w[night deep_night].include?(time.to_s) ? "night" : "day"
      slots = slot_source.select do |species,min,max,w,t|
        [period,"any"].include?(t.to_s) && !species.to_s.empty? &&
          min.is_a?(Integer) && max.is_a?(Integer) && min.between?(1,100) &&
          max.between?(min,100) && w.is_a?(Integer) && w > 0
      end
      return nil if slots.empty?
      if @cooldown > 0
        @cooldown -= 1
        return nil
      end
      chance = RATE.fetch(water ? :water : setting == :cave ? :cave : :land)
      return nil unless @rng.rand(1000) < chance
      roll = @rng.rand(slots.sum { |slot| slot[3] })
      row = slots.find { |slot| roll -= slot[3]; roll < 0 }
      return nil unless row
      species, low, high = row
      @cooldown = 4
      {region: REGION, kind: :wild, species: species, level: @rng.rand(low..high),
       setting: setting, habitat: data["habitat"], zone: area, period: period}.freeze
    end
  end

  class AudioRouter
    def initialize(catalog)
      @catalog = catalog
      @current = nil
    end

    def clear
      @current = nil
    end

    def cue(region:, context:, time:, battle_context: nil, legendary: nil, intro_noble: nil)
      return {action: :inherit} unless region.to_s == REGION
      src = @catalog.music
      contexts = src.fetch("contexts")
      battle_config = contexts[battle_context.to_s]
      config = battle_config || field_config(contexts, context)
      symbol = legendary && config.fetch("battle_by_event", {})[legendary.to_s]
      symbol ||= intro_noble && config.fetch("intro_by_species", {})[intro_noble.to_s]
      phase = %w[day night dawn deep_night].include?(time.to_s) ? time.to_s : "day"
      # A map such as Hall of Origin can define both an exploration cue
      # and a battle cue. Entering the map alone must use exploration.
      symbol ||= (battle_config && (config["battle"] || config["alert"])) || config[phase] || config["default"]
      if !symbol && config["mode"] == "ambient_only"
        return {action: :inherit} unless @current
        @current = nil
        return {action: :fade_hisui_bgm_only, ms: 450}
      end
      track = symbol && src.fetch("tracks")[symbol]
      file = symbol && @catalog.track_map[symbol]
      return {action: :inherit, missing: symbol} unless track && verified_local?(file)
      return {action: :keep, track: symbol} if @current == symbol
      @current = symbol
      {action: :crossfade, track: symbol, source: file.fetch("path"), ms: 450}
    end

    private

    # Some interiors (such as the lodgings) explicitly share their town's
    # field cue. Follow only catalog references; cycles and missing targets
    # leave the host's original music in control.
    def field_config(contexts, context)
      visited = {}
      key = context.to_s
      loop do
        return {} if key.empty? || visited[key]
        visited[key] = true
        row = contexts[key]
        return {} unless row.is_a?(Hash)
        return row unless row.key?("inherit")
        parent = row["inherit"]
        return {} unless parent.is_a?(String)
        key = parent
      end
    end

    def verified_local?(row)
      return false unless row.is_a?(Hash) && row["licensed"] == true && row["path"].is_a?(String) &&
                           row["sha256"].to_s.match?(/\A[0-9a-f]{64}\z/) && File.file?(row["path"])
      Digest::SHA256.file(row["path"]).hexdigest == row["sha256"]
    rescue SystemCallError
      false
    end
  end
end
