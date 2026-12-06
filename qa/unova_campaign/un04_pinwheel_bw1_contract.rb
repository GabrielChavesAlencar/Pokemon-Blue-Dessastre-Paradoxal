# Source contract for Black/White 1. No actual map, bag or NPC is edited.
module BlueUnovaPinwheelContract
  FIRST=%i[SANDATTACK TORMENT SANDTOMB ASSURANCE].freeze
  SECOND=%i[ASSIST SANDATTACK FURYSWIPES PURSUIT].freeze
  THIRD=%i[BIDE DETECT SANDATTACK CRUNCH].freeze
  LAST_PATRAT=%i[BITE BIDE DETECT SANDATTACK].freeze
  LAST_SANDILE=%i[BITE SANDATTACK TORMENT SANDTOMB].freeze
  PARTIES={
    grunt1: [[:SANDILE,16,0,:INTIMIDATE,FIRST].freeze].freeze,
    grunt2: [[:PURRLOIN,16,1,:LIMBER,SECOND].freeze].freeze,
    grunt3: [[:PATRAT,16,0,:RUNAWAY,THIRD].freeze].freeze,
    grunt4: [[:PATRAT,14,0,:RUNAWAY,LAST_PATRAT].freeze,[:PATRAT,14,0,:RUNAWAY,LAST_PATRAT].freeze,
             [:SANDILE,14,0,:INTIMIDATE,LAST_SANDILE].freeze].freeze
  }.freeze
  STEPS=%i[theft_witnessed burgh_plan grunt1 grunt2 grunt3 grunt4 skull_acquired gorm_scene skull_returned].freeze
  MOON_STONE=:MOONSTONE
  def self.advance(cursor, action, regional_badge:, region:, succeeded:)
    raise ArgumentError,"bad forest phase" unless cursor.is_a?(Integer) && (0..STEPS.size).cover?(cursor)
    return cursor unless region==:UNOVA && regional_badge.equal?(true) && succeeded.equal?(true) &&
                         cursor<STEPS.size && STEPS[cursor]==action
    cursor+1
  end
  def self.inner_access?(cursor)
    cursor>STEPS.index(:burgh_plan)
  end
  def self.bridge_access?(cursor)
    cursor==STEPS.size
  end
end
