# encoding: UTF-8
module MapIDPaldeaTMCraft
  # Base game recipe facts cross-checked from Bulbapedia TM Machine and Serebii.
  RECIPES=[
    [1,:TAKEDOWN,400,[["Lechonk Hair",3],["Yungoos Fur",3]],""],
    [2,:CHARM,400,[["Azurill Fur",3],["Teddiursa Claw",3]],""],
    [3,:FAKETEARS,400,[["Bonsly Tears",3],["Teddiursa Claw",3]],"Giacomo"],
    [4,:AGILITY,800,[["Fletchling Feather",3],["Oricorio Feather",3]],"Giacomo"],
    [5,:MUDSLAP,200,[["Wooper Slime",3]],""],
    [6,:SCARYFACE,400,[["Stantler Hair",3],["Sandile Claw",3]],"Giacomo"],
    [7,:PROTECT,400,[["Lechonk Hair",3],["Scatterbug Powder",3]],""],
    [8,:FIREFANG,800,[["Houndour Fang",3]],""],
    [9,:THUNDERFANG,800,[["Shinx Fang",3]],""],
    [10,:ICEFANG,800,[["Cubchoo Fur",3]],""],
    [11,:WATERPULSE,1500,[["Buizel Fur",3],["Magikarp Scales",3]],"Mela"],
    [12,:LOWKICK,400,[["Mankey Fur",3]],""],
    [13,:ACIDSPRAY,800,[["Toxel Sparks",3],["Wooper Slime",3]],"Giacomo"],
    [14,:ACROBATICS,3000,[["Wattrel Feather",3],["Bombirdier Feather",3]],"Mela"],
    [15,:STRUGGLEBUG,400,[["Tarountula Thread",3]],""],
    [16,:PSYBEAM,800,[["Psyduck Down",3]],""],
    [17,:CONFUSERAY,400,[["Gastly Gas",3],["Mareep Wool",3]],"Giacomo"],
    [18,:THIEF,3000,[["Houndour Fang",3],["Shroodle Ink",3]],"Mela"],
    [19,:DISARMINGVOICE,200,[["Ralts Dust",3]],""],
    [20,:TRAILBLAZE,800,[["Petilil Leaf",3],["Hoppip Leaf",3]],"Brassius"],
    [21,:POUNCE,800,[["Nymble Claw",3],["Tarountula Thread",3]],"Katy"],
    [22,:CHILLINGWATER,3000,[["Psyduck Down",3],["Surskit Syrup",3]],"Kofu"],
    [23,:CHARGEBEAM,800,[["Mareep Wool",3],["Dedenne Fur",3]],"Giacomo"],
    [24,:FIRESPIN,800,[["Growlithe Fur",3],["Torkoal Coal",3]],"Giacomo"],
    [25,:FACADE,5000,[["Komala Claw",3],["Tinkatink Hair",3],["Stantler Hair",3]],"Larry"],
    [26,:POISONTAIL,800,[["Seviper Fang",3],["Shroodle Ink",3]],"Giacomo"],
    [27,:AERIALACE,800,[["Starly Feather",3],["Fletchling Feather",3]],""],
    [28,:BULLDOZE,1500,[["Mudbray Mud",3],["Sandygast Sand",3]],"Giacomo"],
    [29,:HEX,3000,[["Mimikyu Scrap",3],["Greavard Wax",3]],"Mela"],
    [30,:SNARL,800,[["Maschiff Fang",3],["Squawkabilly Feather",3]],"Giacomo"],
    [31,:METALCLAW,400,[["Teddiursa Claw",3]],""],
    [32,:SWIFT,200,[["Fletchling Feather",3]],""],
    [33,:MAGICALLEAF,1500,[["Smoliv Oil",3],["Petilil Leaf",3]],"Giacomo"],
    [34,:ICYWIND,800,[["Snom Thread",3],["Snover Berries",3]],"Giacomo"],
    [35,:MUDSHOT,800,[["Sandile Claw",3],["Wooper Slime",3]],"Giacomo"],
    [36,:ROCKTOMB,1500,[["Rockruff Rock",3],["Klawf Claw",3]],"Giacomo"],
    [37,:DRAININGKISS,800,[["Igglybuff Fluff",3],["Flabébé Pollen",3]],"Giacomo"],
    [38,:FLAMECHARGE,800,[["Fletchling Feather",3],["Torkoal Coal",3]],"Mela"],
    [39,:LOWSWEEP,3000,[["Croagunk Poison",3],["Mankey Fur",3]],"Mela"],
    [40,:AIRCUTTER,400,[["Combee Honey",3]],""],
    [41,:STOREDPOWER,800,[["Gothita Eyelash",3],["Ralts Dust",3]],"Giacomo"],
    [42,:NIGHTSHADE,400,[["Gastly Gas",3],["Murkrow Bauble",3]],"Giacomo"],
    [43,:FLING,3000,[["Sneasel Claw",3],["Happiny Dust",3]],""],
    [44,:DRAGONTAIL,1500,[["Dratini Scales",3],["Sandile Claw",3]],"Mela"],
    [45,:VENOSHOCK,3000,[["Toxel Sparks",3],["Salandit Gas",3]],"Mela"],
    [46,:AVALANCHE,1500,[["Bergmite Ice",3],["Snorunt Fur",3]],"Mela"],
    [47,:ENDURE,200,[["Scatterbug Powder",3]],""],
    [48,:VOLTSWITCH,3000,[["Dedenne Fur",3],["Shinx Fang",3]],"Iono"],
    [49,:SUNNYDAY,3000,[["Sunkern Leaf",3],["Torkoal Coal",3],["Litleo Tuft",3]],""],
    [50,:RAINDANCE,3000,[["Shellos Mucus",3],["Azurill Fur",3],["Wattrel Feather",3]],""],
    [51,:SANDSTORM,3000,[["Hippopotas Sand",3],["Silicobra Sand",3],["Sandygast Sand",3]],""],
    [52,:SNOWSCAPE,3000,[["Snover Berries",3],["Delibird Parcel",3],["Snom Thread",3]],""],
    [53,:SMARTSTRIKE,3000,[["Chewtle Claw",3],["Heracross Claw",3]],"Mela"],
    [54,:PSYSHOCK,5000,[["Meditite Sweat",3],["Spoink Pearl",3],["Drowzee Fur",3]],"Mela"],
    [55,:DIG,5000,[["Diglett Dirt",3],["Greavard Wax",3],["Orthworm Tarnish",3]],"Atticus"],
    [56,:BULLETSEED,3000,[["Sunkern Leaf",3],["Hoppip Leaf",3]],"Mela"],
    [57,:FALSESWIPE,400,[["Kricketot Shell",3],["Chewtle Claw",3]],""],
    [58,:BRICKBREAK,5000,[["Makuhita Sweat",3],["Hawlucha Down",3],["Crabrawler Shell",3]],"Atticus"],
    [59,:ZENHEADBUTT,5000,[["Veluza Fillet",3],["Girafarig Fur",3],["Dunsparce Scales",3]],"Atticus"],
    [60,:UTURN,3000,[["Nymble Claw",3],["Scyther Claw",3]],"Atticus"],
    [61,:SHADOWCLAW,3000,[["Mimikyu Scrap",3],["Komala Claw",3]],"Atticus"],
    [62,:FOULPLAY,3000,[["Murkrow Bauble",3],["Sandile Claw",3]],"Giacomo"],
    [63,:PSYCHICFANGS,10000,[["Bruxish Tooth",5],["Basculin Fang",3],["Veluza Fillet",3]],"Eri"],
    [64,:BULKUP,3000,[["Makuhita Sweat",3],["Axew Scales",3]],"Atticus"],
    [65,:AIRSLASH,5000,[["Noibat Fur",3],["Wingull Feather",3],["Flamigo Down",3]],"Atticus"],
    [66,:BODYSLAM,5000,[["Skwovet Fur",3],["Alomomola Mucus",3],["Chewtle Claw",3]],"Atticus"],
    [67,:FIREPUNCH,5000,[["Meditite Sweat",3],["Charcadet Soot",3]],"Atticus"],
    [68,:THUNDERPUNCH,5000,[["Toxel Sparks",3],["Meditite Sweat",3]],"Atticus"],
    [69,:ICEPUNCH,5000,[["Cubchoo Fur",3],["Meditite Sweat",3]],"Atticus"],
    [70,:SLEEPTALK,400,[["Hippopotas Sand",3],["Slowpoke Claw",3]],"Giacomo"],
    [71,:SEEDBOMB,8000,[["Shroomish Spores",5],["Bramblin Twig",3],["Smoliv Oil",3]],"Ortega"],
    [72,:ELECTROBALL,5000,[["Pachirisu Fur",3],["Voltorb Sparks",3],["Tadbulb Mucus",3]],"Ortega"],
    [73,:DRAINPUNCH,8000,[["Croagunk Poison",5],["Mankey Fur",3],["Crabrawler Shell",3]],"Ortega"],
    [74,:REFLECT,800,[["Drowzee Fur",3],["Flittle Down",3]],"Mela"],
    [75,:LIGHTSCREEN,800,[["Magnemite Screw",3],["Voltorb Sparks",3]],"Mela"],
    [76,:ROCKBLAST,3000,[["Nacli Salt",3],["Chewtle Claw",3]],"Mela"],
    [77,:WATERFALL,8000,[["Magikarp Scales",5],["Basculin Fang",3],["Arrokuda Scales",3]],"Ortega"],
    [78,:DRAGONCLAW,8000,[["Axew Scales",5],["Noibat Fur",3],["Gible Scales",3]],"Ortega"],
    [79,:DAZZLINGGLEAM,8000,[["Hatenna Dust",3],["Swablu Fluff",3],["Fidough Fur",3]],"Ortega"],
    [80,:METRONOME,400,[["Igglybuff Fluff",3],["Happiny Dust",3]],""],
    [81,:GRASSKNOT,3000,[["Cacnea Needle",3],["Shroomish Spores",3]],"Mela"],
    [82,:THUNDERWAVE,400,[["Mareep Wool",3],["Pawmi Fur",3]],""],
    [83,:POISONJAB,5000,[["Shroodle Ink",3],["Seviper Fang",3],["Mareanie Spike",3]],"Atticus"],
    [84,:STOMPINGTANTRUM,5000,[["Mudbray Mud",3],["Phanpy Nail",3]],""],
    [85,:REST,400,[["Drowzee Fur",3]],""],
    [86,:ROCKSLIDE,5000,[["Nacli Salt",3],["Rockruff Rock",3],["Bonsly Tears",3]],"Atticus"],
    [87,:TAUNT,3000,[["Meowth Fur",3],["Sableye Gem",3],["Sneasel Claw",3]],"Eri"],
    [88,:SWORDSDANCE,5000,[["Zangoose Claw",3],["Gible Scales",3],["Scyther Claw",3]],"Eri"],
    [89,:BODYPRESS,8000,[["Cetoddle Grease",5],["Hawlucha Down",3],["Pawniard Blade",3]],"Eri"],
    [90,:SPIKES,3000,[["Pincurchin Spines",3],["Qwilfish Spines",3]],""],
    [91,:TOXICSPIKES,3000,[["Mareanie Spike",3],["Pineco Husk",3]],""],
    [92,:IMPRISON,3000,[["Bronzor Fragment",3],["Zorua Fur",3]],""],
    [93,:FLASHCANNON,8000,[["Varoom Fume",3],["Klefki Key",3],["Tinkatink Hair",3]],"Ortega"],
    [94,:DARKPULSE,8000,[["Zorua Fur",3],["Impidimp Hair",3],["Spiritomb Fragment",3]],"Ortega"],
    [95,:LEECHLIFE,8000,[["Surskit Syrup",3],["Venonat Fang",3],["Kricketot Shell",3]],"Ortega"],
    [96,:EERIEIMPULSE,400,[["Voltorb Sparks",3],["Shinx Fang",3]],"Giacomo"],
    [97,:FLY,5000,[["Squawkabilly Feather",3],["Bombirdier Feather",3],["Rufflet Feather",3]],"Atticus"],
    [98,:SKILLSWAP,3000,[["Girafarig Fur",3],["Flittle Down",3]],""],
    [99,:IRONHEAD,8000,[["Cufant Tarnish",5],["Pawniard Blade",3],["Rookidee Feather",3]],"Ortega"],
    [100,:DRAGONDANCE,5000,[["Tatsugiri Scales",3],["Gible Scales",3],["Noibat Fur",3]],"Eri"],
    [101,:POWERGEM,8000,[["Spoink Pearl",3],["Sableye Gem",3],["Mareep Wool",3]],"Ortega"],
    [102,:GUNKSHOT,5000,[["Grimer Toxin",3],["Croagunk Poison",3],["Varoom Fume",3]],"Atticus"],
    [103,:SUBSTITUTE,5000,[["Mimikyu Scrap",3],["Azurill Fur",3],["Falinks Sweat",3]],"Eri"],
    [104,:IRONDEFENSE,1500,[["Bronzor Fragment",3],["Pineco Husk",3]],"Mela"],
    [105,:XSCISSOR,5000,[["Fomantis Leaf",3],["Tarountula Thread",3],["Kricketot Shell",3]],"Atticus"],
    [106,:DRILLRUN,8000,[["Pineco Husk",5],["Dunsparce Scales",3],["Arrokuda Scales",3]],"Ortega"],
    [107,:WILLOWISP,3000,[["Salandit Gas",3],["Shuppet Scrap",3]],"Mela"],
    [108,:CRUNCH,8000,[["Maschiff Fang",5],["Bruxish Tooth",3],["Yungoos Fur",3]],"Ortega"],
    [109,:TRICK,5000,[["Shuppet Scrap",3],["Sableye Gem",3],["Sinistea Chip",3]],"Eri"],
    [110,:LIQUIDATION,10000,[["Arrokuda Scales",5],["Wiglett Sand",3],["Buizel Fur",3]],"Eri"],
    [111,:GIGADRAIN,8000,[["Capsakid Seed",5],["Hoppip Leaf",3],["Skiddo Leaf",3]],"Ortega"],
    [112,:AURASPHERE,8000,[["Ralts Dust",5],["Riolu Fur",3],["Charcadet Soot",3]],"Ortega"],
    [113,:TAILWIND,5000,[["Rufflet Feather",3],["Rookidee Feather",3],["Bombirdier Feather",3]],""],
    [114,:SHADOWBALL,8000,[["Gastly Gas",5],["Sandygast Sand",3],["Sinistea Chip",3]],"Ryme"],
    [115,:DRAGONPULSE,8000,[["Goomy Goo",5],["Swablu Fluff",3],["Tatsugiri Scales",3]],"Ortega"],
    [116,:STEALTHROCK,5000,[["Rolycoly Coal",3],["Rockruff Rock",3]],""],
    [117,:HYPERVOICE,8000,[["Litleo Tuft",5],["Tandemaus Fur",3],["Skwovet Fur",3]],"Ortega"],
    [118,:HEATWAVE,10000,[["Growlithe Fur",5],["Torkoal Coal",3],["Larvesta Fuzz",3]],"Ortega"],
    [119,:ENERGYBALL,10000,[["Deerling Hair",5],["Applin Juice",3],["Bramblin Twig",3]],"Eri"],
    [120,:PSYCHIC,10000,[["Rellor Mud",5],["Indeedee Fur",3],["Ralts Dust",3]],"Tulip"],
    [121,:HEAVYSLAM,5000,[["Cufant Tarnish",3],["Bronzor Fragment",3],["Dondozo Whisker",3]],"Ortega"],
    [122,:ENCORE,3000,[["Hawlucha Down",3],["Slakoth Fur",3]],""],
    [123,:SURF,10000,[["Finneon Scales",5],["Finizen Mucus",3],["Wiglett Sand",3]],""],
    [124,:ICESPINNER,8000,[["Cetoddle Grease",5],["Bergmite Ice",3],["Frigibax Scales",3]],"Grusha"],
    [125,:FLAMETHROWER,10000,[["Litleo Tuft",5],["Houndour Fang",3],["Numel Lava",3]],"Eri"],
    [126,:THUNDERBOLT,10000,[["Pachirisu Fur",5],["Tadbulb Mucus",3],["Pichu Fur",3]],"Eri"],
    [127,:PLAYROUGH,10000,[["Fidough Fur",5],["Tandemaus Fur",3],["Tinkatink Hair",3]],"Eri"],
    [128,:AMNESIA,1500,[["Slowpoke Claw",3],["Slakoth Fur",3]],"Mela"],
    [129,:CALMMIND,3000,[["Stantler Hair",3],["Indeedee Fur",3]],"Atticus"],
    [130,:HELPINGHAND,400,[["Eevee Fur",1]],""],
    [131,:POLLENPUFF,10000,[["Rellor Mud",5],["Petilil Leaf",3],["Kricketot Shell",3]],"Ortega"],
    [132,:BATONPASS,3000,[["Girafarig Fur",3],["Eevee Fur",3]],"Mela"],
    [133,:EARTHPOWER,10000,[["Silicobra Sand",5],["Shellos Mucus",3],["Barboach Slime",3]],"Eri"],
    [134,:REVERSAL,3000,[["Falinks Sweat",3],["Heracross Claw",3],["Mankey Fur",3]],""],
    [135,:ICEBEAM,10000,[["Cryogonal Ice",5],["Shellder Pearl",3],["Delibird Parcel",3]],"Eri"],
    [136,:ELECTRICTERRAIN,3000,[["Pincurchin Spines",3],["Tadbulb Mucus",3],["Pawmi Fur",3]],""],
    [137,:GRASSYTERRAIN,3000,[["Flabébé Pollen",3],["Sunkern Leaf",3],["Fomantis Leaf",3]],""],
    [138,:PSYCHICTERRAIN,3000,[["Slowpoke Claw",3],["Indeedee Fur",3],["Drowzee Fur",3]],""],
    [139,:MISTYTERRAIN,3000,[["Klefki Key",3],["Igglybuff Fluff",3],["Flabébé Pollen",3]],""],
    [140,:NASTYPLOT,5000,[["Meowth Fur",3],["Spiritomb Fragment",3],["Tatsugiri Scales",3]],""],
    [141,:FIREBLAST,12000,[["Numel Lava",5],["Larvesta Fuzz",3],["Torkoal Coal",3]],""],
    [142,:HYDROPUMP,12000,[["Finizen Mucus",5],["Finneon Scales",3],["Luvdisc Scales",3]],""],
    [143,:BLIZZARD,12000,[["Snorunt Fur",5],["Snover Berries",3],["Cryogonal Ice",3]],""],
    [144,:FIREPLEDGE,8000,[["Salandit Gas",3],["Numel Lava",3],["Capsakid Seed",3]],"Atticus"],
    [145,:WATERPLEDGE,8000,[["Luvdisc Scales",3],["Alomomola Mucus",3],["Shellder Pearl",3]],"Atticus"],
    [146,:GRASSPLEDGE,8000,[["Applin Juice",3],["Toedscool Flaps",3],["Deerling Hair",3]],"Atticus"],
    [147,:WILDCHARGE,10000,[["Shinx Fang",5],["Pichu Fur",3],["Tynamo Slime",3]],"Eri"],
    [148,:SLUDGEBOMB,10000,[["Croagunk Poison",5],["Grimer Toxin",3],["Foongus Spores",3]],"Eri"],
    [149,:EARTHQUAKE,12000,[["Phanpy Nail",5],["Diglett Dirt",3],["Barboach Slime",3]],""],
    [150,:STONEEDGE,12000,[["Rolycoly Coal",5],["Rockruff Rock",3],["Klawf Claw",3]],""],
    [151,:PHANTOMFORCE,10000,[["Sinistea Chip",5],["Shuppet Scrap",3],["Greavard Wax",3]],"Eri"],
    [152,:GIGAIMPACT,14000,[["Tauros Hair",8],["Zangoose Claw",5],["Slakoth Fur",3]],""],
    [153,:BLASTBURN,14000,[["Houndour Fang",8],["Charcadet Soot",5],["Growlithe Fur",3]],""],
    [154,:HYDROCANNON,14000,[["Qwilfish Spines",8],["Dondozo Whisker",5],["Luvdisc Scales",3]],""],
    [155,:FRENZYPLANT,14000,[["Tropius Leaf",8],["Skiddo Leaf",5],["Cacnea Needle",3]],""],
    [156,:OUTRAGE,12000,[["Axew Scales",5],["Dratini Scales",3],["Frigibax Scales",3]],""],
    [157,:OVERHEAT,12000,[["Litleo Tuft",5],["Numel Lava",3],["Capsakid Seed",3]],""],
    [158,:FOCUSBLAST,12000,[["Flamigo Down",5],["Meditite Sweat",3],["Impidimp Hair",3]],""],
    [159,:LEAFSTORM,12000,[["Bounsweet Sweat",5],["Tropius Leaf",3],["Toedscool Flaps",3]],""],
    [160,:HURRICANE,12000,[["Swablu Fluff",5],["Oricorio Feather",3],["Wingull Feather",3]],""],
    [161,:TRICKROOM,5000,[["Hatenna Dust",3],["Bronzor Fragment",3],["Gothita Eyelash",3]],""],
    [162,:BUGBUZZ,10000,[["Kricketot Shell",5],["Combee Honey",3],["Venonat Fang",3]],"Eri"],
    [163,:HYPERBEAM,14000,[["Dratini Scales",8],["Goomy Goo",5],["Tauros Hair",3]],""],
    [164,:BRAVEBIRD,12000,[["Starly Feather",5],["Rufflet Feather",3],["Rookidee Feather",3]],""],
    [165,:FLAREBLITZ,12000,[["Growlithe Fur",5],["Fletchling Feather",3],["Charcadet Soot",3]],""],
    [166,:THUNDER,12000,[["Dedenne Fur",5],["Pichu Fur",3],["Tynamo Slime",3]],""],
    [167,:CLOSECOMBAT,12000,[["Riolu Fur",5],["Crabrawler Shell",3],["Makuhita Sweat",3]],"Eri"],
    [168,:SOLARBEAM,12000,[["Bounsweet Sweat",5],["Tropius Leaf",3],["Foongus Spores",3]],""],
    [169,:DRACOMETEOR,14000,[["Goomy Goo",8],["Frigibax Scales",5],["Applin Juice",3]],""],
    [170,:STEELBEAM,14000,[["Magnemite Screw",8],["Orthworm Tarnish",5],["Cufant Tarnish",3]],""],
    [171,:TERABLAST,8000,[["Glimmet Crystal",8]],""]
  ].freeze
  INITIAL=[1,2,5,7,8,9,10,12,15,16,19,27,31,32,40,43,47,49,50,51,52,57,80,82,85].freeze
  STAR={"Giacomo"=>:segin,"Mela"=>:schedar,"Atticus"=>:navi,"Ortega"=>:ruchbah,"Eri"=>:caph}.freeze
  GYM={"Katy"=>:cortondo,"Brassius"=>:artazon,"Kofu"=>:cascarrafa,"Iono"=>:levincia,"Larry"=>:medali,"Ryme"=>:montenevera,"Tulip"=>:alfornada,"Grusha"=>:glaseado}.freeze
  KNOWN="paldea_tm_machine_known_v1"
  def self.key(name); name.upcase.gsub(/[^A-Z0-9]+/,"_").sub(/_$/,""); end
  def self.material_key(name)
    return "FLABEBE_POLLEN" if name.include?("Flab")
    return "SILICOBRA_SAND" if name=="Silicobra Sand"
    key(name)
  end
  def self.material_item(name)
    return nil unless defined?(MapIDPaldeaRaidMaterials) && MapIDPaldeaRaidMaterials.ready?
    id=MapIDPaldeaRaidMaterials::NAMES.find{|_,n|material_key(n)==material_key(name)}
    id && MapIDPaldeaRaidMaterials::ITEM_MAP[id[0]]
  end
  def self.rows(world); PaldeaOpeningStarter.current_state(world); end
  def self.wallet(world); PaldeaOpeningLosPlatos.wallet(rows(world)); end
  def self.material_count(world,bag,name)
    w=wallet(world); return 0 unless w
    id=material_item(name)
    w[1].fetch(material_key(name),0)+(id ? bag.quantity(id) : 0)
  end
  def self.valid_item?(item,move)
    item && [3,5].include?(item.field_use) && item.move==move
  end
  def self.item_for(row)
    n,move=row
    item=GameData::Item.try_get(format("TM%03d",n).to_sym)
    return item.id if valid_item?(item,move)
    ids=[]
    GameData::Item.each{|entry| ids<<entry.id if valid_item?(entry,move)}
    ids.uniq!
    return ids.first if ids.length==1
    alias_id=format("PALDEA_CRAFT_TM%03d",n).to_sym
    item=GameData::Item.try_get(alias_id)
    return alias_id if valid_item?(item,move) && item.has_flag?("PaldeaCraftTM")
    nil
  end
  def self.ensure_item(row)
    existing=item_for(row);return existing if existing
    n,move=row;return nil unless GameData::Move.exists?(move)
    alias_id=format("PALDEA_CRAFT_TM%03d",n).to_sym
    return nil if GameData::Item.try_get(alias_id)
    donor=GameData::Item.try_get(:TM021);return nil unless donor && donor.is_machine?
    label="MT%03d"%n
    GameData::Item.register({id:alias_id,real_name:label,real_name_plural:label,
      real_description:"Ensina o golpe #{GameData::Move.get(move).name}.",move:move,
      pocket:donor.pocket,field_use:5,price:0,sell_price:0,consumable:true,flags:["PaldeaCraftTM"]})
    item_for(row)
  end
  def self.unlocked?(world,bag,row)
    n,move,_,_,gate=row
    id=item_for(row);return false unless id
    state=rows(world)
    return true if INITIAL.include?(n) || bag.quantity(id)>0 || Array(state[KNOWN]).include?(n) || Array(world.instance_variable_get(:@paldea_tm_recipe_seen)).include?(n)
    return state[PaldeaStarfall.key(STAR[gate],:boss)]==true if STAR.key?(gate)
    return PaldeaVictoryRoad.badges(world).include?(GYM[gate]) if GYM.key?(gate)
    # Other unqualified recipes require actual acquisition or complete Paldea story.
    PaldeaVictoryRoad.league_cleared?(world) && PaldeaAreaZeroStoryGate::ARCS.values.all?{|k|state[k]==true}
  end
  def self.craft(world,bag,row)
    return :locked unless RECIPES.include?(row) && unlocked?(world,bag,row)
    id=item_for(row);return :unavailable unless id
    before=rows(world);w=wallet(world);return :wallet unless w
    cost=row[2]; return :lp if w[0]<cost
    mats=row[3]
    return :materials unless mats.all?{|name,qty| material_count(world,bag,name)>=qty}
    return :bag_full unless bag.can_add?(id,1)
    pockets=bag.pockets; prior=Marshal.load(Marshal.dump(pockets)); materials=w[1].dup
    known=Array(before[KNOWN]).dup
    store=PaldeaOpeningStarter::STORE
    begin
      mats.each do |name,qty|
        k=material_key(name); leg=[materials.fetch(k,0),qty].min
        materials[k]=materials.fetch(k,0)-leg
        rem=qty-leg
        next if rem==0
        mid=material_item(name); count=mid && bag.quantity(mid)
        raise "material debit" unless mid && count>=rem && bag.remove_all(mid,rem) && bag.quantity(mid)==count-rem
      end
      count=bag.quantity(id)
      raise "item delivery" unless bag.add_all(id,1) && bag.quantity(id)==count+1
      raise "wallet changed" unless rows(world)==before
      after=before.merge(PaldeaOpeningLosPlatos::WALLET=>w[0]-cost,
        PaldeaOpeningLosPlatos::MATERIALS=>materials.freeze,KNOWN=>(known|[row[0]]).freeze).freeze
      world.instance_variable_set(store,after)
      :crafted
    rescue StandardError
      pockets.replace(prior)
      world.instance_variable_set(store,before)
      :failed
    end
  end
  def self.active_map?
    $game_map && $game_map.map_id.between?(8000,8199) && $PokemonGlobal && $bag
  end
  def self.shop(interpreter,eid)
    m=$game_map;who=m.events[eid]
    return false unless active_map? && who && who.name=="MapID Centro Loja" &&
      interpreter.get_character(0).equal?(who) && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring
    original=interpreter.__send__(:pbMessage,"Como posso ajudar?",["Comprar / Vender","Fabricar MTs","Sair"],3)
    return :ordinary if original==0
    return :done unless original==1
    loop do
      break unless active_map? && $game_map.equal?(m) && m.events[eid].equal?(who)
      world=$PokemonGlobal;bag=$bag
      available=RECIPES.select{|row| ensure_item(row) && unlocked?(world,bag,row)}
      if available.empty?; interpreter.__send__(:pbMessage,"Nenhuma receita disponivel.");break;end
      commands=available.map{|row| "#{format('MT%03d',row[0])} #{GameData::Move.get(row[1]).name} - #{row[2]} LP"}
      commands<<"Voltar"
      w=wallet(world);break unless w
      i=interpreter.__send__(:pbMessage,"Maquina de MTs | LP: #{w[0]}",commands,commands.length)
      break if i<0 || i>=available.length
      row=available[i]
      details=row[3].map{|name,q| "#{name}: #{material_count(world,bag,name)}/#{q}"}.join("\\n")
      next unless interpreter.__send__(:pbConfirmMessage,"#{commands[i]}\\n#{details}\\nFabricar uma MT?")
      next unless $game_map.equal?(m) && m.events[eid].equal?(who) && world.equal?($PokemonGlobal) && bag.equal?($bag)
      outcome=craft(world,bag,row)
      interpreter.__send__(:pbMessage,{crafted:"MT fabricada!",lp:"LP insuficientes.",materials:"Materiais insuficientes.",bag_full:"A bolsa esta cheia."}.fetch(outcome,"Nao foi possivel fabricar esta MT."))
    end
    :done
  end
  module RememberUsed
    def remove(item,qty=1,*args,**kw,&block)
      before=quantity(item)
      result=super
      if result && before>quantity(item) && MapIDPaldeaTMCraft.active_map? && equal?($bag)
        data=GameData::Item.try_get(item)
        if data && [3,5].include?(data.field_use)
          corresponding=MapIDPaldeaTMCraft::RECIPES.find{|row|MapIDPaldeaTMCraft.item_for(row)==data.id}
          if corresponding
            list=Array($PokemonGlobal.instance_variable_get(:@paldea_tm_recipe_seen))
            $PokemonGlobal.instance_variable_set(:@paldea_tm_recipe_seen,(list|[corresponding[0]]).freeze)
          end
        end
      end
      result
    end
  end
  module Shops
    def serve(interpreter,eid,job)
      return super unless job==:shop && MapIDPaldeaTMCraft.active_map?
      result=MapIDPaldeaTMCraft.shop(interpreter,eid)
      return super if result==:ordinary || result==false
      result
    end
  end
  def self.material_for_species(pkmn)
    return nil unless pkmn
    data=pkmn.species_data
    id=data.species
    baby=data.get_baby_species
    keys=[id.to_s,baby.to_s]
    names=RECIPES.flat_map{|r|r[3].map(&:first)}.uniq
    names.find{|name| keys.include?(material_key(name).split("_").first)}
  rescue StandardError
    nil
  end
  def self.drop(world,bag,name)
    return false unless name && wallet(world)
    id=material_item(name)
    # If the bag cannot hold a material, keep it in its original Paldea ledger.
    if id && bag.can_add?(id,1)
      old=bag.quantity(id);prior=Marshal.load(Marshal.dump(bag.pockets))
      return true if bag.add_all(id,1)&&bag.quantity(id)==old+1
      bag.pockets.replace(prior)
    end
    before=rows(world); w=wallet(world);k=material_key(name)
    mats=w[1].merge(k=>w[1].fetch(k,0)+1).freeze
    world.instance_variable_set(PaldeaOpeningStarter::STORE,before.merge(PaldeaOpeningLosPlatos::MATERIALS=>mats).freeze)
    true
  end
  def self.notice(message);(@notices||=[])<<message;end
  def self.take_notices; result=@notices||[];@notices=[];result;end
  def self.natural?; @natural==true; end
  def self.natural=(value);@natural=value;end
  module WildStart
    def start(*args,can_override:false,**kw,&block)
      prior=MapIDPaldeaTMCraft.natural?
      MapIDPaldeaTMCraft.natural=can_override && MapIDPaldeaTMCraft.active_map?
      result=super(*args,can_override:can_override,**kw,&block)
      messages=MapIDPaldeaTMCraft.take_notices
      pbMessage(messages.join("\\n")) unless messages.empty?
      result
    ensure
      MapIDPaldeaTMCraft.natural=prior
    end
  end
  module BattleDrop
    def pbEndOfBattle(*args,&block)
      active=MapIDPaldeaTMCraft.natural? && wildBattle? && @internalBattle && !@paldea_tm_dropped
      foes=active ? (@party2 || []).compact.select{|p|p.hp<=0 || (@caughtPokemon||[]).include?(p)} : []
      result=super
      if active && [1,4].include?(@decision) && MapIDPaldeaTMCraft.active_map?
        @paldea_tm_dropped=true
        foes.each do |pkmn|
          name=MapIDPaldeaTMCraft.material_for_species(pkmn)
          if name && MapIDPaldeaTMCraft.drop($PokemonGlobal,$bag,name)
            MapIDPaldeaTMCraft.notice("Material obtido: #{name} x1.")
          end
        end
      end
      result
    end
  end
  def self.install!
    return false unless defined?(MapIDFieldServices) && defined?(PaldeaOpeningStarter) && defined?(Battle) && defined?(WildBattle)
    return true if @installed
    @supported=RECIPES.count{|row|ensure_item(row)}
    c=MapIDFieldServices.singleton_class;c.prepend(Shops) unless c.ancestors.include?(Shops)
    c=WildBattle.singleton_class;c.prepend(WildStart) unless c.ancestors.include?(WildStart)
    PokemonBag.prepend(RememberUsed) unless PokemonBag.ancestors.include?(RememberUsed)
    Battle.prepend(BattleDrop) unless Battle.ancestors.include?(BattleDrop)
    @installed=true
    true
  rescue StandardError=>e
    Paldea02.note("MAPID_PALDEA_TM_CRAFT_ERROR #{e.class}: #{e.message}")
    false
  end
  def self.supported; @supported || 0;end
  module Boot
    def note(message)
      output=super
      if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
        ok=MapIDPaldeaTMCraft.install!
        Paldea02.note("MAPID_PALDEA_TM_CRAFT_#{ok ? 'READY' : 'NOT_READY'} recipes=#{MapIDPaldeaTMCraft.supported}")
      end
      output
    end
  end
  def self.install_boot!
    c=Paldea02.singleton_class;c.prepend(Boot) unless c.ancestors.include?(Boot);true
  end
end

