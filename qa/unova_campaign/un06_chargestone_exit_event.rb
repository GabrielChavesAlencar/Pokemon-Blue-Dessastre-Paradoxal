# The later BW1 battle on the last 1F corridor, not the early Shadow Triad warning.
module BlueUnovaChargestoneExit
  TYPE=:UNOVA_QA_KANTO_CHARGESTONE_N
  STAND=[19,5].freeze
  TALK_STAND=[16,5].freeze
  CITY_STAND=[22,26].freeze
  LOWER_ROUTE="CHARGESTONE_PLASMA_SEGMENT_COMPLETE".freeze
  WON="CHARGESTONE_EXIT_N_DEFEATED".freeze
  AFTER="CHARGESTONE_JUNIPER_BIANCA_AFTER_N".freeze
  ARRIVED="MISTRALTON_ARRIVED_FROM_CHARGESTONE".freeze
  REQUIRED=%w[CHARGESTONE_TRIAD_N_WARNING CHARGESTONE_JUNIPER_LUCKY_EGG CHARGESTONE_FIRST_CRYSTAL_MOVED].freeze
  LINES=[
    "N: Ainda discordo de como vocês estudam os Pokémon.",
    "Juniper: Bianca e eu vamos continuar a pesquisa. A saída para Mistralton está logo à frente."
  ].freeze
  CEDRIC="Cedric: Bem-vindo a Mistralton. Skyla foi à Celestial Tower ajudar um Pokémon."

  def self.at?(mid,pos)
    !$DEBUG && $game_map && $game_map.map_id==mid && $game_player && [$game_player.x,$game_player.y]==pos
  end
  def self.local
    s=BlueUnovaFennelCut.regional_state
    return nil unless s && BlueRegions.local_achievements(s,"UNOVA").include?("QUAKE")
    all=s.fetch("field_events")
    f=all.fetch("UNOVA",[])
    all if (REQUIRED+[LOWER_ROUTE]).all? { |m| f.include?(m) }
  end
  def self.foe
    n=NPCTrainer.new("N",TYPE)
    n.party.replace(BlueUnovaChargestoneBW1::PARTY.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender unless gender==2
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    n
  end
  def self.fight
    return false if @busy || !at?(4014,STAND) || $game_player.direction!=8 || !$player ||
      $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(TYPE)
    events=local
    return false unless events
    f=events.fetch("UNOVA",[])
    return false if f.include?(WON)
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1
      events["UNOVA"]=f+[WON]
      true
    ensure
      @busy=false
    end
  end
  def self.after
    return false if @busy || !at?(4014,TALK_STAND) || $game_player.direction!=8
    events=local
    return false unless events
    f=events.fetch("UNOVA",[])
    return false unless f.include?(WON) && !f.include?(AFTER)
    @busy=true
    begin
      LINES.each { |line| pbMessage(line) }
      events["UNOVA"]=f+[AFTER]
      true
    ensure
      @busy=false
    end
  end
  def self.open?
    events=local
    at?(4014,[19,0]) && events && [WON,AFTER].all? { |m| events.fetch("UNOVA",[]).include?(m) }
  end
  def self.city
    return false if @busy || !at?(4032,CITY_STAND) || $game_player.direction!=8
    events=local
    return false unless events
    f=events.fetch("UNOVA",[])
    return false unless f.include?(AFTER) && f.include?(WON) && !f.include?(ARRIVED)
    @busy=true
    begin
      pbMessage(CEDRIC)
      events["UNOVA"]=f+[ARRIVED]
      true
    ensure
      @busy=false
    end
  end
end
