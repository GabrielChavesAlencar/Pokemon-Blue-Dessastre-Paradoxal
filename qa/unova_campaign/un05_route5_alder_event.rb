# Route 5, BW1. The lift and between-map access belong to a separate gate.
module BlueUnovaRoute5Alder
  ALLY_TYPE=BlueUnovaR5Cheren::TYPE
  FOE_TYPES={sarah: :UNOVA_QA_KANTO_SARAH, billy: :UNOVA_QA_KANTO_BILLY}.freeze
  NAMES={sarah: "Sarah", billy: "Billy"}.freeze
  INTRO="ROUTE5_ALDER_PRESCHOOLERS_INTRODUCED".freeze
  DONE="ROUTE5_ALDER_PRESCHOOLERS_DEFEATED".freeze
  ALDER_STAND=[19,13].freeze
  FIGHT_STAND=[16,13].freeze
  SECOND_STAND=[17,13].freeze

  def self.field(point)
    return nil if @busy || $DEBUG || !BlueUnovaR5Cheren.at?(point) || $game_player.direction!=8
    events=BlueUnovaR5Cheren.records
    marks=events && events.fetch("UNOVA",[])
    events if marks && marks.include?(BlueUnovaR5Cheren::DONE) && !marks.include?(DONE)
  end

  def self.introduce
    events=field(ALDER_STAND)
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false if marks.include?(INTRO)
    @busy=true
    begin
      pbMessage("Alder: Que tal descobrirem como é lutar juntos? Cheren, faça dupla com nosso amigo.")
      events["UNOVA"]=marks+[INTRO]
      true
    ensure
      @busy=false
    end
  end

  def self.make(name,type,rows)
    trainer=NPCTrainer.new(name,type)
    trainer.party.replace(rows.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    trainer
  end

  def self.fight
    point=[FIGHT_STAND,SECOND_STAND].find { |p| BlueUnovaR5Cheren.at?(p) }
    events=field(point) if point
    return false if !events || !$player || $player.able_pokemon_count<1 || $PokemonGlobal.partner
    marks=events.fetch("UNOVA",[])
    return false unless marks.include?(INTRO) && ([ALLY_TYPE]+FOE_TYPES.values).all? { |t| GameData::TrainerType.exists?(t) }
    row=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    choice=row["UNOVA_BW1_CHOSEN_STARTER"] if row.is_a?(Hash)
    return false unless %w[SNIVY TEPIG OSHAWOTT].include?(choice)
    ally=make("Cheren",ALLY_TYPE,BlueUnovaRoute5BW1.partner(choice.to_sym))
    foes=FOE_TYPES.map { |key,type| make(NAMES.fetch(key),type,[BlueUnovaRoute5BW1::OPPONENTS.fetch(key)]) }
    original=$PokemonGlobal.partner
    @busy=true
    begin
      $PokemonGlobal.partner=[ally.trainer_type,ally.name,ally.id,ally.party]
      setBattleRule("double","canlose","nomoney")
      return false unless TrainerBattle.start_core(*foes)==1
      events["UNOVA"]=marks+[DONE]
      true
    ensure
      $PokemonGlobal.partner=original
      @busy=false
    end
  end
end
