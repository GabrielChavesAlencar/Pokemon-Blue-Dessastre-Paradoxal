# White BW1 Dreamyard parties from per-trainer rows of the mapped area.
# The listing order is used in this adaptation; script order has not been sourced.
# QA module only: no event, trainer type, graphics, or items are registered here.
module BlueUnovaDreamyardRescue
  FEN=BlueUnovaFennelCut
  CUT=BlueUnovaDreamyardCut::CUT
  FINISH=BlueUnovaFennelFollowup::RESCUED
  POSITION=[26,12].freeze
  PARTIES=[
    [:PATRAT,[:TACKLE,:LEER,:BITE,:BIDE].freeze,:UNOVA_QA_PLASMA_PATRAT,"DREAMYARD_PLASMA_PATRAT_WIN"].freeze,
    [:PURRLOIN,[:SCRATCH,:GROWL,:ASSIST,:SANDATTACK].freeze,:UNOVA_QA_PLASMA_PURRLOIN,"DREAMYARD_PLASMA_PURRLOIN_WIN"].freeze,
  ].freeze
  LEVEL=10

  def self.battle(species,moves,type)
    foe=NPCTrainer.new("Recruta Plasma",type)
    pokemon=Pokemon.new(species,LEVEL)
    pokemon.moves.replace(moves.map { |id| Pokemon::Move.new(id) })
    foe.party.replace([pokemon])
    setBattleRule("single","canlose","nomoney")
    TrainerBattle.start_core(foe)
  end

  def self.play
    return false if @running || $DEBUG || !$player || $player.able_pokemon_count<1 ||
      !FEN.at?(FEN::YARD,POSITION)
    state=FEN.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    field=state.fetch("field_events")
    local=field.fetch("UNOVA",[])
    return false unless local.include?(CUT) && local.include?(FEN::LOCAL_EVENT) && !local.include?(FINISH)
    first,second=PARTIES.map { |row| row[3] }
    return false if local.include?(second) # invalid partial state; never auto-award
    index=local.include?(first) ? 1 : 0
    species,moves,type,win=PARTIES.fetch(index)
    return false unless GameData::TrainerType.exists?(type)
    @running=true
    begin
      return false unless battle(species,moves,type)==1
      field["UNOVA"]=local+[win]+(index==1 ? [FINISH] : [])
      true
    ensure
      @running=false
    end
  end
end
