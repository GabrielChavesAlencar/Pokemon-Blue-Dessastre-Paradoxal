# Scope is Black/White 1. Cold Storage is never swapped for BW2's PWT.
module BlueUnovaDriftveilBW1
  PARTY=[
    [:KROKOROK,29,0,:INTIMIDATE,%i[CRUNCH SWAGGER BULLDOZE TORMENT].freeze].freeze,
    [:PALPITOAD,29,0,:SWIFTSWIM,%i[MUDDYWATER AQUARING BULLDOZE BUBBLEBEAM].freeze].freeze,
    [:EXCADRILL,31,0,:SANDRUSH,%i[SLASH ROCKSLIDE BULLDOZE HONECLAWS].freeze].freeze
  ].freeze
  ORDER=%i[route5_cheren alder_meeting alder_partner_battle bridge_lowered driftveil_arrival
           cold_storage_check zinzolin_and_plasma_cleared clay_gym clay_win clay_chargestone_contact].freeze
  REWARDS={gym_badge:"QUAKE".freeze,move: :BULLDOZE,tm_label:"TM78".freeze,
           badge_stage: :clay_win,move_stage: :clay_chargestone_contact}.freeze
  def self.step(cursor,action,region:,bolt:,succeeded:)
    raise ArgumentError,"invalid Driftveil progress" unless cursor.is_a?(Integer) && (0..ORDER.length).cover?(cursor)
    return cursor unless region==:UNOVA && bolt.equal?(true) && succeeded.equal?(true) &&
      cursor<ORDER.length && ORDER[cursor]==action
    cursor+1
  end
  def self.bridge_open?(cursor)
    cursor>ORDER.index(:bridge_lowered)
  end
  def self.gym_open?(cursor)
    cursor>ORDER.index(:zinzolin_and_plasma_cleared)
  end
  def self.quake?(cursor)
    cursor>ORDER.index(:clay_win)
  end
  def self.bulldoze_ready?(cursor)
    cursor>ORDER.index(:clay_chargestone_contact)
  end
end
