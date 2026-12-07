# BW1 Route 10 only, not Route 7, Route 5, or a B2W2 encounter.
module BlueUnovaRoute10CherenBW1
  UNFEZANT=[:UNFEZANT,43,0,:SUPERLUCK,:SCOPELENS,[:RAZORWIND,:DETECT,:AIRSLASH,:TAUNT].freeze].freeze
  LIEPARD=[:LIEPARD,43,0,:UNBURDEN,:SITRUSBERRY,[:ASSURANCE,:NIGHTSLASH,:SLASH,:TAUNT].freeze].freeze
  VARIANTS={
    SNIVY:[
      [:SIMISAGE,43,0,:GLUTTONY,:MIRACLESEED,[:LICK,:SEEDBOMB,:LEER,:FURYSWIPES]],
      [:EMBOAR,45,0,:BLAZE,:LEFTOVERS,[:HEATCRASH,:ASSURANCE,:TAKEDOWN,:FLAMETHROWER]]
    ],
    TEPIG:[
      [:SIMISEAR,43,0,:GLUTTONY,:CHARCOAL,[:LICK,:FLAMEBURST,:LEER,:FURYSWIPES]],
      [:SAMUROTT,45,0,:TORRENT,:LEFTOVERS,[:AQUATAIL,:SLASH,:AQUAJET,:ENCORE]]
    ],
    OSHAWOTT:[
      [:SIMIPOUR,43,0,:GLUTTONY,:MYSTICWATER,[:LICK,:SCALD,:LEER,:FURYSWIPES]],
      [:SERPERIOR,45,0,:OVERGROW,:LEFTOVERS,[:GIGADRAIN,:LEAFBLADE,:COIL,:SLAM]]
    ]
  }.transform_values { |rows| rows.map { |r| [*r.first(5),r.last.freeze].freeze }.freeze }.freeze
  GIFT=:MAXREVIVE
  COUNT=3
  def self.party(starter)
    monkey,ace=VARIANTS.fetch(starter)
    [UNFEZANT,monkey,LIEPARD,ace]
  end
end

if ENV["BLUE_QA_UN07_CHEREN_INVENTORY"]=="1"
  require "json"
  data=BlueUnovaRoute10CherenBW1
  starters=%i[SNIVY TEPIG OSHAWOTT]
  raise "wrong evolution variants" unless starters.map { |starter| data.party(starter)[-1][0] }==%i[EMBOAR SAMUROTT SERPERIOR]
  raise "wrong late rival roster" unless starters.all? { |s|
     rows=data.party(s)
     rows.map { |r| r[1] }==[43,43,43,45] && rows.all? { |r| r[4] && r[5].size==4 }
  }
  puts "UNOVA_UN07_ROUTE10_CHEREN_BIANCA_BW1_ROSTERS_SOURCE_ONLY "+JSON.generate({
    battle_map:4055,follow_up_after_victory:"Bianca",gift:data::GIFT,count:data::COUNT,
    variants:starters.to_h { |starter| [starter,data.party(starter)] },
    campaign_active:false,engine_tested:false,reward_installed:false,published:false})
end
