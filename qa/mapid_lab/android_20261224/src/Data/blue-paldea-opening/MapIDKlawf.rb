# The Stony Cliff Titan ledger is separate from Victory Road and Starfall.
module PaldeaKlawfTrial
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8014
  KEY="paldea.path_of_legends.klawf.v1".freeze
  STAGES=[:pursuit,:herba_room,:complete].freeze
  LABELS={
    cliff:"Paldea: Klawf at the southern cliffs [QA]",
    chase:"Paldea: Klawf and Arven at the den [QA]",
    meal:"Paldea: Arven shares the Sweet Herba Mystica [QA]",
  }.freeze
  PHASES={cliff:nil,chase: :pursuit,meal: :herba_room}.freeze

  def self.stage(global)
    v=A.current_state(global)[KEY]
    raise ArgumentError,"Unrecognized Klawf progress" unless v.nil? || STAGES.include?(v)
    v
  end

  def self.write(global,prior,to)
    raise "Klawf event lost its ownership" unless A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(KEY=>to).freeze)
  end

  def self.herba_access?(global)
    H.briefed?(global) && [:herba_room,:complete].include?(stage(global))
  end

  def self.dash_unlocked?(global)
    H.briefed?(global) && stage(global)==:complete
  end

  def self.on_step(global:,map:,event:,id:,step:,battle:,feed:,reset:,edition:)
    return :wrong_owner unless PHASES.key?(step) && map && map.map_id==MAP && F.owner?(map,event,id,LABELS.fetch(step))
    return :briefing_required unless H.briefed?(global)
    current=stage(global)
    return :already_done if current==:complete || (step==:cliff && current) || (step==:chase && current==:herba_room)
    return :earlier_phase_required unless current==PHASES.fetch(step)
    return :busy if @working
    dragon={Scarlet: :KORAIDON,Violet: :MIRAIDON}[edition]
    return :wrong_edition unless dragon
    @working=true
    begin
      snapshot=A.current_state(global)
      if step==:meal
        return :not_fed unless feed.call(dragon,:SWEET_HERBA_MYSTICA)==true
        return :unfinished unless A.current_state(global)==snapshot
        write(global,snapshot,:complete)
        return :dash_unlocked
      end
      result=battle.call(step,:KLAWF,step==:chase ? :ARVEN : nil)
      return :unfinished unless A.current_state(global)==snapshot
      if result==2
        reset.call
        return :lost_retry
      end
      return :unfinished unless result==1
      to=step==:cliff ? :pursuit : :herba_room
      write(global,snapshot,to)
      to
    ensure
      @working=false
    end
  end
end

# Native Klawf adapter for QA. Does not bind MapIDs, enable Dash, or release the den.
module PaldeaKlawfNative
  K=PaldeaKlawfTrial
  MOVES=[:VISEGRIP,:ROCKSMASH,:BLOCK,:ROCKTOMB].freeze
  SHELLDER_MOVES=[:WATERGUN,:ICESHARD,:LIFEDEW,:LEER].freeze
  ARVEN=:PALDEA_QA_ARVEN
  TITAN_MARK=:@paldea_klawf_titan

  module RockTitan
    def types
      return [:ROCK] if PaldeaKlawfNative.titan?(self)
      super
    end
  end

  module CliffRetreat
    def pbJudge
      super
      return unless @decision==0 && PaldeaKlawfNative.retreating?
      own=pbParty(1).compact
      return unless own.size==1 && PaldeaKlawfNative.titan?(own[0])
      titan=own.first
      @decision=1 if titan.hp>0 && titan.hp*10<=titan.totalhp
    end
  end

  def self.titan?(specimen)
    specimen.species==:KLAWF && specimen.instance_variable_get(TITAN_MARK)==true
  end

  def self.mark_titan(specimen)
    raise ArgumentError,"Expected the owned Titan specimen" unless specimen.species==:KLAWF
    specimen.instance_variable_set(TITAN_MARK,true)
  end

  def self.retreating?
    @phase==:cliff
  end

  def self.make(species,ability,moves)
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                      moves.all? { |key| GameData::Move.exists?(key) }
    p=Pokemon.new(species,16)
    p.ability=ability
    p.moves.clear
    moves.each { |key| p.learn_move(key) }
    return nil unless p.ability_id==ability && p.moves.map(&:id)==moves
    p
  end

  def self.partner_data
    return nil unless PaldeaOpeningLighthouse.register_arven(GameData::TrainerType,->(id) {
      pbResolveBitmap("Graphics/Trainers/#{id}") && pbResolveBitmap("Graphics/Characters/trainer_#{id}")
    })
    return nil unless GameData::TrainerType.exists?(ARVEN) && GameData::TrainerType.back_sprite_filename(ARVEN)
    p=make(:SHELLDER,:SKILLLINK,SHELLDER_MOVES)
    return nil unless p
    npc=NPCTrainer.new("Arven",ARVEN)
    npc.party=[p]
    p.gender=0
    p.owner=Pokemon::Owner.new_from_trainer(npc)
    [ARVEN,"Arven",npc.id,npc.party]
  end

  def self.battle(step,species,ally)
    return nil unless species==:KLAWF && {cliff:nil,chase: :ARVEN}.key?(step) &&
                      {cliff:nil,chase: :ARVEN}[step]==ally
    return nil unless $game_map&.map_id==K::MAP && K::H.briefed?($PokemonGlobal)
    return nil unless K.stage($PokemonGlobal)==K::PHASES[step]
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil if $PokemonGlobal.partner
    titan=make(species,:ANGERSHELL,MOVES)
    return nil unless titan
    rescue_partner=(ally ? partner_data : nil)
    return nil if ally && !rescue_partner
    Pokemon.prepend(RockTitan) unless Pokemon.ancestors.include?(RockTitan)
    mark_titan(titan)
    titan.gender=1
    if ally
      doubled=titan.totalhp*2
      titan.instance_variable_set(:@totalhp,doubled)
      titan.hp=doubled
      return nil unless titan.hp==doubled && titan.totalhp==doubled
    end
    Battle.prepend(CliffRetreat) unless Battle.ancestors.include?(CliffRetreat)
    begin
      @phase=step
      $PokemonGlobal.partner=rescue_partner
      setBattleRule(ally ? "2v1" : "single")
      %w[canLose cannotRun disablePokeBalls].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      MapIDPaldeaTitan.start(titan)
    ensure
      @phase=nil
      $PokemonGlobal.partner=nil if $PokemonGlobal.partner.equal?(rescue_partner)
      $game_temp.clear_battle_rules
    end
  end

  def self.edition(global)
    {"Naranja"=>:Scarlet,"Uva"=>:Violet}[PaldeaOpeningAcademy.edition(global)]
  end
end
