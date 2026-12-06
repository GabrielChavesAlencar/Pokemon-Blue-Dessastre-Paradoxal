# Local Cold Storage BW1 container. No main map edits and no Clay exit in this slice.
module BlueUnovaColdStorageContainer
  ARRIVED="DRIFTVEIL_ARRIVED_FROM_BRIDGE".freeze
  FOUND="COLD_STORAGE_ZINZOLIN_FOUND".freeze
  CLEARED="COLD_STORAGE_FOUR_PLAYER_WINS".freeze
  ACTORS={sandile_guard:[22,5],trubbish_guard:[26,5],liepard_guard:[27,7],scraggy_guard:[30,7]}.freeze
  TYPES={male: :UNOVA_QA_COLD_PLASMA_M, female: :UNOVA_QA_COLD_PLASMA_F}.freeze
  LINES=[
    "Cheren: Encontrei a Equipe Plasma. Vamos dividir o trabalho.",
    "Zinzolin: Eles encontraram o contêiner!"
  ].freeze
  def self.flag(key); "COLD_STORAGE_RECRUIT_#{key.to_s.upcase}"; end

  def self.field(point)
    return nil if @busy || $DEBUG || !$game_map || $game_map.map_id!=4015 || !$game_player ||
      [$game_player.x,$game_player.y]!=point || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BOLT")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?(ARRIVED)
  end

  def self.open
    events=field([24,4])
    return false unless events
    marks=events.fetch("UNOVA",[])
    return false if marks.include?(FOUND)
    @busy=true
    begin
      LINES.each { |line| pbMessage(line) }
      events["UNOVA"]=marks+[FOUND]
      true
    ensure
      @busy=false
    end
  end

  def self.build(key)
    rows=BlueUnovaColdStorageBW1::PARTIES.fetch(key)
    type=TYPES.fetch(rows.first[2]==1 ? :female : :male)
    return nil unless GameData::TrainerType.exists?(type)
    npc=NPCTrainer.new("Equipe Plasma",type)
    npc.party.replace(rows.map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    npc
  end

  def self.fight(key)
    point=ACTORS[key]
    events=field(point) if point
    return false unless events && $player && $player.able_pokemon_count>0
    marks=events.fetch("UNOVA",[])
    mark=flag(key)
    return false unless marks.include?(FOUND) && !marks.include?(mark)
    foe=build(key)
    return false unless foe
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(foe)==1
      marks=marks+[mark]
      marks=marks+[CLEARED] if ACTORS.keys.all? { |id| marks.include?(flag(id)) }
      events["UNOVA"]=marks
      true
    ensure
      @busy=false
    end
  end
end
