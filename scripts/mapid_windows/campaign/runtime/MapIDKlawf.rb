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
      WildBattle.start_core(titan)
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

# The same Titan is shown at only one of its two authored positions.
module PaldeaKlawfOutdoors
  K=PaldeaKlawfTrial
  N=PaldeaKlawfNative
  STANDS={cliff:[33,15].freeze,chase:[41,17].freeze}.freeze

  def self.active?(global,phase)
    K::H.briefed?(global) && K.stage(global)==K::PHASES[phase]
  end

  def self.update_map(map)
    return unless map && map.map_id==K::MAP && $PokemonGlobal
    map.events.each_value do |event|
      phase=K::LABELS.key(event.name)
      next unless STANDS.key?(phase)
      visible=active?($PokemonGlobal,phase)
      event.transparent=!visible
      event.through=!visible
    end
  end

  def self.on_event(id,event,phase)
    return unless STANDS.key?(phase) && $game_map&.map_id==K::MAP && K::F.owner?($game_map,event,id,K::LABELS[phase]) &&
                  [$game_player.x,$game_player.y]==STANDS[phase] &&
                  active?($PokemonGlobal,phase)
    if phase==:cliff
      pbMessage("O Klawf Titã desce da encosta e bloqueia o caminho!")
    else
      pbMessage("Arven: Ele ficou mais forte! Meu Shellder vai lutar ao seu lado.")
    end
    result=K.on_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step:phase,battle:N.method(:battle),
         feed:->(*) { false },reset:-> { $player.heal_party },edition:N.edition($PokemonGlobal))
    case result
    when :unfinished
      pbMessage("Arven: Confira se sua equipe pode lutar e tente novamente.")
    when :pursuit
      pbMessage("Klawf escapou em direção à entrada rochosa.")
    when :herba_room
      pbMessage("Arven: Vencemos! Vamos ver o que o Klawf encontrou na caverna.")
    when :lost_retry
      pbMessage("Arven: Recupere o fôlego. Podemos tentar de novo.")
    end
    update_map($game_map)
  end

  module Refresh
    def initialize(*args,&blk)
      PaldeaKlawfOutdoors.update_map(args[0]) if args[0].respond_to?(:events)
      super
      PaldeaKlawfOutdoors.update_map(@map) if defined?(@map)
    end
  end
end

Spriteset_Map.prepend(PaldeaKlawfOutdoors::Refresh) if defined?(Spriteset_Map) && !Spriteset_Map.ancestors.include?(PaldeaKlawfOutdoors::Refresh)

# The sole approved Sweet Herba Mystica chamber opens after both owned Klawf fights.
module PaldeaKlawfDen
  K=PaldeaKlawfTrial
  N=PaldeaKlawfNative
  OWNER={enter:"Paldea: mouth of Klawf's den [QA]",leave:"Paldea: return from Klawf's den [QA]"}.freeze

  def self.guard?(id,event,side,x,y)
    return false unless OWNER.key?(side) && K.herba_access?($PokemonGlobal) &&
      $game_map&.map_id==K::MAP && K::F.owner?($game_map,event,id,OWNER.fetch(side))
    [$game_player.x,$game_player.y]==[x,y]
  end

  def self.share?(dragon,item)
    return false unless item==:SWEET_HERBA_MYSTICA && [:KORAIDON,:MIRAIDON].include?(dragon)
    name=dragon==:KORAIDON ? "Koraidon" : "Miraidon"
    if pbMessage("Arven preparou um sanduíche com a Herba Mystica Doce. Quer compartilhar com #{name}?",
                 ["Compartilhar","Agora não"],2)==0
      pbMessage("Arven: Você achou a primeira Herba Mystica. É só o começo da nossa busca!")
      pbMessage("#{name} comeu o sanduíche e recuperou parte da força.")
      true
    else
      false
    end
  end

  def self.meal(id,event,x,y)
    return unless [$game_player.x,$game_player.y]==[x,y]
    K.on_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step: :meal,
              battle:->(*) { false },feed:method(:share?),reset:-> {},edition:N.edition($PokemonGlobal))
  end
end

if defined?(BLUE_PALDEA_RASTER_PLAN)
  west = BLUE_PALDEA_RASTER_PLAN.fetch(8014)
  raise "Area Three raster changed" unless west[0,2]==[68,48] && west[2].length==15
  west.replace([136,48,west[2]+[[2368, 0, 2880, 512], [2880, 0, 3264, 512], [2368, 512, 2880, 704], [2880, 512, 3264, 704], [3456, 0, 3968, 512], [3968, 0, 4352, 512], [3456, 512, 3968, 736], [3968, 512, 4352, 736]]])
end
