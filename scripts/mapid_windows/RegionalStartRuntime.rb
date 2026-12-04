# frozen_string_literal: true
# Explicitly staged/opted in by the Windows MapID Lab runtime composition only.
module BlueMapIDLabRegionalStart
  RUNTIME_POINTS = {
    "JOHTO" => {"arrival"=>[1002,13,35,2].freeze, "agent"=>[1002,13,36,8].freeze,
                "starter_roster"=>%w[CHIKORITA CYNDAQUIL TOTODILE].freeze}.freeze,
    "HOENN" => {"arrival"=>[2000,10,10,2].freeze, "agent"=>[2000,10,11,8].freeze,
                "starter_roster"=>%w[TREECKO TORCHIC MUDKIP].freeze}.freeze,
    "SINNOH" => {"arrival"=>[3002,18,18,2].freeze, "agent"=>[3002,18,19,8].freeze,
                 "starter_roster"=>%w[TURTWIG CHIMCHAR PIPLUP].freeze}.freeze
  }.freeze
  LABELS = {"JOHTO"=>"Johto", "HOENN"=>"Hoenn", "SINNOH"=>"Sinnoh"}.freeze
  TRAVEL_METHODS = {"JOHTO"=>:lab_johto_points, "HOENN"=>:lab_hoenn_points,
                    "SINNOH"=>:sinnoh_points}.freeze

  def self.enable!
    return false unless defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:select_and_prepare) &&
      BlueRegionStart.respond_to?(:with_new_game) && defined?(BlueRegionTravel)
    BlueRegionStart.singleton_class.prepend(FreshStart) unless BlueRegionStart.singleton_class.ancestors.include?(FreshStart)
    @lab_enabled = true
  end

  def self.roster(region)
    c = RUNTIME_POINTS[region]
    return nil unless c && defined?(GameData::Species) && GameData::Species.respond_to?(:try_get)
    records = c["starter_roster"].map do |id|
      row = GameData::Species.try_get(id.to_sym)
      return nil unless row && row.respond_to?(:id) && row.id == id.to_sym &&
                        row.respond_to?(:name) && row.name.is_a?(String) && !row.name.empty?
      [row.id, row.name]
    end
    records
  rescue StandardError
    nil
  end

  def self.checked_point(region)
    c = RUNTIME_POINTS[region]
    method = TRAVEL_METHODS[region]
    return nil unless @lab_enabled.equal?(true) && c && method && defined?(BlueRegionTravel) &&
      BlueRegionTravel.respond_to?(:installed?) && BlueRegionTravel.installed? &&
      BlueRegionTravel.respond_to?(method) && !File.exist?("Data/blue-compile-request.txt") &&
      !%w[Kanto Johto Hoenn Sinnoh].any? { |name| File.exist?("#{name} pilot.json") }
    pair = BlueRegionTravel.public_send(method)
    return nil unless pair.eql?([c["arrival"], c["agent"]])
    c["arrival"]
  rescue StandardError
    nil
  end

  def self.available?(region)
    !!(checked_point(region) && roster(region))
  end

  # Title selects in memory only. Closing/backing out never starts a new game,
  # touches global campaign state, opens a save slot, or grants a Pokémon.
  def self.request_initial(region)
    @lab_request = nil
    return false unless checked_point(region) && (choices = roster(region))
    index = pbMessage(_INTL("Escolha seu Pokémon inicial de {1}.", LABELS.fetch(region)),
                      choices.map(&:last) + [_INTL("Voltar")], choices.length)
    return false unless index.instance_of?(Integer) && (0...choices.length).cover?(index)
    chosen = choices[index].first
    return false unless checked_point(region) && roster(region)&.map(&:first) == choices.map(&:first)
    @lab_request = [region.dup.freeze, chosen].freeze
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
    end
  end

  def self.apply_fresh(region, starter)
    point = checked_point(region)
    choices = roster(region)
    valid = @lab_scope && point && choices && choices.any? { |id, _| id == starter } &&
      defined?(BlueRegions) && BlueRegions.respond_to?(:new_state) &&
      defined?($PokemonGlobal) && $PokemonGlobal && defined?($player) && $player &&
      defined?($game_player) && $game_player && defined?($data_system) && $data_system &&
      $player.respond_to?(:party) && $player.party.is_a?(Array) && !$player.party.frozen? && $player.party.empty? &&
      defined?(Pokemon) && defined?(pbAddToPartySilent) &&
      $game_player.respond_to?(:transparent=) && $game_player.respond_to?(:refresh_charset) &&
      $PokemonGlobal.respond_to?(:blue_regions=) &&
      [:start_map_id=, :start_x=, :start_y=].all? { |m| $data_system.respond_to?(m) }
    raise "MapID Lab: início não validado. Nenhuma aventura foi gravada." unless valid

    fresh = BlueRegions.new_state(region)
    raise "MapID Lab: estado inicial inválido." unless fresh.is_a?(Hash) &&
      fresh["current"] == region && fresh["initial"] == region && fresh["leagues"] == [] &&
      fresh["achievements"].is_a?(Hash) && fresh["achievements"].values.all? { |list| list == [] }
    # Preserve vanilla story-mode selection; do not run regional prologues,
    # clone arrival-party data, invent badges or mark the starter quest won.
    party = $player.party
    mon = Pokemon.new(starter, 5, $player)
    committed = false
    begin
      unless pbAddToPartySilent(mon) && $player.party.equal?(party) && party.length == 1 &&
             party.first.equal?(mon) && mon.species == starter && mon.level == 5
        raise "MapID Lab: não foi possível preparar o Pokémon inicial."
      end
      $game_player.transparent = false
      $game_player.refresh_charset
      $PokemonGlobal.blue_regions = fresh
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = point[0,3]
      committed = true
    ensure
      party.pop if !committed && party.length == 1 && party.first.equal?(mon)
    end
    true
  end

  module FreshStart
    def with_new_game
      BlueMapIDLabRegionalStart.around_fresh { super }
    end

    def select_and_prepare
      choice = BlueMapIDLabRegionalStart.consume_initial
      return super unless choice
      BlueMapIDLabRegionalStart.apply_fresh(*choice)
    end
  end
end
