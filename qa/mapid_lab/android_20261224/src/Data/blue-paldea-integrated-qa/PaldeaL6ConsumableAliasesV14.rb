# frozen_string_literal: true

# Regional item records for the reviewed QA build. Loading this file is inert.
module PaldeaL6ConsumableAliasesV14
  ROOT = "/storage/emulated/0/Download/BlueMapID-Paldea-OFFLINE-QA-westroad00a1"
  FILES = {
    "Data/QA02Scripts.rxdata" => "5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",
    "Data/PluginScripts.rxdata" => "f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d",
    "Data/items.dat" => "abfc97dafad3dce891dfaffebc4b0304700b58b10dfde688b15174af4357daf7"
  }.freeze
  GAME_INI_PIN = "65b3ee32b3810d0c1138ffa3638b4d0cd0926947b9162bfabd913807f56cfa95"
  PPUP_ICON_PATH = "Graphics/Items/PPUP.png"
  PPUP_ICON_PIN = "14ee892e2ad3ffc686f238523198ea9c4ba750b4e05692eaadeb79e526457aa9"
  VITAMINS = {
    HPUP: :HP, PROTEIN: :ATTACK, IRON: :DEFENSE,
    CALCIUM: :SPECIAL_ATTACK, ZINC: :SPECIAL_DEFENSE, CARBOS: :SPEED
  }.freeze
  MINTS = {
    ADAMANTMINT: :ADAMANT, BOLDMINT: :BOLD, BRAVEMINT: :BRAVE, CALMMINT: :CALM,
    CAREFULMINT: :CAREFUL, GENTLEMINT: :GENTLE, HASTYMINT: :HASTY, IMPISHMINT: :IMPISH,
    JOLLYMINT: :JOLLY, LAXMINT: :LAX, LONELYMINT: :LONELY, MODESTMINT: :MODEST,
    NAIVEMINT: :NAIVE, QUIETMINT: :QUIET, RASHMINT: :RASH, RELAXEDMINT: :RELAXED,
    SASSYMINT: :SASSY, SERIOUSMINT: :SERIOUS, TIMIDMINT: :TIMID
  }.freeze
  EXTRA_ICON_PINS={
    RARECANDY: ["d4db44d0bacf8b64db6d65a07317be9e22df65dad57d4b14482c34ea71042f5a",48].freeze,
    FULLRESTORE: ["322f8f45ea29afb83fcceaf7ec3d62c77aa5c4c83658764acab805d93268a9f3",48].freeze,
    POKEDOLL: ["6f25ed8a63fd7b6b9251ccc79d0f6707dae1bebd42e90a99634eb3d4eb5a166d",48].freeze,
    HPUP: ["753926391b63a7dd7e91c39fa6034ea71cbdf18bbbc19cd777be150b429887ee",48].freeze,
    PROTEIN: ["66c23dfcf49978cccce32efdcb95528be026651de9bb55f39640e93a41b9d78b",48].freeze,
    IRON: ["5cbdd0551586656cf760c8173622e82b7b80765da8e033d9da8e95713a0047ce",48].freeze,
    CALCIUM: ["4fc30075de8ba658beff5d9194ca8aad23edf16f1cf0fce628792edbc5954f84",48].freeze,
    ZINC: ["7985984394772f8ba1e90cbcd4d02812d4c672dfdb6be80741f77d7392219383",48].freeze,
    CARBOS: ["8f8383a1754b637f9903ec36ccc5be74175b21a6217a0e4db47e87c29af3f4ad",48].freeze,
    ADAMANTMINT: ["07fbcd73c7097ee9472bb514c0f758deef33eaa623fc3caf48e730c114690a2d",52].freeze,
    BOLDMINT: ["0492464101c7a68be2e8ac02d27460da7b4a891dff2c79d3fbf38ac4b88b9c51",52].freeze,
    BRAVEMINT: ["64eda9c6d795c75d3ef42189bf7b8f96ec0774b4097de1722b62de8bd44ce4c7",52].freeze,
    CALMMINT: ["473190ce65eded76c28d06a53ddb11d4eee566b83a4ba63e7d4761bb90655624",52].freeze,
    CAREFULMINT: ["d25c32339ca841cbe83f6f50b3704d8b3da80f727fa2b63a5cdadd0d3e8282b6",52].freeze,
    GENTLEMINT: ["47dfe518f296d4bd7a5f91deef1ddc301162da0a1ae4e839273ae4e99a5c4a54",52].freeze,
    HASTYMINT: ["0530886a3044aeaa61321c72519ab1027874cc58ad5e7309e214c6c2ca518c67",52].freeze,
    IMPISHMINT: ["aee7e0dc18429c84313009760dba50bb6d4634ea052846d320b87b44c871f9f0",52].freeze,
    JOLLYMINT: ["81e79204d2bfe4deaa91dbe5e16dde9cdc4b0d8cc2df1496734377564cfd47cd",52].freeze,
    LAXMINT: ["31877ac78b81316234cc55523fc154cd9bcca6ba8aef5410c20e60809b30a81b",52].freeze,
    LONELYMINT: ["0c699d65f5d1bf3c866791c1bd08c5034abd175bcc8c413d4f6c01668668b508",52].freeze,
    MODESTMINT: ["0544d43a9e7a953c39560bdb2e1a3e733e0c7e429822914017161e62193fbc39",52].freeze,
    NAIVEMINT: ["804cf2ebe4989f2798e311ec352c20c3ba753ba8c1e084f0c3431367a07c43a6",52].freeze,
    QUIETMINT: ["cbcbd13db4ad44e85feb5387ab55073881cd28e9fbe261c5f5f8bf8794509719",52].freeze,
    RASHMINT: ["19d4477cd4929df362aea81272da617a8f750b99ec8ed794d2fdb64cfbf61485",52].freeze,
    RELAXEDMINT: ["9e8070ef2ed3bc3acc622ac8270da9fc750e59c1d5831af9f7c25b731f2b256c",52].freeze,
    SASSYMINT: ["3513201a36898bd9fbebea5fd1f7719f34e1e18e5c0cdc157e0fb3321accaca4",52].freeze,
    SERIOUSMINT: ["c1df6d2913961ceb9209a910ff0f872236d399836ff887cc6f564e49e5aed6c3",52].freeze,
    TIMIDMINT: ["425e1593b95f34ed0d38180a31a4dc611fc486b5a7e7d7ebff9562acad6f963e",52].freeze,
  }.freeze
  NATURE_EFFECTS={
    ADAMANT: [[:ATTACK,10].freeze,[:SPECIAL_ATTACK,-10].freeze].freeze,
    BOLD: [[:DEFENSE,10].freeze,[:ATTACK,-10].freeze].freeze,
    BRAVE: [[:ATTACK,10].freeze,[:SPEED,-10].freeze].freeze,
    CALM: [[:SPECIAL_DEFENSE,10].freeze,[:ATTACK,-10].freeze].freeze,
    CAREFUL: [[:SPECIAL_DEFENSE,10].freeze,[:SPECIAL_ATTACK,-10].freeze].freeze,
    GENTLE: [[:SPECIAL_DEFENSE,10].freeze,[:DEFENSE,-10].freeze].freeze,
    HASTY: [[:SPEED,10].freeze,[:DEFENSE,-10].freeze].freeze,
    IMPISH: [[:DEFENSE,10].freeze,[:SPECIAL_ATTACK,-10].freeze].freeze,
    JOLLY: [[:SPEED,10].freeze,[:SPECIAL_ATTACK,-10].freeze].freeze,
    LAX: [[:DEFENSE,10].freeze,[:SPECIAL_DEFENSE,-10].freeze].freeze,
    LONELY: [[:ATTACK,10].freeze,[:DEFENSE,-10].freeze].freeze,
    MODEST: [[:SPECIAL_ATTACK,10].freeze,[:ATTACK,-10].freeze].freeze,
    NAIVE: [[:SPEED,10].freeze,[:SPECIAL_DEFENSE,-10].freeze].freeze,
    QUIET: [[:SPECIAL_ATTACK,10].freeze,[:SPEED,-10].freeze].freeze,
    RASH: [[:SPECIAL_ATTACK,10].freeze,[:SPECIAL_DEFENSE,-10].freeze].freeze,
    RELAXED: [[:DEFENSE,10].freeze,[:SPEED,-10].freeze].freeze,
    SASSY: [[:SPECIAL_DEFENSE,10].freeze,[:SPEED,-10].freeze].freeze,
    SERIOUS: [].freeze,
    TIMID: [[:SPEED,10].freeze,[:ATTACK,-10].freeze].freeze,
  }.freeze
  ORIGINALS = (%i[RARECANDY FULLRESTORE POKEDOLL PPUP] + VITAMINS.keys + MINTS.keys).freeze
  IDS = ORIGINALS.to_h { |id| [id, :"PALDEA_L6_#{id}"] }.freeze
  INVERSE = IDS.invert.freeze
  IDS_BY_TEXT = INVERSE.keys.to_h { |id| [id.to_s, id] }.freeze
  TABLES = %i[UseText UseFromBag ConfirmUseInField UseInField UseOnPokemon UseOnPokemonMaximum
              CanUseInBattle UseInBattle BattleUseOnBattler BattleUseOnPokemon].freeze

  def self.symbol_for(original)
    IDS[original]
  end

  def self.alias_id(item)
    key = item.respond_to?(:id) ? item.id : item
    return key if INVERSE.key?(key)
    IDS_BY_TEXT[key] if key.is_a?(String)
  end

  def self.ready?(item)
    key = alias_id(item)
    !!(key && @registered && GameData::Item::DATA.equal?(@database) &&
      @registered[key] && @database[key].equal?(@registered[key]))
  end

  def self.pocket(original)
    return 4 if original == :RARECANDY
    return 2 if MINTS.key?(original)

    7
  end

  def self.original_item?(original, item)
    item && item.id == original && !item.is_machine? &&
      item.flags.any? { |flag| flag.to_s.casecmp?("KeyItem") } &&
      item.instance_variable_get(:@consumable) == false
  end

  def self.record(original, donor)
    return unless IDS.key?(original) && original_item?(original, donor)

    name = original == :PPUP ? "PP Up" : donor.instance_variable_get(:@real_name).to_s
    plural = original == :PPUP ? "PP Ups" : donor.instance_variable_get(:@real_name_plural).to_s
    plural = name if plural.empty?
    description = case original
                  when :PPUP then "Raises the maximum PP of one move by one step, up to three steps."
                  when :FULLRESTORE then "Restores HP and cures status problems without restoring PP."
                  when :POKEDOLL then "Lets you flee from a wild battle when escape is allowed."
                  else
                    VITAMINS.key?(original) ? "Raises one stat by up to 10 EVs, within the game's limits." :
                      donor.instance_variable_get(:@real_description).to_s.dup
                  end
    return if name.empty?

    {
      id: IDS.fetch(original), real_name: "#{name} (Paldea)", real_name_plural: "#{plural} (Paldea)",
      pocket: pocket(original), price: 0, sell_price: 0, bp_price: 0,
      field_use: original == :POKEDOLL ? 0 : 1,
      battle_use: original == :FULLRESTORE ? 1 : (original == :POKEDOLL ? 5 : 0),
      flags: donor.flags.reject { |flag| flag.to_s.casecmp?("KeyItem") }.map(&:dup),
      consumable: true, show_quantity: true, move: nil, real_description: description
    }
  end

  def self.full_restore(pokemon, quantity, scene)
    return false unless quantity == 1 && pokemon && !pokemon.egg? && pokemon.able?

    heal_hp = pokemon.hp < pokemon.totalhp
    heal_status = pokemon.status != :NONE
    return false unless heal_hp || heal_status

    pokemon.heal_HP if heal_hp
    pokemon.heal_status if heal_status
    scene.pbRefresh
    true
  end

  def self.pp_up(pokemon, quantity, scene)
    return false unless quantity == 1 && pokemon && !pokemon.egg?

    choice = scene.pbChooseMove(pokemon, _INTL("Boost PP of which move?"))
    return false unless choice.is_a?(Integer) && choice.between?(0, pokemon.moves.length - 1)

    move = pokemon.moves[choice]
    return false unless move && move.ppup.between?(0, 2)

    data = GameData::Move.try_get(move.id)
    return false unless data && data.total_pp > 1 && !%i[SKETCH REVIVALBLESSING].include?(move.id)

    before = move.ppup
    prior_total = move.total_pp
    expected_total = data.total_pp + (data.total_pp * (before+1) / 5)
    move.ppup = before + 1
    unless move.ppup == before + 1 && move.total_pp == expected_total
      move.ppup = before
      return false
    end

    scene.pbDisplay(_INTL("{1}'s maximum PP increased.", move.name))
    true
  end

  def self.vitamin(stat, pokemon, quantity, scene)
    return false unless quantity == 1 && pokemon && !pokemon.egg? && vitamin_limits?
    pbUseEVRaisingItem(stat, 10, 1, pokemon, "vitamin", scene, Settings::NO_VITAMIN_EV_CAP)
  end

  def self.vitamin_limits?
    Settings::NO_VITAMIN_EV_CAP.equal?(true) &&
      Pokemon::EV_STAT_LIMIT==252 && Pokemon::EV_LIMIT==510
  rescue NameError
    false
  end

  def self.rare_candy(native, pokemon, quantity, scene)
    return false unless quantity == 1 && pokemon && !pokemon.egg?

    level = pokemon.level
    species = pokemon.species
    form = pokemon.form
    return false unless native.call(:RARECANDY, 1, pokemon, scene)

    if level < GameData::GrowthRate.max_level
      pokemon.level == level + 1
    else
      pokemon.species != species || pokemon.form != form
    end
  end

  def self.nature_valid?(original)
    wanted=MINTS.fetch(original)
    row=GameData::Nature.try_get(wanted)
    row && row.id==wanted && row.stat_changes==NATURE_EFFECTS.fetch(wanted)
  end

  def self.mint(native, original, pokemon, quantity, scene)
    return false unless quantity == 1 && pokemon && !pokemon.egg? && nature_valid?(original)
    wanted=MINTS.fetch(original)
    before=pokemon.nature_for_stats
    # Serious is neutral; another neutral nature has the same stat modifier.
    return false unless before && before.respond_to?(:stat_changes)
    return false if before.stat_changes==NATURE_EFFECTS.fetch(wanted)
    born=pokemon.nature.id
    native.call(original, 1, pokemon, scene) &&
      pokemon.nature.id==born && pokemon.nature_for_stats.id==wanted &&
      pokemon.nature_for_stats.stat_changes==NATURE_EFFECTS.fetch(wanted)
  end

  def self.battle_handler(native, original)
    proc { |_item, *args| native.call(original, *args) }
  end

  def self.raw_registry(table)
    values = table.instance_variable_get(:@hash)
    values if values.is_a?(Hash)
  end

  def self.origin_is?(callable, section, first_line)
    origin, line = callable.source_location
    return false unless line == first_line && origin && !origin.empty?

    names = {
      152 => "Battle_ActionUseItem", 263 => "Item_Utilities",
      264 => "Item_Effects", 265 => "Item_BattleEffects"
    }
    name = Regexp.escape(names.fetch(section))
    origin.match?(/#{name}(?:\.rb)?(?:\z|[ :])|(?:Section\s*|\[|\{)#{section}(?:\]|\})?(?:\z|[ :])|\A#{section}\z/i)
  end

  def self.native_handler(table, original, section, first_line, arity)
    callback = raw_registry(table)&.[](original)
    return unless callback.is_a?(Proc) && callback.arity == arity
    return unless origin_is?(callback, section, first_line)

    callback
  end

  # Source names and lines come from the QA02 Marshal sections in FILES.
  PARTY_LINES = {
    LONELYMINT: 870, ADAMANTMINT: 874, BRAVEMINT: 882, BOLDMINT: 886,
    IMPISHMINT: 890, LAXMINT: 894, RELAXEDMINT: 898, MODESTMINT: 902,
    RASHMINT: 910, QUIETMINT: 914, CALMMINT: 918, GENTLEMINT: 922,
    CAREFULMINT: 926, SASSYMINT: 930, TIMIDMINT: 934, HASTYMINT: 938,
    JOLLYMINT: 942, NAIVEMINT: 946, SERIOUSMINT: 950, RARECANDY: 958
  }.freeze
  BATTLE_LINES = {
    [:CanUseInBattle, :POKEDOLL] => [12, 8].freeze,
    [:CanUseInBattle, :FULLRESTORE] => [135, 8].freeze,
    [:UseInBattle, :POKEDOLL] => [308, 3].freeze,
    [:BattleUseOnPokemon, :FULLRESTORE] => [441, 5].freeze
  }.freeze

  def self.reused(table, original)
    registry = ItemHandlers.const_get(table, false)
    if table == :UseOnPokemon
      line = PARTY_LINES[original]
      return native_handler(registry, original, 264, line, 4) if line
    else
      proof = BATTLE_LINES[[table, original]]
      return native_handler(registry, original, 265, *proof) if proof
    end
  end

  def self.battle_dispatch?
    origin_is?(Battle.instance_method(:pbConsumeItemInBag), 152, 49) &&
      origin_is?(Battle.instance_method(:pbReturnUnusedItemToBag), 152, 62)
  rescue NameError
    false
  end

  def self.party_helper?(name, line)
    origin_is?(Object.instance_method(name), 263, line)
  rescue NameError
    false
  end

  def self.plan(original)
    case original
    when :RARECANDY
      effect = reused(:UseOnPokemon, original)
      { UseOnPokemon: proc { |_item, qty, pokemon, scene| rare_candy(effect, pokemon, qty, scene) } } if effect && party_helper?(:pbChangeLevel,132)
    when :FULLRESTORE
      return unless battle_dispatch?

      can_use = reused(:CanUseInBattle, original)
      battle = reused(:BattleUseOnPokemon, original)
      return unless can_use && battle

      {
        UseOnPokemon: proc { |_item, qty, pokemon, scene| full_restore(pokemon, qty, scene) },
        CanUseInBattle: battle_handler(can_use, original),
        BattleUseOnPokemon: battle_handler(battle, original)
      }
    when :POKEDOLL
      return unless battle_dispatch?

      can_use = reused(:CanUseInBattle, original)
      battle = reused(:UseInBattle, original)
      return unless can_use && battle

      {
        CanUseInBattle: battle_handler(can_use, original),
        UseInBattle: proc do |_item, battler, live_battle|
          next false unless can_use.call(original, nil, battler, nil, true, live_battle, nil, false)

          battle.call(original, battler, live_battle)
        end
      }
    when :PPUP
      { UseOnPokemon: proc { |_item, qty, pokemon, scene| pp_up(pokemon, qty, scene) } }
    else
      if VITAMINS.key?(original)
        return unless vitamin_limits? && party_helper?(:pbUseEVRaisingItem, 457) &&
          party_helper?(:pbRaiseEffortValues,433)

        stat = VITAMINS.fetch(original)
        { UseOnPokemon: proc { |_item, qty, pokemon, scene| vitamin(stat, pokemon, qty, scene) } }
      elsif MINTS.key?(original)
        return unless party_helper?(:pbNatureChangingMint, 521) && nature_valid?(original)

        effect = reused(:UseOnPokemon, original)
        { UseOnPokemon: proc { |_item, qty, pokemon, scene| mint(effect, original, pokemon, qty, scene) } } if effect
      end
    end
  end

  module ExistingIcons
    def icon_filename(item)
      aliases = PaldeaL6ConsumableAliasesV14
      id = aliases.alias_id(item)
      return super unless id && aliases.ready?(id)

      super(PaldeaL6ConsumableAliasesV14::INVERSE.fetch(id))
    end
  end

  module CampaignShop
    def sellable_item?(item)
      return false if PaldeaL6ConsumableAliasesV14.alias_id(item)

      super
    end

    def purchase(id, quantity)
      return :unavailable if PaldeaL6ConsumableAliasesV14.alias_id(id)

      super
    end
  end

  module NativeMartStock
    def initialize(scene, stock)
      allowed = stock.reject { |item| PaldeaL6ConsumableAliasesV14.alias_id(item) }
      super(scene, allowed)
    end
  end

  module NativeMartSale
    def canSell?(item)
      return false if PaldeaL6ConsumableAliasesV14.alias_id(item)

      super
    end

    def getPrice(item, selling = false)
      return 0 if selling && PaldeaL6ConsumableAliasesV14.alias_id(item)

      super
    end
  end

  def self.ppup_icon_verified?(crypto)
    PaldeaAndroidDisposableProfile.verify!(PPUP_ICON_PATH, PPUP_ICON_PIN, crypto, 1_000_000)
    true
  rescue StandardError, ScriptError
    false
  end

  def self.extra_icon_verified?(original,crypto)
    pin,size=EXTRA_ICON_PINS.fetch(original)
    path="Graphics/Items/#{original}.png"
    raw=PaldeaAndroidDisposableProfile.verify!(path,pin,crypto,1_000_000)
    raw.is_a?(String) && raw.bytesize>=33 &&
      raw.byteslice(0,8)=="\x89PNG\r\n\x1a\n".b &&
      raw.byteslice(12,4)=="IHDR" && raw.byteslice(16,8).unpack("NN")==[size,size]
  rescue StandardError,ScriptError
    false
  end

  def self.safe_owner?
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      File.realpath(".") == ROOT && defined?(PaldeaAndroidDisposableProfile) &&
      defined?(BlueMapIDKalosStartSeal) && defined?(GameData::Item::DATA) &&
      defined?(ItemHandlers) && defined?(PokemonBag) && defined?(Battle)

    crypto = BlueMapIDKalosStartSeal.crypto
    ini = File.binread("Game.ini")
    return false unless ini.bytesize < 1024 && crypto.sha256(ini) == GAME_INI_PIN &&
      ini.tr("\\", "/").match?(/^Scripts\s*=\s*Data\/QA02Scripts\.rxdata\s*$/i)

    FILES.each do |path, hash|
      PaldeaAndroidDisposableProfile.verify!(path, hash, crypto, 16_000_000)
    end
    data_ready? ? crypto : false
  rescue StandardError, ScriptError
    false
  end

  def self.data_ready?
    names = PokemonBag.pocket_names
    PokemonBag.pocket_count >= 7 &&
      names.values_at(1, 3, 6) == [_INTL("Natures"), _INTL("Levels"), _INTL("Battle Items")] &&
      GameData::Item::DATA.is_a?(Hash) && !GameData::Item::DATA.empty? &&
      defined?(BlueCampaign) && BlueCampaign.respond_to?(:sellable_item?) &&
      BlueCampaign.respond_to?(:purchase) && defined?(PokemonMartAdapter) &&
      defined?(PokemonMartScreen) && PokemonMartAdapter.instance_methods.include?(:canSell?)
  end

  def self.register_one(db, registries, attrs, handlers)
    id = attrs.fetch(:id)
    return unless !db.key?(id) && registries.values.none? { |registry| raw_registry(registry).key?(id) }

    attempted = []
    committed = false
    row = nil
    begin
      GameData::Item.register(attrs)
      row = GameData::Item.try_get(id)
      return unless row && row.id == id && !row.is_key_item? && !row.is_important? &&
        row.consumed_after_use? && row.pocket == attrs[:pocket] &&
        row.field_use == attrs[:field_use] && row.battle_use == attrs[:battle_use]

      handlers.each do |table, callback|
        attempted << table
        registries.fetch(table).add(id, callback)
        return unless raw_registry(registries.fetch(table))[id].equal?(callback)
      end
      return if registries.fetch(:UseOnPokemonMaximum)[id]
      return unless (registries.keys - handlers.keys).all? { |table| registries.fetch(table)[id].nil? }

      committed = true
      row
    ensure
      unless committed
        attempted.reverse_each { |table| registries.fetch(table).remove(id) }
        db.delete(id)
      end
    end
  rescue StandardError, ScriptError
    nil
  end

  def self.install_guards!
    pairs = [
      [GameData::Item.singleton_class, ExistingIcons],
      [BlueCampaign.singleton_class, CampaignShop],
      [PokemonMartAdapter, NativeMartSale],
      [PokemonMartScreen, NativeMartStock]
    ]
    pairs.all? do |scope, wrapper|
      scope.prepend(wrapper) unless scope.ancestors.include?(wrapper)
      scope.ancestors.first.equal?(wrapper)
    end
  end

  def self.bind!
    crypto = safe_owner?
    return false unless crypto

    db = GameData::Item::DATA
    return @database.equal?(db) && @registered && !@registered.empty? if @database

    registries = TABLES.to_h { |name| [name, ItemHandlers.const_get(name, false)] }
    return false unless registries.values.all? do |reg|
      raw_registry(reg) && reg.respond_to?(:add) && reg.respond_to?(:remove) && reg.respond_to?(:[])
    end
    return false unless install_guards!

    @database = db
    @registered = {}
    ([:PPUP]+EXTRA_ICON_PINS.keys).each do |original|
      next unless original==:PPUP ? ppup_icon_verified?(crypto) : extra_icon_verified?(original,crypto)

      handlers = plan(original)
      attrs = record(original, GameData::Item.try_get(original))
      next unless attrs && handlers

      row = register_one(db, registries, attrs, handlers)
      @registered[attrs.fetch(:id)] = row if row
    end
    @registered.freeze
    !@registered.empty?
  rescue StandardError, ScriptError
    @registered.freeze if @registered
    !!(@registered && !@registered.empty?)
  end
end
