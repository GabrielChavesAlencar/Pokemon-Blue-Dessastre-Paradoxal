# BW1 only; ordinary Victory Road trainers, separate from the League or B2W2.
module BlueUnovaVictoryRoadBW1
  TRAINERS={
    shanta:[2,:single,[[:WHIMSICOTT,45,1,:PRANKSTER,%i[MEGADRAIN COTTONSPORE GUST TAILWIND]],
                      [:ZEBSTRIKA,45,1,:LIGHTNINGROD,%i[SPARK STOMP DISCHARGE AGILITY]]]],
    dwayne:[3,:single,[[:STOUTLAND,45,0,:INTIMIDATE,%i[CRUNCH ROAR RETALIATE REVERSAL]],
                      [:SCOLIPEDE,45,0,:POISONPOINT,%i[BATONPASS AGILITY STEAMROLLER TOXIC]]]],
    tiffany:[3,:single,[[:BEHEEYEM,44,1,:TELEPATHY,%i[PSYCHIC SHADOWBALL ENERGYBALL THUNDERBOLT]],
                       [:HEATMOR,44,1,:GLUTTONY,%i[SLASH FLAMETHROWER DIG SHADOWCLAW]],
                       [:LILLIGANT,45,1,:CHLOROPHYLL,%i[TEETERDANCE QUIVERDANCE ENERGYBALL RETURN]]]],
    tyrone:[3,:single,[[:SCRAFTY,43,0,:SHEDSKIN,%i[CHIPAWAY HIGHJUMPKICK SCARYFACE CRUNCH]],
                      [:MIENFOO,43,0,:INNERFOCUS,%i[FORCEPALM DRAINPUNCH JUMPKICK UTURN]],
                      [:CONKELDURR,43,0,:GUTS,%i[BULKUP ROCKSLIDE DYNAMICPUNCH SCARYFACE]]]],
    cathy:[4,:single,[[:SIMISAGE,44,1,:GLUTTONY,%i[LEER LICK FURYSWIPES SEEDBOMB]],
                     [:SIMISEAR,44,1,:GLUTTONY,%i[LEER LICK FURYSWIPES FLAMEBURST]],
                     [:SIMIPOUR,44,1,:GLUTTONY,%i[LEER LICK FURYSWIPES SCALD]]]],
    logan:[4,:double,[[:GOTHORITA,43,0,:FRISK,%i[FUTURESIGHT HEALBLOCK PSYCHIC TELEKINESIS]],
                     [:LEAVANNY,43,0,:SWARM,%i[HELPINGHAND LEAFBLADE XSCISSOR ENTRAINMENT]]]],
    david:[6,:single,[[:KLANG,44,2,:PLUS,%i[AUTOTOMIZE MIRRORSHOT SCREECH DISCHARGE]],
                     [:SEISMITOAD,44,0,:SWIFTSWIM,%i[RAINDANCE ACID FLAIL DRAINPUNCH]],
                     [:DARMANITAN,44,0,:SHEERFORCE,%i[BELLYDRUM FLAREBLITZ HAMMERARM TAUNT]]]],
    martell:[6,:single,[[:GIGALITH,45,0,:STURDY,%i[STONEEDGE EARTHQUAKE GIGAIMPACT FLASHCANNON]],
                       [:EELEKTROSS,46,0,:LEVITATE,%i[CRUSHCLAW CRUNCH WILDCHARGE DRAGONCLAW]]]]
  }.transform_values { |floor,kind,rows| [floor,kind,rows.map { |r| [*r.first(4),nil,r.last.freeze].freeze }.freeze].freeze }.freeze
end

if ENV["BLUE_QA_UN07_VICTORY_ROSTERS"]=="1"
  require "json"
  s=BlueUnovaVictoryRoadBW1::TRAINERS
  raise "Victory Road trainer count changed" unless s.size==8 && s.values.sum { |v| v[2].length }==20
  raise "wrong Logan battle type" unless s.fetch(:logan)[1]==:double && s.count { |_,v| v[1]==:double }==1
  puts "UNOVA_UN07_VICTORY_ROAD_BW1_TRAINER_ROSTERS_SOURCE_ONLY "+JSON.generate({
    rosters:s,regular_battles:8,held_items:false,engine_tested:false,encounters_mounted:0,
    league_or_castle_enabled:false,published:false})
end
