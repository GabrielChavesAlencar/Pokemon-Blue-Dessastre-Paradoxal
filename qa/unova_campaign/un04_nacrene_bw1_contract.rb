# Source-only Nacrene contract. Event placement and the lower room require native QA.
module BlueUnovaNacreneContract
  PARTIES = {
    n: [
      [:PIDOVE,13,:BIGPECKS,%i[GUST GROWL LEER QUICKATTACK].freeze].freeze,
      [:TYMPOLE,13,:SWIFTSWIM,%i[GROWL SUPERSONIC ROUND BUBBLEBEAM].freeze].freeze,
      [:TIMBURR,13,:GUTS,%i[LEER FOCUSENERGY BIDE LOWKICK].freeze].freeze
    ].freeze,
    lenora: [
      [:HERDIER,18,:INTIMIDATE,%i[TAKEDOWN BITE RETALIATE LEER].freeze].freeze,
      [:WATCHOG,20,:ILLUMINATE,%i[LEER CRUNCH RETALIATE HYPNOSIS].freeze].freeze
    ].freeze
  }.freeze
  LIBRARY_TRAINERS={
    carter_win: [[:PATRAT,17,0,:RUNAWAY,%i[BIDE DETECT SANDATTACK CRUNCH].freeze].freeze].freeze,
    satomi_win: [[:HERDIER,17,1,:INTIMIDATE,%i[TACKLE BITE LEER TAKEDOWN].freeze].freeze].freeze,
    lydia_win: Array.new(3) { [:LILLIPUP,15,1,:VITALSPIRIT,%i[TACKLE BITE LEER TAKEDOWN].freeze].freeze }.freeze
  }.freeze
  REWARDS = { badge: "BASIC".freeze, machine: :TM67, move: :RETALIATE }.freeze
  CONTROLS = %i[arrival n_win hawes_tour carter_win opening_book patrat_book satomi_win
                 locomotive_book poffin_book lydia_win tepig_book lenora_win dragon_skull_theft].freeze
  # Relative positions are adapted to the authored layout, not cast as exact BW coordinates.
  BOOKS={opening_book: :front_left,patrat_book: :center_left,locomotive_book: :rear_left,
         poffin_book: :front_right,tepig_book: :center_right}.freeze
  BATTLES=%i[n_win carter_win satomi_win lydia_win lenora_win].freeze

  def self.step(cursor, action, region:, completed:, wellspring_return:)
    raise ArgumentError,"bad progression index" unless cursor.is_a?(Integer) && (0..CONTROLS.size).cover?(cursor)
    return cursor unless region==:UNOVA && wellspring_return.equal?(true) && completed.equal?(true) &&
                         cursor<CONTROLS.size && CONTROLS[cursor]==action
    cursor+1
  end

  def self.lenora_access?(cursor)
    cursor==CONTROLS.index(:lenora_win)
  end
end
