# Kanto gym QA events. No event, trainer type, or real maps are registered by this module.
module BlueUnovaKantoGymEpisode
  FEN=BlueUnovaFennelCut
  MAP=4067
  PLATES=[
    { [6,22]=>:FIRE, [11,22]=>:WATER, [16,22]=>:GRASS }.freeze,
    { [6,13]=>:FIRE, [11,13]=>:WATER, [16,13]=>:GRASS }.freeze
  ].freeze
  ANSWERS=[:WATER,:GRASS].freeze
  GATES=[[11,18,1].freeze,[11,9,1].freeze].freeze
  MARKS=["STRIATON_CURTAIN_FIRST","STRIATON_CURTAIN_SECOND"].freeze
  WIN="STRIATON_TRIO_WIN".freeze
  CURTAIN=435
  LEADER_POINT=[11,5].freeze

  def self.state
    FEN.regional_state
  end
  def self.table(map)
    return nil unless map && map.map_id==MAP && map.width==23 && map.height==31
    map.instance_variable_get(:@map)&.data
  end
  def self.restore(map)
    local=state&.fetch("field_events")&.fetch("UNOVA",[])
    tiles=table(map)
    return false unless tiles && local
    return false if local.include?(MARKS[1]) && !local.include?(MARKS[0])
    MARKS.each_with_index do |mark,i|
      at=GATES[i]
      tiles[*at]=0 if local.include?(mark) && tiles[*at]==CURTAIN
    end
    true
  end
  def self.plate
    regional=state
    current=table($game_map)
    return false unless regional && current && $game_player
    all=regional.fetch("field_events")
    local=all.fetch("UNOVA",[])
    index=local.include?(MARKS[0]) ? 1 : 0
    return false if local.include?(MARKS[1])
    answer=PLATES[index][[$game_player.x,$game_player.y]]
    return false unless answer==ANSWERS[index] && current[*GATES[index]]==CURTAIN
    current[*GATES[index]]=0
    all["UNOVA"]=local+[MARKS[index]]
    true
  end
  def self.challenge
    return false if @running || $DEBUG || !FEN.at?(MAP,LEADER_POINT) ||
      !$player || $player.able_pokemon_count<1
    regional=state
    return false unless regional
    all=regional.fetch("field_events")
    local=all.fetch("UNOVA",[])
    return false unless MARKS.all? { |mark| local.include?(mark) } && !local.include?(WIN) &&
      !BlueRegions.local_achievements(regional,"UNOVA").include?("TRIO")
    roster=BlueUnovaBiancaScene.progress
    return false unless roster
    starter=roster[BlueUnovaStarterGift::SPECIES_KEY]
    rows=load_data("Data/blue-unova-striaton-leader-rows.dat")
    row=rows.fetch(starter,nil)
    return false unless row
    name,type_name,items,party=row
    type=type_name.to_sym
    return false unless GameData::TrainerType.exists?(type)
    foe=NPCTrainer.new(name,type)
    foe.items=items.map(&:to_sym)
    foe.party.replace(party.map do |id,level,moves|
      mon=Pokemon.new(id.to_sym,level)
      mon.moves.replace(moves.map { |m| Pokemon::Move.new(m.to_sym) })
      mon
    end)
    @running=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1 && BlueRegions.award(regional,"UNOVA","TRIO")
      all["UNOVA"]=local+[WIN]
      true
    ensure
      @running=false
    end
  end

  module ScratchGymHook
    def setup(*args)
      result=super
      BlueUnovaKantoGymEpisode.restore(self)
      result
    end
  end
end
