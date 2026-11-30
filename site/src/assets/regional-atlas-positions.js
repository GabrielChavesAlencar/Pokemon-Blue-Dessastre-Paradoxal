// Editorial pixel anchors on the project owner's six supplied regional PNGs.
// Route values indicate a point along a route, not the extent of an in-game map.
// Do not derive locations from numeric map IDs or reuse coordinates across regions.
export const atlasPositions = {
  kanto: {size:[383,287], span:141, places:{
    'Pallet Town':[88,214], 'Viridian City':[88,166], 'Pewter City':[88,102],
    'Cerulean City':[248,86], 'Vermilion City':[248,182], 'Celadon City':[200,134],
    'Fuchsia City':[216,230], 'Saffron City':[248,134], 'Lavender Town':[312,134],
    'Cinnabar Island':[88,262], 'Indigo Plateau':[56,86], 'Mt. Moon':[168,86],
    'Viridian Forest':[88,134], 'Floresta de Viridian':[88,134], 'Victory Road':[56,103], 'Rock Tunnel':[312,102],
    'Pokemon Tower':[312,134], 'Safari Zone':[214,229], 'Pokémon Mansion':[88,262],
    'Caverna dos Diglett':[257,182], 'Power Plant':[312,86], 'Seafoam Islands':[148,262]
  }, routes:{
    1:[88,188], 2:[88,134], 3:[125,95], 4:[206,86], 5:[248,110], 6:[248,158],
    7:[222,134], 8:[282,134], 9:[281,86], 10:[312,109], 11:[268,182],
    12:[310,160], 13:[291,183], 14:[280,201], 15:[250,216], 16:[180,141],
    17:[164,196], 18:[188,224], 19:[213,247], 20:[149,262], 21:[88,240],
    22:[72,166], 23:[56,145], 24:[248,68], 25:[278,52]
  }, areas:{
    'kanto-oak-lab':[88,214], 'kanto-player-home':[88,214], 'kanto-viridian-gym':[88,166]
  }},
  johto: {size:[166,144], span:66, places:{
    'New Bark Town':[148,113], 'Cherrygrove City':[110,113], 'Violet City':[94,64],
    'Azalea Town':[75,133], 'Goldenrod City':[56,96], 'Ecruteak City':[74,47],
    'Cianwood City':[12,104], 'Olivine City':[25,57], 'Mahogany Town':[113,44],
    'Blackthorn City':[141,44], 'Lake of Rage':[113,11], 'Ice Path':[133,44],
    'Ruins of Alph':[85,80], 'Mt. Mortar':[91,44], 'Ilex Forest':[57,133],
    'National Park':[57,64], 'Union Cave':[94,133], 'Whirl Islands':[22,92],
    'Tohjo Falls':[163,113], 'Sprout Tower':[94,64], 'Slowpoke Well':[82,133],
    'Burned Tower':[73,44], 'Bell Tower':[76,47], "Dragon's Den":[141,34]
  }, routes:{
    27:[157,113], 29:[129,113], 30:[110,87], 31:[103,64], 32:[94,100], 33:[85,133],
    34:[56,116], 35:[56,78], 36:[76,64], 37:[75,54], 38:[51,44], 39:[25,50],
    40:[24,73], 41:[22,96], 42:[99,44], 43:[113,27], 44:[124,44],
    45:[140,71], 46:[134,102]
  }, areas:{
    'quarto-do-jogador':[148,113], 'casa-do-jogador':[148,113], 'laboratorio-do-professor-elm':[148,113]
  }},
  hoenn: {size:[257,159], span:99, places:{
    'Littleroot Town':[44,108], 'Oldale Town':[44,92], 'Petalburg City':[20,92],
    'Rustboro City':[12,64], 'Dewford Town':[28,132], 'Slateport City':[76,103],
    'Mauville City':[80,68], 'Fallarbor Town':[36,20], 'Lavaridge Town':[52,44],
    'Verdanturf Town':[44,68], 'Fortree City':[108,20], 'Lilycove City':[160,44],
    'Mossdeep City':[208,60], 'Sootopolis City':[180,76], 'Pacifidlog Town':[148,100],
    'Ever Grande City Sul':[228,90], 'Ever Grande City Norte':[228,84],
    'Petalburg Woods':[12,78], 'Rusturf Tunnel':[36,64], 'Granite Cave':[23,132],
    'Meteor Falls':[20,36], 'Fiery Path':[70,44], 'Mt. Chimney':[68,33], 'Jagged Pass':[62,43],
    'Mt. Pyre':[140,53], 'Shoal Cave':[208,48], 'Seafloor Cavern':[208,89]
  }, routes:{
    101:[44,101], 102:[33,92], 103:[56,90], 104:[12,79], 105:[12,103],
    106:[18,126], 107:[39,132], 108:[55,132], 109:[76,116], 110:[76,86],
    111:[79,50], 112:[65,44], 113:[55,20], 114:[22,29], 115:[12,47],
    116:[27,62], 117:[61,68], 118:[96,68], 119:[92,37], 120:[109,45], 121:[147,45],
    122:[140,52], 123:[127,68], 124:[180,47], 125:[209,49], 126:[187,69],
    127:[210,74], 128:[215,86], 129:[203,101], 130:[181,100], 131:[164,100],
    132:[129,100], 133:[110,100], 134:[91,100]
  }, areas:{
    'casa-do-jogador':[44,108], 'laboratorio-do-birch':[44,108], 'centro-pokemon-de-oldale':[44,92]
  }},
  sinnoh: {size:[1101,857], span:440, places:{
    'Twinleaf Town':[131,787], 'Sandgem Town':[203,749], 'Jubilife City':[186,662],
    'Oreburgh City':[331,649], 'Floaroma Town':[201,518], 'Eterna City':[356,409],
    'Hearthome City':[543,587], 'Solaceon Town':[650,535], 'Veilstone City':[790,482],
    'Pastoria City':[688,732], 'Canalave City':[62,623], 'Snowpoint City':[419,54],
    'Sunyshore City':[972,654], 'Celestic Town':[529,392], 'Lake Verity':[86,744],
    'Lake Acuity':[360,66], 'Lake Valor':[785,654], 'Pokémon League':[953,425],
    'Victory Road':[952,460], 'Fight Area':[718,286], 'Survival Area':[737,176],
    'Resort Area':[917,323], 'Pal Park':[344,819], 'Amity Square':[543,559],
    'Oreburgh Gate':[260,641], 'Eterna Forest':[243,391], 'Spear Pillar':[448,410]
  }, routes:{
    201:[163,749], 202:[202,704], 203:[254,641], 204:[202,574], 205:[229,425],
    206:[346,505], 207:[414,614], 208:[478,613], 209:[608,609], 210:[645,452],
    211:[452,391], 212:[529,695], 213:[788,732], 214:[793,555], 215:[723,464],
    216:[390,250], 217:[347,154], 218:[116,641], 219:[202,779], 220:[224,819],
    221:[290,820], 222:[882,643], 223:[955,557], 224:[1018,379], 225:[703,241],
    226:[786,178], 227:[843,109], 228:[917,235], 229:[917,287], 230:[816,285]
  }, areas:{playerbedroom:[131,787],playerhouse1f:[131,787],barryhouse:[131,787]}},
  unova: {size:[256,168], span:105, places:{
    'Nuvema Town':[232,158], 'Accumula Town':[232,138], 'Striaton City':[228,118],
    'Nacrene City':[202,118], 'Castelia City':[132,130], 'Nimbasa City':[132,91],
    'Driftveil City':[74,91], 'Mistralton City':[40,67], 'Icirrus City':[74,43],
    'Opelucid City':[132,43], 'Anville Town':[7,30], 'Lacunosa Town':[190,43],
    'Undella Town':[224,67], 'Black City':[190,91], 'White Forest':[190,91],
    'Pokémon League':[169,15], 'Victory Road':[162,24], 'Entralink':[132,67],
    'Undella Bay':[242,64], 'Dreamyard':[239,118], 'Wellspring Cave':[214,109],
    'Pinwheel Forest':[194,128], 'Desert Resort':[115,104], 'Lostlorn Forest':[177,84],
    'Chargestone Cave':[64,72], 'Celestial Tower':[54,50], 'Twist Mountain':[72,55],
    'Dragonspiral Tower':[66,31], 'Giant Chasm':[208,37], 'Abundant Shrine':[198,59],
    'P2 Laboratory':[222,151]
  }, routes:{
    1:[232,149], 2:[231,128], 3:[216,118], 4:[132,108], 5:[108,90], 6:[55,79],
    7:[55,55], 8:[90,42], 9:[111,41], 10:[146,31], 11:[161,43], 12:[178,43],
    13:[206,55], 14:[209,80], 15:[164,89], 16:[147,89], 17:[218,158], 18:[203,158]
  }},
  kalos: {size:[320,210], span:122, places:{
    'Vaniville Town':[212,180], 'Aquacorde Town':[212,156], 'Santalune City':[198,119],
    'Lumiose City':[165,78], 'Camphrier Town':[131,121], 'Ambrette Town':[72,159],
    'Cyllage City':[56,120], 'Geosenge Town':[29,100], 'Shalour City':[48,76],
    'Coumarine City':[110,63], 'Laverre City':[165,24], 'Dendemille Town':[219,63],
    'Anistar City':[281,80], 'Couriway Town':[298,96], 'Snowbelle City':[271,116],
    'Kiloude City':[240,193], 'Floresta de Santalune':[212,135], 'Santalune Forest':[212,135],
    'Parfum Palace':[94,94], 'Reflection Cave':[40,83], 'Glittering Cave':[116,158],
    'Connecting Cave':[71,120], 'Caverna Conexão':[71,120],
    'Caverna Cintilante':[116,158], 'Caverna Reflexo':[40,83], 'Azure Bay':[91,48], "Sea Spirit's Den":[80,38],
    'Kalos Power Plant':[122,85], 'Lost Hotel':[231,48], 'Poké Ball Factory':[165,12],
    'Frost Cavern':[191,54], 'Terminus Cave':[307,79], 'Chamber of Emptiness':[221,126],
    'Pokémon League':[235,91], 'Victory Road':[234,116], 'Vila Pokémon':[258,158],
    'Pokémon Village':[258,158]
  }, routes:{
    1:[212,168], 2:[212,146], 3:[204,127], 4:[182,100], 5:[148,100], 6:[113,107],
    7:[103,121], 8:[63,138], 9:[95,158], 10:[41,110], 11:[35,93], 12:[78,69],
    13:[137,70], 14:[165,49], 15:[197,47], 16:[191,69], 17:[254,72], 18:[291,88],
    19:[285,107], 20:[264,139], 21:[252,116], 22:[217,116]
  }, names:{
    'Rota 12 · oeste':[63,72], 'Rota 12 · leste':[94,65]
  }}
};
