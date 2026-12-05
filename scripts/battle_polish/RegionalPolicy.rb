# Regional restrictions for the MAIN campaign. Legacy Decades/arena saves
# keep the native PC, badges and hidden move rules.
module BlueRegionalPolicy
  FIELD_MOVES = {
    :CUT=>"CUT", :FLASH=>"FLASH", :FLY=>"FLY", :STRENGTH=>"STRENGTH",
    :SURF=>"SURF", :ROCKSMASH=>"ROCK_SMASH", :WATERFALL=>"WATERFALL",
    :DIVE=>"DIVE", :ROCKCLIMB=>"ROCK_CLIMB", :DEFOG=>"DEFOG"
  }.freeze

  # HM identity follows the Kanto/FRLG story. Alternate IDs cover
  # Essentials bases that name the item by its move rather than by number.
  KANTO_HM_ITEMS = {
    :CUT=>[:HM01, :HMCUT],
    :FLY=>[:HM02, :HMFLY],
    :SURF=>[:HM03, :HMSURF],
    :STRENGTH=>[:HM04, :HMSTRENGTH],
    :FLASH=>[:HMFLASH, :HM05].freeze,
    :ROCKSMASH=>[:HM06, :HMROCKSMASH],
    :WATERFALL=>[:HM07, :HMWATERFALL]
  }.freeze

  def self.state
    # The separately built "Testar Kanto" has no blue-kanto-install.json:
    # its Kanto pilot.json is the installation marker instead. Never allow
    # that missing main-game marker to silently fall back to native HMs.
    pilot = File.file?("Kanto pilot.json")
    installed = defined?(BlueRegionTravel) && BlueRegionTravel.installed?
    return nil unless $PokemonGlobal && (pilot || (installed && BlueRegions.active?))
    stored = $PokemonGlobal.blue_regions
    return nil unless stored.is_a?(Hash) && stored["version"] == 1
    return nil unless BlueRegions.known?(stored["current"])
    return nil if pilot && stored["current"] != "KANTO"
    # A save that stayed in Decades should never be retroactively locked.
    if stored["current"] == "DECADES"
      history = stored["travel_history"]
      return nil unless history.is_a?(Array) && !history.empty?
    end
    BlueRegions.snapshot
  end

  def self.restricted?(pkmn)
    return false unless state
    BlueRegionTravel.restricted?(pkmn)
  end

  # The regional badge/event is checked FIRST. For the isolated Kanto
  # pilot, the tool is the actual HM item in the Bag, AND an able party
  # member whose species can learn the move. No move slot is required.
  def self.flash_hm?(item_id)
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(item_id)
    !!(item && item.is_HM? && item.move == :FLASH)
  end

  def self.hm_owned?(move)
    move_id = move.to_s.upcase.to_sym
    return false unless $bag && defined?(GameData::Item)
    # Support FRLG HM01...HM07 as well as the Decades/other-region HMs
    # using GameData's canonical Move metadata (Rock Climb, Defog, Dive).
    ids = KANTO_HM_ITEMS.fetch(move_id, [])
    return true if ids.any? { |item|
      identified = move_id == :FLASH ? flash_hm?(item) : GameData::Item.exists?(item)
      identified && $bag.has?(item)
    }
    return false unless GameData::Item.respond_to?(:each)
    # Use the block form: some Essentials registry iterators return nil
    # rather than an Enumerator when called without a block.
    GameData::Item.each do |item|
      return true if item.is_HM? && item.move == move_id && $bag.has?(item.id)
    end
    false
  end

  def self.eligible_pokemon?(pkmn, move)
    return false unless pkmn && $player && $player.party.any? { |member| member.equal?(pkmn) }
    return false if pkmn.egg? || pkmn.fainted?
    pkmn.respond_to?(:compatible_with_move?) && pkmn.compatible_with_move?(move.to_s.upcase.to_sym)
  end

  def self.compatible_pokemon(move)
    return nil unless $player
    $player.party.find { |pkmn| eligible_pokemon?(pkmn, move) }
  end

  def self.field_result(move, selected = nil)
    current = state
    return :native unless current
    move_id = move.to_s.upcase.to_sym
    action = FIELD_MOVES[move_id]
    return :native unless action
    if current["current"] == "HOENN" && move_id == :FLASH && defined?(BlueHoennPilot)
      return BlueHoennPilot.flash_field_result(selected)
    end
    if current["current"] == "HOENN" && defined?(BlueHoennPilot)
      return BlueHoennPilot.surf_field_result(selected) if move_id == :SURF
      return BlueHoennPilot.dive_field_result(selected) if move_id == :DIVE
      return BlueHoennPilot.waterfall_field_result(selected) if move_id == :WATERFALL
    end
    if current["current"] == "HOENN" && move_id == :FLY && defined?(BlueHoennPilot)
      return BlueHoennPilot.h11_fly_field_result(selected)
    end
    # Decades retains its own native badge/event checks; the only additional
    # restriction for a shared regional save is obtaining the HM HERE.
    # Untravelled legacy Decades saves still return :native from state=nil.
    if current["current"] == "DECADES"
      return hm_owned?(move_id) ? :native : :hm
    end
    # Every integrated region must obtain its own HM, regardless of whether
    # a party Pokémon already knows the move from a different region.
    if current["current"] != "KANTO"
      # Sinnoh must prove an HM pickup from THIS region before a Bag item
      # grants field access. Other regions retain their existing logic.
      local_proof = current["current"] == "SINNOH"
      prerequisite = BlueRegions.field_access(current, current["current"], action, local_proof)
      return prerequisite unless [:tool, :allowed].include?(prerequisite)
      return hm_owned?(move_id) ? :allowed : :hm
    end
    prerequisite = BlueRegions.field_access(current, "KANTO", action, false)
    return prerequisite unless prerequisite == :tool
    return :hm unless hm_owned?(move_id)
    return :pokemon unless selected ? eligible_pokemon?(selected, move_id) : !!compatible_pokemon(move_id)
    :allowed
  end

  def self.field_allowed?(move, showmsg = true, selected = nil)
    outcome = field_result(move, selected)
    return true if outcome == :native || outcome == :allowed
    if showmsg
      region = state["current"]
      label = BlueRegions.info(region)["name"]
      explanation = case outcome
      when :badge then _INTL("A insígnia necessária ainda não foi obtida em {1}.", label)
      when :event then _INTL("Conclua primeiro a missão de campo de {1}.", label)
      when :hm then _INTL("Obtenha o HM de {1} nesta região para usá-lo fora da batalha.", move.to_s.upcase)
      when :pokemon then _INTL("Você precisa de um Pokémon da equipe capaz de aprender {1}.", move.to_s.upcase)
      when :tool then _INTL("Falta a ferramenta ou habilidade para usar este movimento.")
      else _INTL("Este movimento de campo não está disponível em {1}.", label)
      end
      pbMessage(explanation)
    end
    false
  end

  # The native Essentials field script still searches for a Pokémon that
  # knows the move. Only while processing an already-authorized Kanto HM
  # interaction, let it find the compatible party member instead.
  def self.kanto_field_context?(move)
    @field_move == move.to_s.upcase.to_sym && field_result(move) == :allowed &&
      state && state["current"] == "KANTO"
  end

  def self.hoenn_field_context?(move)
    @field_move == move.to_s.upcase.to_sym && state&.fetch("current") == "HOENN"
  end

  def self.dive_position_allowed?(move, show_message)
    return true unless move.to_s.upcase.to_sym == :DIVE && state&.fetch("current") == "HOENN" &&
                       defined?(BlueHoennPilot)
    return true if BlueHoennPilot.dive_position_ready?
    pbMessage(_INTL("Aqui não há passagem entre a superfície e o fundo do mar.")) if show_message
    false
  end

  # Essentials' party menu enumerates equipped moves only. A separate
  # overworld command runs the same native animation/lighting callbacks
  # for an eligible teammate without modifying its move slots.
  def self.kanto_flash_menu_pokemon
    return nil unless state&.fetch("current") == "KANTO" &&
                      $game_map && $game_map.metadata&.dark_map &&
                      $PokemonGlobal && !$PokemonGlobal.flashUsed
    darkness = $game_temp && $game_temp.darkness_sprite
    return nil unless darkness && !darkness.disposed?
    return nil unless field_result(:FLASH) == :allowed
    compatible_pokemon(:FLASH)
  end

  def self.use_kanto_flash_from_menu(menu)
    pokemon = kanto_flash_menu_pokemon
    return false unless pokemon && pbCanUseHiddenMove?(pokemon, :FLASH) &&
                        pbConfirmUseHiddenMove(pokemon, :FLASH)
    # In the bundled Voltseon menu, a true return makes its own loop dispose
    # the scene. Hide it during the animation, but never dispose it twice.
    if menu.respond_to?(:pbHideMenu) && menu.respond_to?(:pbShowMenu)
      menu.pbHideMenu
      return true if pbUseHiddenMove(pokemon, :FLASH)
      menu.pbShowMenu
      return false
    end
    menu.pbEndScene
    pbUseHiddenMove(pokemon, :FLASH)
    true
  end

  module FlashMenuIcon
    def from_current_menu_theme(data, default = nil)
      # Voltseon resolves one bitmap per pause entry, including custom ones.
      # Reuse its already installed Bag icon (with the current theme).
      return super("menu_bag") if data == "menu_blue_kanto_flash"
      super
    end
  end

  def self.with_field(move)
    old = @field_move
    @field_move = move.to_s.upcase.to_sym
    yield
  ensure
    @field_move = old
  end

  def self.local_field_override?
    return false unless @field_move
    outcome = field_result(@field_move)
    outcome == :allowed
  end

  def self.store_special(pkmn, see_form = true, showmsg = false)
    return false unless $PokemonStorage && $player && !($PokemonStorage.full?)
    # All conditions are checked BEFORE registering ownership or altering PC.
    pkmn.record_first_moves
    box = $PokemonStorage.pbStoreCaught(pkmn)
    return false unless box.is_a?(Integer) && box >= 0
    $player.pokedex.set_seen(pkmn.species)
    $player.pokedex.set_owned(pkmn.species)
    $player.pokedex.register(pkmn) if see_form
    if showmsg
      pbMessage(_INTL("{1} foi enviado ao PC até completar as oito conquistas locais.", pkmn.name))
    end
    true
  end

  def self.auto_deposit
    current = state
    return false unless current && $player && $PokemonStorage
    # state already verified the installation and active mode for a
    # normal regional save. A standalone Kanto pilot did not pass that
    # gate, so retain its existing no-auto-deposit behavior.
    return true unless BlueRegions.active?
    if File.file?("Kanto pilot.json")
      return true unless defined?(BlueRegionTravel) && BlueRegionTravel.installed?
    end
    forbidden = $player.party.select { |pkmn| BlueRegionTravel.restricted_in_snapshot?(pkmn, current) }
    return true if forbidden.empty?
    survivors = $player.party.reject { |pkmn| forbidden.any? { |s| s.equal?(pkmn) } }
    return false unless survivors.any? { |pkmn| !pkmn.egg? && !pkmn.fainted? }
    slots = BlueRegionTravel.free_storage_slots(forbidden.length)
    return false unless slots.length == forbidden.length
    original_party = $player.party.dup
    original_slots = slots.map { |box,slot| [box,slot,$PokemonStorage[box,slot]] }
    begin
      forbidden.each_with_index do |pkmn,i|
        box, slot = slots[i]
        raise "Box position occupied" unless $PokemonStorage[box,slot].nil?
        $PokemonStorage[box,slot] = pkmn
        idx = $player.party.index { |item| item.equal?(pkmn) }
        raise "Missing Pokémon in party" unless idx
        $player.party.delete_at(idx)
      end
      true
    rescue StandardError
      original_slots.each { |box,slot,previous| $PokemonStorage[box,slot] = previous }
      $player.party.replace(original_party)
      false
    end
  end

  # v21.1: both party-screen HM commands and map interactions call these.
  module HiddenMoves
    def triggerCanUseMove(move, pkmn, showmsg)
      return false unless BlueRegionalPolicy.field_allowed?(move, showmsg, pkmn)
      return false unless BlueRegionalPolicy.dive_position_allowed?(move, showmsg)
      BlueRegionalPolicy.with_field(move) { super }
    end
    def triggerUseMove(move, pkmn)
      return false unless BlueRegionalPolicy.field_allowed?(move, true, pkmn)
      return false unless BlueRegionalPolicy.dive_position_allowed?(move, true)
      BlueRegionalPolicy.with_field(move) { super }
    end
  end

  module PartyHMSelection
    def get_pokemon_with_move(move)
      if BlueRegionalPolicy.hoenn_field_context?(move) && defined?(BlueHoennPilot)
        return BlueHoennPilot.surf_pokemon if move == :SURF
        return BlueHoennPilot.dive_pokemon if move == :DIVE
        return BlueHoennPilot.waterfall_pokemon if move == :WATERFALL
      end
      if BlueRegionalPolicy.kanto_field_context?(move)
        candidate = BlueRegionalPolicy.compatible_pokemon(move)
        return candidate if candidate
      end
      super
    end
  end

  module BadgeRequirement
    def pbCheckHiddenMoveBadge(badge = -1, showmsg = true)
      return true if BlueRegionalPolicy.local_field_override?
      super
    end
  end

  module FieldInteractions
    def pbCanFly?(pokemon = nil, show_messages = false)
      if BlueRegionalPolicy.state&.fetch("current") == "HOENN"
        return false unless BlueRegionalPolicy.field_allowed?(:FLY, show_messages, pokemon)
        return BlueRegionalPolicy.with_field(:FLY) { super }
      end
      super
    end

    def pbFlyToNewLocation(pokemon = nil, move = :FLY)
      if BlueRegionalPolicy.state&.fetch("current") == "HOENN"
        unless pbCanFly?(pokemon, true) && BlueHoennPilot.h11_fly_destinations.include?($game_temp.fly_destination)
          $game_temp.fly_destination = nil
          yield if block_given?
          return false
        end
      end
      super
    end

    def pbSurfacing(*args, &block)
      return super unless BlueRegionalPolicy.state&.fetch("current") == "HOENN" && defined?(BlueHoennPilot)
      return false unless BlueRegionalPolicy.field_allowed?(:DIVE) &&
                          BlueRegionalPolicy.dive_position_allowed?(:DIVE, true)
      BlueRegionalPolicy.with_field(:DIVE) { super }
    end

    [:pbCut, :pbFlash, :pbSurf, :pbFly, :pbStrength, :pbRockSmash,
     :pbWaterfall, :pbDive, :pbRockClimb, :pbDefog].each do |method|
      define_method(method) do |*args, &block|
        move = method.to_s.sub(/^pb/, "").upcase.to_sym
        return false unless BlueRegionalPolicy.field_allowed?(move)
        return false unless BlueRegionalPolicy.dive_position_allowed?(move, true)
        if move == :WATERFALL && BlueRegionalPolicy.state&.fetch("current") == "HOENN"
          pokemon = BlueHoennPilot.waterfall_pokemon
          return false unless HiddenMoveHandlers.triggerCanUseMove(:WATERFALL, pokemon, true)
          return false unless pbConfirmMessage(_INTL("Quer subir a cachoeira?"))
          return HiddenMoveHandlers.triggerUseMove(:WATERFALL, pokemon)
        end
        BlueRegionalPolicy.with_field(move) { super(*args, &block) }
      end
    end
  end

  # Direct field-effect entry points must not bypass the permission
  # check (for example a map event calling pbStartSurfing or a boulder event).
  module DirectFieldEffects
    def pbStartSurfing(*args, &block)
      return false unless BlueRegionalPolicy.field_allowed?(:SURF)
      BlueRegionalPolicy.with_field(:SURF) { super }
    end

    def pbPushThisBoulder(*args, &block)
      return false unless BlueRegionalPolicy.field_allowed?(:STRENGTH)
      BlueRegionalPolicy.with_field(:STRENGTH) { super }
    end
  end

  module StorageGuard
    def pbCopy(boxDst, indexDst, boxSrc, indexSrc)
      return false if boxDst == -1 &&
                      BlueRegionalPolicy.restricted?(self[boxSrc, indexSrc])
      super
    end
    def pbMoveCaughtToParty(pkmn)
      return false if BlueRegionalPolicy.restricted?(pkmn)
      super
    end
    def []=(box, slot, pkmn)
      return false if box == -1 && BlueRegionalPolicy.restricted?(pkmn)
      super
    end
  end

  module GiftGuard
    def pbAddPokemonSilent(pkmn, level = 1, see_form = true)
      return super unless pkmn && BlueRegionalPolicy.state
      pokemon = pkmn.is_a?(Pokemon) ? pkmn : Pokemon.new(pkmn, level)
      return super unless BlueRegionalPolicy.restricted?(pokemon)
      BlueRegionalPolicy.store_special(pokemon, see_form)
    end
    def pbAddPokemon(pkmn, level = 1, see_form = true)
      return super unless pkmn && BlueRegionalPolicy.state
      pokemon = pkmn.is_a?(Pokemon) ? pkmn : Pokemon.new(pkmn, level)
      return super unless BlueRegionalPolicy.restricted?(pokemon)
      BlueRegionalPolicy.store_special(pokemon, see_form, true)
    end
    def pbAddToParty(pkmn, level = 1, see_form = true)
      return super unless pkmn && BlueRegionalPolicy.state
      pokemon = pkmn.is_a?(Pokemon) ? pkmn : Pokemon.new(pkmn, level)
      return super unless BlueRegionalPolicy.restricted?(pokemon)
      BlueRegionalPolicy.store_special(pokemon, see_form, true)
    end
    def pbAddToPartySilent(pkmn, level = nil, see_form = true)
      return super unless pkmn && BlueRegionalPolicy.state
      pokemon = pkmn.is_a?(Pokemon) ? pkmn : Pokemon.new(pkmn, level || 1)
      return super unless BlueRegionalPolicy.restricted?(pokemon)
      BlueRegionalPolicy.store_special(pokemon, see_form)
    end
  end

  module CaughtPokemon
    def pbStorePokemon(pkmn)
      if BlueRegionalPolicy.restricted?(pkmn) && !$PokemonStorage.full?
        pkmn.record_first_moves
        box = $PokemonStorage.pbStoreCaught(pkmn)
        if box && box >= 0
          pbDisplayPaused(_INTL("{1} foi enviado à Box {2}; exige oito conquistas locais.", pkmn.name, box + 1))
          return
        end
      end
      # When every box is full, never silently delete a caught Pokémon.
      # The existing capture flow is retained until the player frees space.
      super
    end
  end

  def self.install
    return if @installed
    HiddenMoveHandlers.singleton_class.prepend(HiddenMoves)
    Object.prepend(BadgeRequirement)
    Object.prepend(FieldInteractions)
    Object.prepend(DirectFieldEffects)
    Trainer.prepend(PartyHMSelection) if defined?(Trainer)
    Object.prepend(GiftGuard)
    PokemonStorage.prepend(StorageGuard)
    Battle::CatchAndStoreMixin.prepend(CaughtPokemon)
    EventHandlers.add(:on_enter_map, :blue_region_auto_deposit,
                      proc { |*args| BlueRegionalPolicy.auto_deposit })
    if defined?(PokemonSystem) && PokemonSystem.method_defined?(:from_current_menu_theme)
      PokemonSystem.prepend(FlashMenuIcon)
    end
    if defined?(MenuHandlers)
      MenuHandlers.add(:pause_menu, :blue_kanto_flash, {
        "name" => _INTL("Usar Flash"),
        "order" => 32,
        "condition" => proc { !!BlueRegionalPolicy.kanto_flash_menu_pokemon },
        "effect" => proc { |menu| BlueRegionalPolicy.use_kanto_flash_from_menu(menu) }
      })
    end
    @installed = true
  end
end
