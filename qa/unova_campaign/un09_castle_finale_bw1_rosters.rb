# Original BW1 finale trainer facts, with a deliberately unified opposite-dragon selector.
module BlueUnovaCastleFinaleBW1
  N_DRAGONS={
    RESHIRAM:[:RESHIRAM,52,2,:TURBOBLAZE,nil,%i[HYPERBEAM FUSIONFLARE EXTRASENSORY REFLECT]],
    ZEKROM:[:ZEKROM,52,2,:TERAVOLT,nil,%i[FUSIONBOLT ZENHEADBUTT GIGAIMPACT LIGHTSCREEN]]
  }.transform_values { |r| [*r.first(5),r.last.freeze].freeze }.freeze
  N_COMMON=[
    [:CARRACOSTA,50,0,:STURDY,nil,%i[STONEEDGE AQUAJET CRUNCH WATERFALL]],
    [:VANILLUXE,50,0,:ICEBODY,nil,%i[BLIZZARD HAIL FLASHCANNON FROSTBREATH]],
    [:ARCHEOPS,50,0,:DEFEATIST,nil,%i[STONEEDGE ACROBATICS DRAGONCLAW CRUNCH]],
    [:ZOROARK,50,0,:ILLUSION,nil,%i[FLAMETHROWER FOCUSBLAST NIGHTSLASH RETALIATE]],
    [:KLINKLANG,50,2,:PLUS,nil,%i[FLASHCANNON METALSOUND HYPERBEAM THUNDERBOLT]]
  ].map { |r| [*r.first(5),r.last.freeze].freeze }.freeze
  GHETSIS=[
    [:COFAGRIGUS,52,0,:MUMMY,nil,%i[TOXIC SHADOWBALL PROTECT PSYCHIC]],
    [:BOUFFALANT,52,0,:RECKLESS,nil,%i[HEADCHARGE WILDCHARGE EARTHQUAKE POISONJAB]],
    [:SEISMITOAD,52,0,:SWIFTSWIM,nil,%i[MUDDYWATER RAINDANCE EARTHQUAKE SLUDGEWAVE]],
    [:BISHARP,52,0,:DEFIANT,nil,%i[NIGHTSLASH STONEEDGE XSCISSOR METALBURST]],
    [:EELEKTROSS,52,0,:LEVITATE,nil,%i[CRUNCH FLAMETHROWER ACROBATICS WILDCHARGE]],
    [:HYDREIGON,54,0,:LEVITATE,nil,%i[DRAGONPULSE FIREBLAST SURF FOCUSBLAST]]
  ].map { |r| [*r.first(5),r.last.freeze].freeze }.freeze
  def self.n_party(player_dragon)
    raise ArgumentError unless N_DRAGONS.key?(player_dragon)
    other=(N_DRAGONS.keys-[player_dragon]).fetch(0)
    [N_DRAGONS.fetch(other),*N_COMMON]
  end
end

if ENV["BLUE_QA_UN09_FINALE_ROSTERS"]=="1"
  require "json"
  a=BlueUnovaCastleFinaleBW1
  first=a.n_party(:RESHIRAM)
  second=a.n_party(:ZEKROM)
  raise "same dragon appears on both sides" unless first.first.first==:ZEKROM && second.first.first==:RESHIRAM &&
    first.drop(1)==second.drop(1)
  raise "invalid first BW1 party sizes" unless a::GHETSIS.map { |r| r[1] }==[52,52,52,52,52,54] &&
    [first,second,a::GHETSIS].all? { |p| p.size==6 && p.all? { |r| r[4].nil? && r[5].size==4 } }
  puts "UNOVA_UN09_CASTLE_FINALE_BW1_ROSTERS_SOURCE_ONLY "+JSON.generate({
    player_reshiram_n:first,player_zekrom_n:second,ghetsis:a::GHETSIS,
    adaptation:true,castle_active:false,encounter_active:false,engine_tested:false,published:false})
end
