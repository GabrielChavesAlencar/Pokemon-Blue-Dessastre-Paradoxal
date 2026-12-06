# Located route tables from Black/White 1; no native trainer registration here.
module BlueUnovaRoute4Rivals
  HERDIER=[:HERDIER,18,1,:INTIMIDATE,nil,%i[ODORSLEUTH BITE HELPINGHAND TAKEDOWN].freeze].freeze
  MUNNA=[:MUNNA,18,1,:FOREWARN,nil,%i[YAWN PSYBEAM IMPRISON MOONLIGHT].freeze].freeze
  PIDOVE=[:PIDOVE,20,0,:SUPERLUCK,nil,%i[LEER QUICKATTACK AIRCUTTER ROOST].freeze].freeze
  LIEPARD=[:LIEPARD,20,0,:UNBURDEN,nil,%i[SANDATTACK FURYSWIPES PURSUIT TORMENT].freeze].freeze
  EVOLUTIONS={
    DEWOTT: [:TORRENT,%i[WATERSPORT FOCUSENERGY RAZORSHELL FURYCUTTER].freeze].freeze,
    SERVINE: [:OVERGROW,%i[WRAP GROWTH LEAFTORNADO LEECHSEED].freeze].freeze,
    PIGNITE: [:BLAZE,%i[DEFENSECURL FLAMECHARGE ARMTHRUST SMOG].freeze].freeze
  }.freeze
  BIANCA={
    SNIVY: [:PANSEAR,%i[LICK INCINERATE FURYSWIPES YAWN].freeze,:DEWOTT].freeze,
    TEPIG: [:PANPOUR,%i[LICK WATERGUN FURYSWIPES WATERSPORT].freeze,:SERVINE].freeze,
    OSHAWOTT: [:PANSAGE,%i[LICK VINEWHIP FURYSWIPES LEECHSEED].freeze,:PIGNITE].freeze
  }.freeze
  CHEREN={
    SNIVY: [:PANSAGE,%i[VINEWHIP FURYSWIPES LEECHSEED BITE].freeze,:PIGNITE].freeze,
    TEPIG: [:PANSEAR,%i[INCINERATE FURYSWIPES YAWN BITE].freeze,:DEWOTT].freeze,
    OSHAWOTT: [:PANPOUR,%i[WATERGUN FURYSWIPES WATERSPORT BITE].freeze,:SERVINE].freeze
  }.freeze
  def self.party(rival,starter)
    table={bianca:BIANCA,cheren:CHEREN}.fetch(rival)
    monkey,moves,evolution=table.fetch(starter)
    ability,evo_moves=EVOLUTIONS.fetch(evolution)
    if rival==:bianca
      [HERDIER,[monkey,18,1,:GLUTTONY,nil,moves],MUNNA,[evolution,20,1,ability,nil,evo_moves]]
    else
      [PIDOVE,LIEPARD,[monkey,20,0,:GLUTTONY,nil,moves],[evolution,22,0,ability,:SITRUSBERRY,evo_moves]]
    end
  end
  ORDER=%i[bianca_castelia_gate enter_route4 cheren_route4 juniper_nimbasa_gate].freeze
  def self.step(cursor,action,region:,insect:,succeeded:)
    raise ArgumentError,"bad Route 4 progress" unless cursor.is_a?(Integer) && (0..ORDER.size).cover?(cursor)
    return cursor unless region==:UNOVA && insect.equal?(true) && succeeded.equal?(true) &&
      cursor<ORDER.size && ORDER[cursor]==action
    cursor+1
  end
end
