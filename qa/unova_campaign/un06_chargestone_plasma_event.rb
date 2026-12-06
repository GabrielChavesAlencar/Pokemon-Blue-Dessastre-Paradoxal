# The seven available BW1 B1F fights on the authored landing.
module BlueUnovaChargestonePlasma
  TYPES={male: :UNOVA_QA_KANTO_CHARGESTONE_M, female: :UNOVA_QA_KANTO_CHARGESTONE_F}.freeze
  POS={
    mixed_men:[49,23],lone_scraggy:[54,23],pair_women:[58,18],trubbish_trio:[48,16],
    watchog_lead:[56,15],lone_liepard:[50,12],sandile_lead:[57,10]
  }.freeze
  PREREQ=%w[CHARGESTONE_TRIAD_N_WARNING CHARGESTONE_JUNIPER_LUCKY_EGG CHARGESTONE_FIRST_CRYSTAL_MOVED].freeze

  def self.mark(k)
    "CHARGESTONE_B1F_#{k.to_s.upcase}_DEFEATED"
  end
  def self.opponent(k)
    data=BlueUnovaChargestonePlasmaInventory::TEAMS.fetch(k)
    type=TYPES.fetch(data.first[2]==1 ? :female : :male)
    return nil unless GameData::TrainerType.exists?(type)
    npc=NPCTrainer.new("Equipe Plasma",type)
    npc.party.replace(data.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |m| Pokemon::Move.new(m) })
      mon
    end)
    npc
  end
  def self.play(k)
    point=POS[k]
    return false if !point || @busy || $DEBUG || !$game_map || $game_map.map_id!=4014 ||
      !$game_player || [$game_player.x,$game_player.y]!=point || $game_player.direction!=8 ||
      !$player || $player.able_pokemon_count<1
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    f=state.fetch("field_events")
    flags=f.fetch("UNOVA",[])
    goal=mark(k)
    return false if flags.include?(goal) || !PREREQ.all? { |p| flags.include?(p) }
    npc=opponent(k)
    return false unless npc
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(npc)==1
      f["UNOVA"]=flags+[goal]
      true
    ensure
      @busy=false
    end
  end
end
