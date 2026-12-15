# MapID Android overlay. No SaveData calls or disk writes; loading is inert.
module BlueAndroidKantoFlash
  ITEM=:BLUE_KANTO_HM_FLASH
  MOVE=:FLASH
  FIELD_TOOLS=8
  Z_CRYSTALS=9
  # FireRed/LeafGreen HM05 Flash table, pret/pokefirered at
  # ce6406d8c2eaf46d543c8a2606de0c3cb1951982 (tmhm_learnsets.h).
  # The project uses MRMIME/HOOH for the two upstream spellings.
  SPECIES=%i[
    BULBASAUR IVYSAUR VENUSAUR BUTTERFREE PIKACHU RAICHU CLEFAIRY CLEFABLE
    JIGGLYPUFF WIGGLYTUFF ODDISH GLOOM VILEPLUME PARAS PARASECT VENONAT
    VENOMOTH MEOWTH PERSIAN PSYDUCK GOLDUCK ABRA KADABRA ALAKAZAM
    BELLSPROUT WEEPINBELL VICTREEBEL SLOWPOKE SLOWBRO MAGNEMITE MAGNETON DROWZEE
    HYPNO VOLTORB ELECTRODE EXEGGCUTE EXEGGUTOR KOFFING WEEZING CHANSEY
    TANGELA STARYU STARMIE MRMIME JYNX ELECTABUZZ JOLTEON PORYGON
    ZAPDOS MEWTWO MEW CHIKORITA BAYLEEF MEGANIUM HOOTHOOT NOCTOWL
    LEDYBA LEDIAN SPINARAK ARIADOS CHINCHOU LANTURN PICHU CLEFFA
    IGGLYBUFF TOGEPI TOGETIC NATU XATU MAREEP FLAAFFY AMPHAROS
    BELLOSSOM HOPPIP SKIPLOOM JUMPLUFF SUNKERN SUNFLORA YANMA WOOPER
    QUAGSIRE ESPEON UMBREON SLOWKING MISDREAVUS GIRAFARIG SHUCKLE PORYGON2
    STANTLER SMOOCHUM ELEKID BLISSEY RAIKOU ENTEI HOOH CELEBI
    TREECKO GROVYLE SCEPTILE BEAUTIFLY DUSTOX LOTAD LOMBRE LUDICOLO
    SEEDOT NUZLEAF SHIFTRY NINCADA NINJASK SHEDINJA SHROOMISH BRELOOM
    SPINDA SURSKIT MASQUERAIN SKITTY DELCATTY KECLEON BALTOY CLAYDOL
    SABLEYE ELECTRIKE MANECTRIC CACNEA CACTURNE SNORUNT GLALIE LUNATONE
    SOLROCK SPOINK GRUMPIG PLUSLE MINUN MEDITITE MEDICHAM DUSKULL
    DUSCLOPS ROSELIA TROPIUS ABSOL SHUPPET BANETTE CASTFORM VOLBEAT
    ILLUMISE RALTS KIRLIA GARDEVOIR METANG METAGROSS LATIAS LATIOS
    JIRACHI DEOXYS CHIMECHO
  ].freeze
  SPECIES_SET=SPECIES.to_h{|s|[s,true]}.freeze

  def self.installed?;@installed==true;end
  def self.install!
    return true if installed?
    return false unless defined?(PokemonBag)&&defined?(GameData::Species)&&
      defined?(BlueRegionalPolicy)&&defined?(HiddenMoveHandlers)&&
      Settings.respond_to?(:get_zcrystal_pocket)&&Settings.get_zcrystal_pocket==Z_CRYSTALS
    # This build's field/key tools use the existing Walkthrough pocket.
    return false unless [:BICYCLE,:DOWSINGMACHINE].all?{|key|GameData::Item.try_get(key)&.pocket==FIELD_TOOLS}&&
      Settings.bag_pocket_names.length>=FIELD_TOOLS&&valid_item?(GameData::Item.try_get(ITEM))&&
      GameData::Move.try_get(MOVE)&&SPECIES.length==155&&SPECIES_SET.length==155&&
      SPECIES.all?{|key|GameData::Species.try_get(key)}
    return false unless PokemonBag.private_method_defined?(:rearrange)&&
      PokemonBag.method_defined?(:quantity)&&Pokemon.method_defined?(:compatible_with_move?)&&
      GameData::Species.method_defined?(:has_skill?)&&
      BlueRegionalPolicy.respond_to?(:field_result)&&HiddenMoveHandlers.respond_to?(:triggerUseMove)
    GameData::Item.prepend(Pocket)
    PokemonBag.prepend(Bag)
    GameData::Species.prepend(SpeciesSkill)
    Pokemon.prepend(Teaching)
    BlueRegionalPolicy.singleton_class.prepend(FieldPolicy)
    HiddenMoveHandlers.singleton_class.prepend(FieldUse)
    @installed=true
  end
  def self.valid_item?(item)
    item&&item.id==ITEM&&item.move==MOVE&&item.is_HM?&&item.consumable==false&&
      [FIELD_TOOLS,Z_CRYSTALS].include?(item.pocket)
  end
  def self.flash?(id)
    id==MOVE || id.is_a?(String)&&id.upcase=="FLASH"
  end
  def self.original?(data)
    return false unless data&&data.respond_to?(:species)&&data.respond_to?(:form)
    (data.form==0||data.species==:DEOXYS)&&SPECIES_SET.key?(data.species)
  end
  def self.kanto?
    BlueRegionalPolicy.state&.fetch("current",nil)=="KANTO"
  end
  def self.has_hm?
    $bag&&valid_item?(GameData::Item.try_get(ITEM))&&$bag.has?(ITEM)
  end
  def self.usable?(mon)
    !!(mon&&$player&&$player.party.any?{|v|v.equal?(mon)}&&
       !mon.egg?&&!mon.fainted?&&mon.compatible_with_move?(MOVE))
  end
  def self.move_existing(pockets)
    # Scan only the old and correct pockets, leave every other bag entry alone.
    return nil unless pockets.is_a?(Array)&&pockets[FIELD_TOOLS].is_a?(Array)&&pockets[Z_CRYSTALS].is_a?(Array)
    wrong=pockets[Z_CRYSTALS]
    copies=wrong.select{|entry|entry.is_a?(Array)&&entry[0]==ITEM}
    return nil if copies.empty?||copies.any?{|entry|entry.length!=2||!entry[1].is_a?(Integer)||entry[1]<1}
    all=pockets.dup
    all[Z_CRYSTALS]=wrong.reject{|entry|entry.is_a?(Array)&&entry[0]==ITEM}
    all[FIELD_TOOLS]=pockets[FIELD_TOOLS]+copies
    all
  end

  module Pocket
    def pocket
      current=super
      return FIELD_TOOLS if id==ITEM&&move==MOVE&&is_HM?&&consumable==false&&current==Z_CRYSTALS
      current
    end
  end
  module Bag
    def quantity(item)
      blue_reseat_flash if item==ITEM||item=="BLUE_KANTO_HM_FLASH"
      super
    end
    def can_add?(item,qty=1)
      blue_reseat_flash if item==ITEM||item=="BLUE_KANTO_HM_FLASH"
      super
    end
    def add(item,qty=1)
      blue_reseat_flash if item==ITEM||item=="BLUE_KANTO_HM_FLASH"
      super
    end
    def remove(item,qty=1)
      blue_reseat_flash if item==ITEM||item=="BLUE_KANTO_HM_FLASH"
      super
    end
    private
    def rearrange
      super
      blue_reseat_flash
    end
    def blue_reseat_flash
      item=GameData::Item.try_get(ITEM)
      return unless BlueAndroidKantoFlash.valid_item?(item)&&item.pocket==FIELD_TOOLS
      changed=BlueAndroidKantoFlash.move_existing(@pockets)
      @pockets=changed if changed
    end
  end
  module SpeciesSkill
    def has_skill?(skill)
      return true if BlueAndroidKantoFlash.flash?(skill)&&BlueAndroidKantoFlash.original?(self)
      super
    end
  end
  module Teaching
    def compatible_with_move?(move)
      return true if BlueAndroidKantoFlash.flash?(move)&&BlueAndroidKantoFlash.original?(species_data)
      super
    end
  end
  module FieldPolicy
    def field_result(move,selected=nil)
      return super unless BlueAndroidKantoFlash.flash?(move)&&BlueAndroidKantoFlash.kanto?
      prerequisite=BlueRegions.field_access(state,"KANTO","FLASH",false)
      return prerequisite unless prerequisite==:tool
      return :hm unless BlueAndroidKantoFlash.has_hm?
      allow=selected ? BlueAndroidKantoFlash.usable?(selected) : $player&&$player.party.any?{|mon| BlueAndroidKantoFlash.usable?(mon)}
      allow ? :allowed : :pokemon
    end
  end
  module FieldUse
    def triggerUseMove(move,pkmn)
      if BlueAndroidKantoFlash.flash?(move)&&BlueAndroidKantoFlash.kanto?
        # Stock UseMove owns the lighting effect. Recheck the stock CanUse
        # rule to prevent direct or stale menu invocation on an invalid map.
        return false unless triggerCanUseMove(MOVE,pkmn,true)
      end
      super
    end
  end
end
