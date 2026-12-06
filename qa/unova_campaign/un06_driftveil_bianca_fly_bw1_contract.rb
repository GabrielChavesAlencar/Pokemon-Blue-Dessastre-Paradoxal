# BW1 Bianca after Clay at Driftveil's west exit (before Route 6), distinct from Castelia.
module BlueUnovaDriftveilBiancaBW1
  MOVE=:FLY
  LABEL="HM02".freeze
  HERDIER=[:HERDIER,26,1,:INTIMIDATE,nil,%i[HELPINGHAND TAKEDOWN WORKUP CRUNCH].freeze].freeze
  MUSHARNA=[:MUSHARNA,26,1,:FOREWARN,nil,%i[DEFENSECURL LUCKYCHANT PSYBEAM HYPNOSIS].freeze].freeze
  VARIANTS={
    SNIVY:[[:PANPOUR,26,1,:GLUTTONY,nil,%i[WATERSPORT BITE SCALD TAUNT].freeze].freeze,
           [:SERVINE,28,1,:OVERGROW,nil,%i[LEAFTORNADO LEECHSEED MEGADRAIN SLAM].freeze].freeze].freeze,
    TEPIG:[[:PANSAGE,26,1,:GLUTTONY,nil,%i[LEECHSEED BITE SEEDBOMB TORMENT].freeze].freeze,
           [:PIGNITE,28,1,:BLAZE,nil,%i[ARMTHRUST SMOG ROLLOUT TAKEDOWN].freeze].freeze].freeze,
    OSHAWOTT:[[:PANSEAR,26,1,:GLUTTONY,nil,%i[YAWN BITE FLAMEBURST AMNESIA].freeze].freeze,
              [:DEWOTT,28,1,:TORRENT,nil,%i[RAZORSHELL FURYCUTTER WATERPULSE REVENGE].freeze].freeze].freeze
  }.freeze
  def self.party(chosen)
    monkey,starter=VARIANTS.fetch(chosen)
    [HERDIER,monkey,MUSHARNA,starter]
  end
end
