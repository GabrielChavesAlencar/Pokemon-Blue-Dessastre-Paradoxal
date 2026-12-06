module BlueUnovaNacreneLibrary
  MAP_ID=4036
  GATE=[15,11,1].freeze
  HAWES="NACRENE_HAWES_TOUR".freeze
  N_DONE="NACRENE_N_DEFEATED".freeze
  STEPS=%i[carter_win opening_book patrat_book satomi_win locomotive_book poffin_book lydia_win tepig_book].freeze
  POINTS={carter_win:[15,24],opening_book:[8,21],patrat_book:[8,16],satomi_win:[10,15],
          locomotive_book:[11,15],poffin_book:[21,21],lydia_win:[18,15],tepig_book:[21,16]}.freeze
  TRAINERS={
    carter_win:["Carter",:UNOVA_QA_KANTO_LIBRARY_CARTER].freeze,
    satomi_win:["Satomi",:UNOVA_QA_KANTO_LIBRARY_SATOMI].freeze,
    lydia_win:["Lydia",:UNOVA_QA_KANTO_LIBRARY_LYDIA].freeze
  }.freeze
  CLUES={
    opening_book:"O primeiro livro manda procurar informações sobre o Pokémon apresentado por Carter.",
    patrat_book:"A próxima pista descreve uma máquina que solta fumaça e se move sobre trilhos.",
    locomotive_book:"Procure no livro de receitas um doce preparado no fogo para Pokémon.",
    poffin_book:"A pista final está atrás de Lydia. Procure o livro sobre Tepig.",
    tepig_book:"Você aciona o mecanismo. Uma passagem se abre atrás da estante."
  }.freeze
  DONE="NACRENE_LIBRARY_TEPIG_BOOK".freeze

  def self.flag(step)
    "NACRENE_LIBRARY_"+step.to_s.upcase
  end

  def self.records
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    state.fetch("field_events")
  end

  def self.table(map)
    return nil unless map && map.map_id==MAP_ID && map.width==30 && map.height==28
    map.instance_variable_get(:@map)&.data
  end

  def self.build_foe(step)
    name,type=TRAINERS.fetch(step)
    foe=NPCTrainer.new(name,type)
    foe.party.replace(BlueUnovaNacreneContract::LIBRARY_TRAINERS.fetch(step).map do |species,level,gender,ability,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender
      mon.ability=ability
      mon.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      mon
    end)
    foe
  end

  def self.play(step)
    return false if @playing || $DEBUG || !STEPS.include?(step) || !table($game_map) || !$game_player ||
      POINTS.fetch(step)!=[$game_player.x,$game_player.y] || $game_player.direction!=8
    all=records
    return false unless all
    local=all.fetch("UNOVA",[])
    return false unless local.include?(N_DONE) && local.include?(HAWES)
    order=STEPS.index(step)
    return false unless STEPS.take(order).all? { |s| local.include?(flag(s)) } &&
                        STEPS.drop(order).none? { |s| local.include?(flag(s)) }
    @playing=true
    begin
      if TRAINERS.key?(step)
        return false unless $player && $player.able_pokemon_count>0 &&
                            GameData::TrainerType.exists?(TRAINERS.fetch(step).last)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(build_foe(step))==1
      else
        return false if step==:tepig_book && table($game_map)[*GATE]!=SHELF_TILE
        pbMessage(CLUES.fetch(step))
        table($game_map)[*GATE]=0 if step==:tepig_book
      end
      all["UNOVA"]=local+[flag(step)]
      true
    ensure
      @playing=false
    end
  end

  def self.restore(map)
    tiles=table(map)
    all=records
    return false unless tiles && all && tiles[*GATE]==SHELF_TILE
    local=all.fetch("UNOVA",[])
    return false unless local.include?(N_DONE) && local.include?(HAWES) && STEPS.all? { |name| local.include?(flag(name)) }
    tiles[*GATE]=0
    true
  end

  module MapHook
    def setup(*args)
      result=super
      BlueUnovaNacreneLibrary.restore(self)
      result
    end
  end
end
