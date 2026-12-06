# Nimbasa Black/White 1; not the BW2 runway gym or rematch.
module BlueUnovaNimbasaBW1
  EMOLGA=%i[PURSUIT QUICKATTACK VOLTSWITCH AERIALACE].freeze
  PARTIES={
    daycare_plasma: [
      [:WATCHOG,18,0,:ILLUMINATE,%i[DETECT SANDATTACK CRUNCH HYPNOSIS].freeze].freeze,
      [:TRUBBISH,18,0,:STENCH,%i[TOXICSPIKES ACIDSPRAY DOUBLESLAP SLUDGE].freeze].freeze
    ].freeze,
    ferris_n: [
      [:SANDILE,22,0,:INTIMIDATE,%i[SANDTOMB ASSURANCE MUDSLAP EMBARGO].freeze].freeze,
      [:DARUMAKA,22,0,:HUSTLE,%i[HEADBUTT UPROAR FACADE FIREPUNCH].freeze].freeze,
      [:SCRAGGY,22,0,:SHEDSKIN,%i[FEINTATTACK HEADBUTT SWAGGER BRICKBREAK].freeze].freeze,
      [:SIGILYPH,22,0,:WONDERSKIN,%i[TAILWIND WHIRLWIND PSYBEAM AIRCUTTER].freeze].freeze
    ].freeze,
    elesa: [
      [:EMOLGA,25,0,:STATIC,EMOLGA].freeze,
      [:EMOLGA,25,1,:STATIC,EMOLGA].freeze,
      [:ZEBSTRIKA,27,0,:LIGHTNINGROD,%i[QUICKATTACK SPARK VOLTSWITCH FLAMECHARGE].freeze].freeze
    ].freeze
  }.freeze
  GYM_TRAINERS={
    magnolia: Array.new(2) { [:EMOLGA,24,1,:STATIC,%i[SPARK PURSUIT DOUBLETEAM SHOCKWAVE].freeze].freeze }.freeze,
    cody:[[:BLITZLE,25,0,:LIGHTNINGROD,%i[THUNDERWAVE FLAMECHARGE PURSUIT SPARK].freeze].freeze].freeze,
    rolan:Array.new(2) { [:BLITZLE,24,0,:LIGHTNINGROD,%i[SHOCKWAVE THUNDERWAVE FLAMECHARGE PURSUIT].freeze].freeze }.freeze,
    colette:[[:EMOLGA,25,1,:STATIC,%i[SPARK PURSUIT DOUBLETEAM SHOCKWAVE].freeze].freeze].freeze
  }.freeze
  REWARDS={daycare: :BICYCLE,elesa_badge:"BOLT".freeze,elesa_move: :VOLTSWITCH,bw_label:"TM72".freeze}.freeze
  ORDER=%i[arrive daycare_plasma receive_bicycle ferris_reveal ferris_n gym_switches elesa].freeze
  
  def self.step(cursor,action,region:,rivals_complete:,succeeded:)
    raise ArgumentError,"invalid Nimbasa progress" unless cursor.is_a?(Integer) && (0..ORDER.size).cover?(cursor)
    return cursor unless region==:UNOVA && rivals_complete.equal?(true) && succeeded.equal?(true) &&
                         cursor<ORDER.size && ORDER[cursor]==action
    cursor+1
  end
  def self.musical_available?(cursor)
    cursor>ORDER.index(:receive_bicycle)
  end
end
