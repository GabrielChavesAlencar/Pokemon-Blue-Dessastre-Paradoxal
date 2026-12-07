# White/BW1 first challenge; not rematches, B2W2, or Alder.
module BlueUnovaFirstEliteBW1
  ROSTERS={
    shauntal:[
      [:COFAGRIGUS,48,1,:MUMMY,nil,%i[WILLOWISP GRASSKNOT PSYCHIC SHADOWBALL]],
      [:JELLICENT,48,1,:CURSEDBODY,nil,%i[ENERGYBALL BRINE SURF SHADOWBALL]],
      [:GOLURK,48,2,:IRONFIST,nil,%i[CURSE EARTHQUAKE BRICKBREAK SHADOWPUNCH]],
      [:CHANDELURE,50,1,:FLAMEBODY,nil,%i[PAYBACK FIREBLAST PSYCHIC SHADOWBALL]]
    ],
    grimsley:[
      [:SCRAFTY,48,0,:MOXIE,nil,%i[CRUNCH BRICKBREAK POISONJAB SANDATTACK]],
      [:LIEPARD,48,1,:LIMBER,nil,%i[NIGHTSLASH FAKEOUT AERIALACE ATTRACT]],
      [:KROOKODILE,48,1,:INTIMIDATE,nil,%i[CRUNCH DRAGONCLAW EARTHQUAKE FOULPLAY]],
      [:BISHARP,50,1,:DEFIANT,nil,%i[NIGHTSLASH XSCISSOR METALCLAW AERIALACE]]
    ],
    caitlin:[
      [:REUNICLUS,48,1,:MAGICGUARD,nil,%i[PSYCHIC ENERGYBALL FOCUSBLAST THUNDER]],
      [:MUSHARNA,48,1,:SYNCHRONIZE,nil,%i[PSYCHIC SHADOWBALL CHARGEBEAM REFLECT]],
      [:SIGILYPH,48,1,:WONDERSKIN,nil,%i[PSYCHIC SHADOWBALL ICEBEAM AIRSLASH]],
      [:GOTHITELLE,50,1,:FRISK,nil,%i[PSYCHIC SHADOWBALL THUNDERBOLT CALMMIND]]
    ],
    marshal:[
      [:THROH,48,0,:GUTS,nil,%i[STORMTHROW BULLDOZE STONEEDGE PAYBACK]],
      [:SAWK,48,0,:STURDY,nil,%i[KARATECHOP GRASSKNOT STONEEDGE RETALIATE]],
      [:CONKELDURR,48,0,:SHEERFORCE,nil,%i[HAMMERARM GRASSKNOT STONEEDGE RETALIATE]],
      [:MIENSHAO,50,0,:INNERFOCUS,nil,%i[JUMPKICK UTURN ROCKSLIDE RETALIATE]]
    ]
  }.transform_values { |rows| rows.map { |r| [*r.first(5),r.last.freeze].freeze }.freeze }.freeze
end

if ENV["BLUE_QA_UN08_FIRST_ELITE"]=="1"
  require "json"
  a=BlueUnovaFirstEliteBW1::ROSTERS
  raise "wrong first BW1 staff" unless a.keys==%i[shauntal grimsley caitlin marshal]
  raise "wrong first challenge inventory" unless a.values.all? { |rows|
    rows.map {|r|r[1]}==[48,48,48,50] && rows.all? { |r| r[4].nil? && r[5].size==4 }
  }
  puts "UNOVA_UN08_FIRST_ELITE_WHITE_BW1_ROSTERS_SOURCE_ONLY "+JSON.generate({
    rosters:a,alder_active:false,castle_active:false,engine_tested:false,installed:false,published:false})
end
