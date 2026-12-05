# frozen_string_literal: true
# Explicitly staged/opted in by the Windows MapID Lab runtime composition only.
module BlueMapIDLabRegionalStart
  REGION_MAPS = {"JOHTO" => (1000...2000), "HOENN" => (2000...3000),
                 "SINNOH" => (3000...4000)}.freeze

  PROLOGUE = "mapid_physical_prologue".freeze
  PARTNERS = {"JOHTO"=>[:CHIKORITA,:CYNDAQUIL,:TOTODILE].freeze,
              "HOENN"=>[:TREECKO,:TORCHIC,:MUDKIP].freeze,
              "SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze}.freeze

  def self.prologue_state(region)
    return nil unless @lab_enabled.equal?(true) && REGION_MAPS.key?(region) &&
      defined?($PokemonGlobal) && $PokemonGlobal && $PokemonGlobal.respond_to?(:blue_regions)
    state = $PokemonGlobal.blue_regions
    return nil unless state.is_a?(Hash) && !state.frozen? && state["version"] == 1 &&
      state["initial"] == region && state["current"] == region
    entry = state[PROLOGUE]
    return nil unless entry.is_a?(Hash) && entry["version"] == 1 && entry["region"] == region
    if entry["phase"] == "pending" && entry.keys.sort == %w[phase region version]
      [state, entry]
    elsif %w[starter_received complete].include?(entry["phase"]) &&
          entry.keys.sort == %w[phase region starter version] &&
          PARTNERS.fetch(region).any? { |id| id.to_s == entry["starter"] }
      [state, entry]
    end
  rescue StandardError
    nil
  end
  private_class_method :prologue_state

  def self.prologue_pending?(region)
    prologue_state(region)&.last&.fetch("phase") == "pending"
  end

  # A visitor and an old title-granted save have no positive marker.
  def self.prologue_in_progress?(region)
    %w[pending starter_received].include?(prologue_state(region)&.last&.fetch("phase"))
  end

  # The installed physical event calls this after its grant in the same
  # callback. Never infer a first partner when loading an old save.
  def self.record_prologue_starter!(region, mon)
    pair = prologue_state(region)
    return false unless pair && pair.last["phase"] == "pending" && mon &&
      defined?($player) && $player && $player.respond_to?(:party) &&
      $player.party.is_a?(Array) && $player.party.length == 1 && $player.party.first.equal?(mon) &&
      mon.respond_to?(:species) && mon.respond_to?(:level) &&
      PARTNERS.fetch(region).include?(mon.species) && mon.level == 5
    pair.first[PROLOGUE] = pair.last.merge("phase"=>"starter_received", "starter"=>mon.species.to_s)
    true
  end

  # The physical story, not the menu or save loader, confirms completion.
  def self.finish_prologue!(region)
    pair = prologue_state(region)
    return false unless pair && pair.last["phase"] == "starter_received"
    pair.first[PROLOGUE] = pair.last.merge("phase"=>"complete")
    true
  end

  def self.enable!
    return false unless defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:select_and_prepare) &&
      BlueRegionStart.respond_to?(:with_new_game)
    # RegionTravel.rb may be evaluated later in the same Essentials plugin.
    # Only checked_point queries it, and remains sealed until it is available.
    BlueRegionStart.singleton_class.prepend(FreshStart) unless BlueRegionStart.singleton_class.ancestors.include?(FreshStart)
    @lab_enabled = true
  end

  # Unlike a travel receipt, a prologue is ready only if the runtime
  # has mounted the owned start, physical event and route to that event.
  # The provider belongs to the installer overlay, not to a save file.
  def self.scene_point(region)
    range = REGION_MAPS[region]
    return nil unless @lab_enabled.equal?(true) && range && defined?(BlueRegionTravel) &&
      BlueRegionTravel.respond_to?(:installed?) && BlueRegionTravel.installed? &&
      defined?(BlueMapIDRegionalPrologue) &&
      BlueMapIDRegionalPrologue.respond_to?(:verified_spawn) &&
      !File.exist?("Data/blue-compile-request.txt") &&
      !%w[Kanto Johto Hoenn Sinnoh].any? { |name| File.exist?("#{name} pilot.json") }
    raw = BlueMapIDRegionalPrologue.verified_spawn(region)
    return nil unless raw.is_a?(Array) && raw.size == 4 && raw.all? { |n| n.instance_of?(Integer) }
    id, x, y, direction = raw
    return nil unless range.cover?(id) && x >= 0 && y >= 0 && direction == 2
    path = sprintf("Data/Map%03d.rxdata", id)
    return nil unless pbRgssExists?(path)
    map = load_data(path)
    return nil unless x < map.width && y < map.height &&
      map.events.values.none? { |event| event.x == x && event.y == y }
    raw.dup.freeze
  rescue StandardError
    nil
  end

  def self.available?(region)
    !!scene_point(region)
  end

  # The title only chooses a region. It does not offer, grant or register
  # any starter. A fresh save must begin with an empty party.
  def self.request_initial(region)
    @lab_request = nil
    point = scene_point(region)
    return false unless point
    @lab_request = [region.dup.freeze, point].freeze
    true
  end

  def self.consume_initial
    return nil unless @lab_scope
    request, @lab_request = @lab_request, nil
    request
  end

  def self.around_fresh
    outer = @lab_scope
    raise "MapID Lab: Novo Jogo já iniciado." if outer
    @lab_scope = true
    begin
      yield
    ensure
      @lab_scope = nil
      @lab_request = nil
      @lab_choose_identity = false
    end
  end

  def self.choose_fresh_identity
    return unless @lab_scope && @lab_choose_identity
    @lab_choose_identity = false
    # The native selector changes the character and invokes pbTrainerName.
    # The starter transaction belongs to the installed field event.
    pbCharacterSelect
    $game_player.refresh_charset
    $game_player.transparent = false
    raise "MapID Lab: perfil inicial inválido." unless
      $player.name.is_a?(String) && !$player.name.strip.empty? && $player.party.empty?
  end

  def self.apply_fresh(region, witnessed_point)
    point = scene_point(region)
    valid = @lab_scope && point && point == witnessed_point &&
      defined?(BlueRegions) && BlueRegions.respond_to?(:new_state) && BlueRegions.respond_to?(:active?) &&
      defined?(BlueStory) && BlueStory.respond_to?(:choose_mode) &&
      defined?(BlueCampaign) && BlueCampaign.respond_to?(:default_mechanics_for) &&
      BlueRegionStart.respond_to?(:native_decades_start) &&
      defined?($PokemonGlobal) && $PokemonGlobal && defined?($player) && $player &&
      defined?($game_player) && $game_player && defined?($data_system) && $data_system &&
      $player.respond_to?(:party) && $player.party.is_a?(Array) && !$player.party.frozen? && $player.party.empty? &&
      $game_player.respond_to?(:transparent=) && $game_player.respond_to?(:refresh_charset) &&
      [:blue_regions, :blue_story_mode, :blue_campaign_started, :blue_campaign_mechanics,
       :blue_campaign_departure, :blue_traditional_starters].all? { |field|
        $PokemonGlobal.respond_to?(field) && $PokemonGlobal.respond_to?("#{field}=")
      } &&
      [:start_map_id=, :start_x=, :start_y=].all? { |m| $data_system.respond_to?(m) }
    raise "MapID Lab: início não validado. Nenhuma aventura foi gravada." unless valid

    fresh = BlueRegions.new_state(region)
    raise "MapID Lab: estado inicial inválido." unless fresh.is_a?(Hash) &&
      fresh["current"] == region && fresh["initial"] == region && fresh["leagues"] == [] &&
      fresh["achievements"].is_a?(Hash) && fresh["achievements"].values.all? { |list| list == [] }
    # Use the normal campaign defaults without BlueCampaign.begin_journey,
    # which calls Bag.clear. This is a fresh profile, not intro/quest completion.
    defaults = BlueCampaign.default_mechanics_for(region)
    return_point = BlueRegionStart.native_decades_start
    raise "MapID Lab: o retorno nativo a Decades não foi validado." unless return_point.is_a?(Array) &&
      return_point.length == 4 && return_point.all? { |v| v.instance_of?(Integer) } &&
      return_point[0] == 9001 && return_point[1] >= 0 && return_point[2] >= 0 && return_point[3] == 2 &&
      defaults.is_a?(Hash)
    fresh["decades_first_arrival"] = return_point.dup
    fresh[PROLOGUE] = {"version"=>1, "region"=>region, "phase"=>"pending"}
    metadata = $PokemonGlobal
    fields = [:blue_regions, :blue_story_mode, :blue_campaign_started, :blue_campaign_mechanics,
              :blue_campaign_departure, :blue_traditional_starters]
    prior_metadata = fields.to_h { |field| [field, metadata.public_send(field)] }
    prior_start = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
    committed = false
    begin
      metadata.blue_regions = fresh
      BlueStory.choose_mode(:story)
      metadata.blue_traditional_starters = true
      metadata.blue_campaign_started = true
      metadata.blue_campaign_mechanics = defaults
      metadata.blue_campaign_departure = false
      raise "MapID Lab: modo história não ativado." unless BlueRegions.active?
      $game_player.transparent = false
      $game_player.refresh_charset
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = point[0,3]
      committed = true
      @lab_choose_identity = true
    ensure
      unless committed
        $data_system.start_map_id, $data_system.start_x, $data_system.start_y = prior_start
        prior_metadata.each { |field, value| metadata.public_send("#{field}=", value) }
      end
    end
    true
  end

  # Regional fallback applies only when native autoplay is silent and the
  # player has no explicit map setting (including mute). No map bytes change.
  OPENING_BGM = {1002=>["HGSS 104 New Bark Town",85].freeze,
                 2000=>["BLUE_HOENN_Littleroot",80].freeze,
                 2004=>["BLUE_HOENN_Littleroot",80].freeze}.freeze

  module OpeningMusic
    def apply_map(game_map)
      super
      audio = BlueMapIDLabRegionalStart::OPENING_BGM[game_map.map_id]
      return unless audio && !entry("map",game_map.map_id)
      map = game_map.instance_variable_get(:@map)
      track, volume = audio
      path = "Audio/BGM/#{track}.ogg"
      return unless map && !map.autoplay_bgm && File.file?(path) && !File.symlink?(path)
      map.bgm = RPG::AudioFile.new(track,volume,100)
      map.autoplay_bgm = true
    end
  end

  def self.enable_opening_music!
    return unless defined?(BlueMusic) && BlueMusic.respond_to?(:apply_map) && BlueMusic.respond_to?(:entry)
    BlueMusic.singleton_class.prepend(OpeningMusic) unless BlueMusic.singleton_class.ancestors.include?(OpeningMusic)
  end

  module FreshStart
    def with_new_game
      BlueMapIDLabRegionalStart.around_fresh do
        result = super
        BlueMapIDLabRegionalStart.choose_fresh_identity
        result
      end
    end

    def select_and_prepare
      choice = BlueMapIDLabRegionalStart.consume_initial
      return super unless choice
      BlueMapIDLabRegionalStart.apply_fresh(*choice)
    end
  end
end
