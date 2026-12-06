# Black/White 1 Route 5 rival and Alder scene opposing teams; partner table is separate.
module BlueUnovaRoute5BW1
  LIEPARD=[:LIEPARD,24,0,:UNBURDEN,nil,%i[FURYSWIPES PURSUIT TORMENT FAKEOUT].freeze].freeze
  TRANQUILL=[:TRANQUILL,24,0,:SUPERLUCK,nil,%i[QUICKATTACK AIRCUTTER ROOST DETECT].freeze].freeze
  VARIANTS={
    SNIVY: [[:PANSAGE,24,0,:GLUTTONY,:MIRACLESEED,%i[FURYSWIPES LEECHSEED BITE SEEDBOMB].freeze].freeze,
            [:PIGNITE,26,0,:BLAZE,:SITRUSBERRY,%i[FLAMECHARGE ARMTHRUST SMOG ROLLOUT].freeze].freeze].freeze,
    TEPIG: [[:PANSEAR,24,0,:GLUTTONY,:CHARCOAL,%i[FURYSWIPES YAWN BITE FLAMEBURST].freeze].freeze,
            [:DEWOTT,26,0,:TORRENT,:SITRUSBERRY,%i[FOCUSENERGY RAZORSHELL FURYCUTTER WATERPULSE].freeze].freeze].freeze,
    OSHAWOTT: [[:PANPOUR,24,0,:GLUTTONY,:MYSTICWATER,%i[FURYSWIPES WATERSPORT BITE SCALD].freeze].freeze,
               [:SERVINE,26,0,:OVERGROW,:SITRUSBERRY,%i[GROWTH LEAFTORNADO LEECHSEED MEGADRAIN].freeze].freeze].freeze
  }.freeze
  HERDIER=%i[HELPINGHAND TAKEDOWN WORKUP CRUNCH].freeze
  OPPONENTS={sarah:[:HERDIER,26,1,:INTIMIDATE,:SITRUSBERRY,HERDIER].freeze,
             billy:[:HERDIER,26,0,:INTIMIDATE,:SITRUSBERRY,HERDIER].freeze}.freeze

  def self.rival(chosen)
    monkey,evolution=VARIANTS.fetch(chosen)
    [LIEPARD,monkey,TRANQUILL,evolution]
  end
  # Partner order observed separately in BW1 Route 5; never reuse the rival moves array.
  PARTNER_MOVES={
    LIEPARD:%i[PURSUIT TORMENT FAKEOUT FURYSWIPES].freeze,
    TRANQUILL:%i[QUICKATTACK DETECT AIRCUTTER ROOST].freeze,
    PANSAGE:%i[BITE SEEDBOMB LEECHSEED FURYSWIPES].freeze,
    PIGNITE:%i[FLAMECHARGE ROLLOUT ARMTHRUST SMOG].freeze,
    PANSEAR:%i[BITE FLAMEBURST YAWN FURYSWIPES].freeze,
    DEWOTT:%i[WATERPULSE FURYCUTTER RAZORSHELL FOCUSENERGY].freeze,
    PANPOUR:%i[BITE SCALD WATERSPORT FURYSWIPES].freeze,
    SERVINE:%i[MEGADRAIN LEECHSEED LEAFTORNADO GROWTH].freeze
  }.freeze

  def self.partner(chosen)
    rival(chosen).map { |row| row[0,5]+[PARTNER_MOVES.fetch(row[0])] }
  end
end
