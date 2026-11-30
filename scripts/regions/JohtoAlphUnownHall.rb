# Verified native Cave encounter on one author-owned map only.
module BlueJohtoAlphUnownHall
  DOOR = "JH_J19_ALPH_UNOWN_OPEN".freeze
  LANDING = [7, 10, 8].freeze
  SRC_LEVEL = 5
  SRC_PARAMETER = 15
  FORMS = (0..9).to_a.freeze

  module EncounterGate
    def encounter_possible_here?
      if BlueJohtoAlphUnownHall.room?
        return false unless BlueJohtoAlphUnownHall.encounter_zone?
      end
      super
    end

    def encounter_triggered?(kind, *args)
      if BlueJohtoAlphUnownHall.room?
        return false unless kind == :Cave && BlueJohtoAlphUnownHall.encounter_zone?
      end
      super
    end

    def have_double_wild_battle?
      return false if BlueJohtoAlphUnownHall.room?
      super
    end
  end

  module FormSelector
    def call(name, pkmn, *args)
      if name == "getFormOnCreation" && BlueJohtoAlphUnownHall.native_roll?(pkmn)
        return BlueJohtoAlphUnownHall.draw_letter
      end
      super
    end
  end

  module WildBoundary
    def start(*args, can_override: false)
      return super unless BlueJohtoAlphUnownHall.room?
      return false unless BlueJohtoAlphUnownHall.start_roll?(args)
      begin
        # No roamer, Safari or mod-supplied alternate opponent in this room.
        super(*args, can_override: false)
      ensure
        BlueJohtoAlphUnownHall.end_roll
      end
    end

    def start_core(*args)
      if BlueJohtoAlphUnownHall.room?
        return Battle::Outcome::UNDECIDED unless BlueJohtoAlphUnownHall.native_foes?(args)
      end
      super
    end
  end

  def self.mid?(value)
    value.is_a?(Integer) && (1..999).cover?(value) && !(600..699).cover?(value)
  end

  def self.native_api?
    return false unless defined?(PokemonEncounters) && defined?(WildBattle) && defined?(MultipleForms) &&
                        defined?(Battle::Outcome::UNDECIDED) && defined?(GameData::Encounter) &&
                        defined?(GameData::Species) && defined?(GameData::EncounterType) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        defined?(pbResolveBitmap)
    methods = [:encounter_possible_here?, :encounter_triggered?, :have_double_wild_battle?]
    methods.all? { |m| PokemonEncounters.instance_methods.include?(m) } &&
      WildBattle.respond_to?(:start) && WildBattle.respond_to?(:start_core) &&
      MultipleForms.respond_to?(:call) && GameData::Encounter.respond_to?(:register) &&
      GameData::Encounter.respond_to?(:get) && GameData::Encounter.respond_to?(:each) &&
      GameData::Encounter::DATA.is_a?(Hash) && !GameData::Encounter::DATA.frozen? &&
      GameData::EncounterType.respond_to?(:try_get) && GameData::EncounterType.try_get(:Cave)&.type == :cave
  end

  def self.forms_and_art?(glyphs)
    return false unless glyphs.is_a?(Array) && glyphs.size == FORMS.size &&
                        glyphs.all? { |row| row.is_a?(Array) && row.size == 6 && row.all? { |p|
      p.is_a?(String) && p.match?(/\AGraphics\/Pokemon\/(?:[A-Za-z0-9_ .()-]+\/)*[A-Za-z0-9_ .()-]+\z/)
    } }
    return false unless (0..5).all? { |col| glyphs.map { |row| row[col] }.uniq.size == FORMS.size }
    return false unless [:get_species_form, :front_sprite_filename, :back_sprite_filename, :icon_filename].all? { |m|
      GameData::Species.respond_to?(m)
    }
    FORMS.all? do |i|
      spec = GameData::Species.get_species_form(:UNOWN, i)
      next false unless spec && spec.species == :UNOWN && spec.form == i
      methods = [:front_sprite_filename, :back_sprite_filename, :icon_filename]
      files = [false, true].flat_map do |shiny|
        methods.map { |m| GameData::Species.public_send(m, :UNOWN, i, 0, shiny) }
      end
      files == glyphs[i] && files.all? { |p| pbResolveBitmap(p) }
    end
  rescue StandardError
    false
  end

  def self.register(chamber, mid, door, glyphs)
    return false unless defined?(BlueJohtoAlphKabuto) && mid?(chamber) && mid?(mid) && chamber != mid &&
                        door.is_a?(Integer) && door.positive? && defined?(pbRgssExists?) &&
                        [chamber, mid].all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) } &&
                        native_api? && forms_and_art?(glyphs)
    sheets = glyphs.map { |row| row.map { |path| path.dup.freeze }.freeze }.freeze
    plan = [chamber, mid, door, sheets].freeze
    return @binding == plan && native_record? if @binding
    occupied = false
    GameData::Encounter.each { |existing| occupied = true if existing.map == mid }
    return false if occupied
    key = format("%d_0", mid).to_sym
    native = nil
    attached = false
    begin
      # Native runtime data only; never writes encounters.dat or PBS.
      GameData::Encounter.register(id: key, map: mid, version: 0,
                                   step_chances: { :Cave => SRC_PARAMETER },
                                   types: { :Cave => [[100, :UNOWN, SRC_LEVEL, SRC_LEVEL]] })
      native = GameData::Encounter.get(mid, 0)
      return false unless owned_shape?(native, mid)
      PokemonEncounters.prepend(EncounterGate)
      MultipleForms.singleton_class.prepend(FormSelector)
      WildBattle.singleton_class.prepend(WildBoundary)
      EventHandlers.add(:on_leave_map, :blue_johto_alph_unown_retreat,
                        proc { |_id, _map| @arrival = nil if room? })
      @binding, @table = plan, native
      attached = true
    ensure
      if !attached && native && GameData::Encounter::DATA[key].equal?(native)
        GameData::Encounter::DATA.delete(key)
      end
    end
    attached
  rescue StandardError
    false
  end

  def self.owned_shape?(native, mid)
    native && native.map == mid && native.version == 0 &&
      native.step_chances == { :Cave => SRC_PARAMETER } &&
      native.types == { :Cave => [[100, :UNOWN, SRC_LEVEL, SRC_LEVEL]] }
  end

  def self.native_record?
    return false unless @binding
    override = $PokemonGlobal && $PokemonGlobal.respond_to?(:encounter_version) ? $PokemonGlobal.encounter_version : 0
    live = GameData::Encounter.get(@binding[1], override)
    @table.equal?(live) && owned_shape?(live, @binding[1])
  rescue StandardError
    false
  end

  def self.context
    return nil unless @binding && BlueJohtoAlphKabuto.kabuto_solved?
    data = BlueJohtoAlphKabuto.flags
    data if data.is_a?(Hash)
  end

  def self.room?
    !!(@binding && $game_map && $game_map.map_id == @binding[1])
  end

  def self.on_door?
    return false unless @binding && $game_map && $game_map.map_id == @binding[0] && $game_player &&
                        [$game_player.x, $game_player.y] == [7, 2]
    gate = $game_map.events[@binding[2]]
    gate && gate.respond_to?(:name) && gate.name == DOOR && [gate.x, gate.y] == [7, 2]
  end

  def self.enter
    entry = context
    return false unless entry && !@entering && on_door? && native_record? &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = [@binding[1], *LANDING]
    @entering = true
    entered = false
    begin
      pbFadeOutIn do
        next unless context.equal?(entry) && on_door? && native_record?
        BlueRegionTravel.move_to(goal)
        next unless context.equal?(entry) && room? && $game_player &&
                    [$game_player.x, $game_player.y, $game_player.direction] == LANDING
        @arrival = [entry, $player, $game_player]
        entered = true
      end
    ensure
      @entering = false
    end
    entered
  end

  def self.encounter_zone?
    return false unless room? && @arrival && $game_player && $player
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless native_record? && @arrival[0].equal?(context) &&
                        @arrival[1].equal?($player) && @arrival[2].equal?($game_player)
    (2..12).cover?($game_player.x) && (2..6).cover?($game_player.y) &&
      $PokemonGlobal && !$PokemonGlobal.surfing && !$PokemonGlobal.partner
  end

  def self.start_roll?(args)
    return false unless !@rolling && encounter_zone? && $game_temp && $game_temp.encounter_type == :Cave &&
                        args == [[:UNOWN, SRC_LEVEL]] && forms_and_art?(@binding[3])
    @rolling = true
  end

  def self.end_roll
    @rolling = false
  end

  def self.native_roll?(pkmn)
    @rolling && encounter_zone? && pkmn && pkmn.species == :UNOWN && pkmn.level == SRC_LEVEL
  end

  def self.draw_letter
    # Base HGSS encounter selector uniformly samples the unlocked list.
    # The alternate Unown radio bias and later puzzles are not wired here.
    FORMS[rand(FORMS.length)]
  end

  def self.native_foes?(args)
    return false unless @rolling && encounter_zone? && args.size == 1 && defined?(Pokemon)
    foe = args[0]
    foe.is_a?(Pokemon) && native_roll?(foe) && FORMS.include?(foe.form)
  end
end
