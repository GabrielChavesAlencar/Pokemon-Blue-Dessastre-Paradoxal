# BW1 source-only contract; native binding must verify trainer ids and partner API.
module BlueUnovaWellspringContract
  SELECT = {
    SNIVY: [:TEPIG, %i[TAILWHIP EMBER ODORSLEUTH DEFENSECURL].freeze].freeze,
    TEPIG: [:OSHAWOTT, %i[TAILWHIP WATERGUN WATERSPORT FOCUSENERGY].freeze].freeze,
    OSHAWOTT: [:SNIVY, %i[LEER VINEWHIP WRAP GROWTH].freeze].freeze
  }.freeze
  PURRLOIN = %i[GROWL ASSIST SANDATTACK FURYSWIPES].freeze
  PATRAT = %i[LEER BITE BIDE DETECT].freeze

  # Listing order only; do not assume the ROM's lead without separate evidence.
  def self.cheren(starter)
    species, moves = SELECT.fetch(starter)
    [[species, 14, :ORANBERRY, moves], [:PURRLOIN, 12, nil, PURRLOIN]]
  end

  def self.opponents(battle)
    count = { plasma_single: 1, plasma_partner_double: 2 }.fetch(battle)
    Array.new(count) { [:PATRAT, 12, nil, PATRAT] }
  end

  # States are a QA design, not reproduced ROM bytecode. A transition represents
  # a completed local action, not enabling a real warp or delivering a bag item.
  ACTIONS = {
    cheren_pending: [:cheren, :plasma_single_pending].freeze,
    plasma_single_pending: [:plasma_single, :plasma_double_pending].freeze,
    plasma_double_pending: [:plasma_partner_double, :return_pending].freeze,
    return_pending: [:return_to_child, :clear].freeze,
    clear: [nil, :clear].freeze
  }.freeze

  def self.step(state, action, region:, succeeded:)
    expected, next_state = ACTIONS.fetch(state)
    return state unless region == :UNOVA && expected && action == expected && succeeded.equal?(true)
    next_state
  end
end
